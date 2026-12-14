"""Void Cube support: detect and fix Void Cube parity.

A Void Cube is a 3x3 without centers. The model still has centers (a Void
Cube is mechanically a 3x3), but the user cannot see them, so the state the
user sees is "corners + edges, up to a whole-cube rotation".

Why a Void Cube has parity
--------------------------
On a 3x3, every face quarter turn is a 4-cycle of corners and a 4-cycle of
edges, so corner permutation parity always equals edge permutation parity
*relative to the centers*.

A middle slice quarter turn (M, E, S) is a 4-cycle of edges and a 4-cycle of
centers, with no corner moving. On a Void Cube it is invisible to the
centers, so the centers can end up a quarter turn away from the frame that
the corners define. A person solving relative to the corners then finds
corner parity != edge parity: two corners (or two edges) swapped at the end.

What this class does
--------------------
Before the regular 3x3 solver runs, it picks the frame that the corners
define (the center arrangement that matches the most corners). If the hidden
centers are an odd number of slice quarter turns away from that frame, the
cube has Void Cube parity.

The fix is always one quarter turn of the E slice: the middle horizontal
layer, between U and D, turned the same way as D (front -> right -> back ->
left). E is used because it leaves the top and bottom layers alone, so the
bottom face a person has built stays as it is; only the four middle-layer
edges move. Any single slice quarter turn would fix the parity; E is the one
that is easiest to follow.

After the fix the regular 3x3 solver finishes the cube. It solves relative to
the hidden centers, which is just another choice of "which color is on the
bottom" for a cube whose centers nobody can see.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Sequence

from cube.domain.algs.Alg import Alg
from cube.domain.algs.Algs import Algs
from cube.domain.model import Color, Cube
from cube.domain.model.FaceName import FaceName
from cube.domain.solver.protocols import OperatorProtocol

# Where a center moves for one (clockwise) quarter turn of each middle slice.
#   M follows L: F -> D -> B -> U -> F
#   E follows D: F -> R -> B -> L -> F
#   S follows F: U -> R -> D -> L -> U
# Verified against the model in tests/solvers/test_void_cube.py.
_SLICE_CENTER_CYCLES: dict[str, tuple[FaceName, FaceName, FaceName, FaceName]] = {
    "M": (FaceName.F, FaceName.D, FaceName.B, FaceName.U),
    "E": (FaceName.F, FaceName.R, FaceName.B, FaceName.L),
    "S": (FaceName.U, FaceName.R, FaceName.D, FaceName.L),
}

_FACES: tuple[FaceName, ...] = tuple(FaceName)

# A center arrangement: the color of the center on each face, in _FACES order.
_Frame = tuple[Color, ...]


def _slice_alg(name: str) -> Alg:
    match name:
        case "M":
            return Algs.M
        case "E":
            return Algs.E
        case "S":
            return Algs.S
        case _:
            raise ValueError(f"Not a middle slice: {name}")


def _turn_frame(frame: _Frame, slice_name: str, quarter_turns: int) -> _Frame:
    """The center arrangement after turning a middle slice ``quarter_turns`` times."""
    cycle = _SLICE_CENTER_CYCLES[slice_name]
    result = list(frame)
    for _ in range(quarter_turns % 4):
        current = list(result)
        for i, src in enumerate(cycle):
            dst = cycle[(i + 1) % 4]
            current[_FACES.index(dst)] = result[_FACES.index(src)]
        result = current
    return tuple(result)


class VoidAlignment:
    """The slice moves that align the hidden centers, and whether there was parity."""

    __slots__ = ["moves", "parity"]

    def __init__(self, moves: Sequence[tuple[str, int]], parity: bool) -> None:
        #: (slice name, quarter turns 1..3) in the order they are played
        self.moves: tuple[tuple[str, int], ...] = tuple(moves)
        #: True if an odd number of slice quarter turns was needed
        self.parity: bool = parity

    @property
    def alg(self) -> Alg:
        """The alignment as one algorithm (empty if nothing to do)."""
        algs: list[Alg] = []
        for name, n in self.moves:
            a = _slice_alg(name)
            algs.append(a.prime if n == 3 else a * n if n == 2 else a)
        return Algs.seq_alg(None, *algs)

    def __str__(self) -> str:
        return str(self.alg) if self.moves else "<none>"


class VoidCubeAligner:
    """Aligns the hidden centers of a Void Cube with its corners."""

    __slots__ = ["_op", "_cube"]

    def __init__(self, op: OperatorProtocol) -> None:
        self._op = op
        self._cube: Cube = op.cube

    @staticmethod
    def current_frame(cube: Cube) -> _Frame:
        """The color of the (hidden) center on each face."""
        return tuple(
            cube.face(fn).center.get_slice((0, 0)).get_face_edge(cube.face(fn)).color
            for fn in _FACES
        )

    @staticmethod
    def corners_matching(cube: Cube, frame: _Frame) -> int:
        """How many corners are solved relative to the center arrangement ``frame``."""
        count = 0
        for corner in cube.corners:
            if all(pe.color == frame[_FACES.index(pe.face.name)]
                   for pe in corner.slice.edges):
                count += 1
        return count

    @classmethod
    def find_alignment(cls, cube: Cube) -> VoidAlignment:
        """Find the shortest slice moves that bring the centers to the corners' frame.

        Searches all 24 center arrangements reachable by middle slice moves
        (breadth first, so each path is a shortest one), and picks the one
        that matches the most corners. ``parity`` tells whether it is an odd
        number of slice quarter turns away.
        """
        start = cls.current_frame(cube)
        seen: dict[_Frame, list[tuple[str, int]]] = {start: []}
        queue: deque[_Frame] = deque([start])

        while queue:
            frame = queue.popleft()
            path = seen[frame]
            for name in ("M", "E", "S"):
                if path and path[-1][0] == name:
                    continue
                for n in (1, 2, 3):
                    nxt = _turn_frame(frame, name, n)
                    if nxt in seen:
                        continue
                    seen[nxt] = [*path, (name, n)]
                    queue.append(nxt)

        # Ties are broken by the colors alone, not by where the hidden centers
        # are, so the corners' frame does not change when the centers move:
        # after the parity fix, a second look finds no parity.
        best_frame = max(
            seen,
            key=lambda f: (cls.corners_matching(cube, f), tuple(c.name for c in f)),
        )
        moves = seen[best_frame]
        odd_quarters = sum(1 for _, n in moves if n % 2 == 1)
        return VoidAlignment(moves, parity=odd_quarters % 2 == 1)

    def fix_parity(self) -> bool:
        """Fix Void Cube parity with a single E move, if the cube has it.

        Returns True if the cube had parity (and E was played).
        """
        if not self.find_alignment(self._cube).parity:
            return False

        with self._op.annotation.annotate(
            h1="Void Cube parity",
            h2="E: middle layer, like D (front -> right)",
            h3="top and bottom layers do not move",
        ):
            self._op.play(Algs.E)
        return True
