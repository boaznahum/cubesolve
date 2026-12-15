"""Void Cube support: solve a 3x3 without centers, without peeking at them.

A Void Cube is a 3x3 without centers. The model still has centers (a Void
Cube is mechanically a 3x3), but a person holding a real Void Cube cannot
see them, so the solver must not use them either. Everything here reads
only corners and edges.

Which color goes where
----------------------
Without centers, the corners decide the frame: of the 24 ways to hold the
cube's color scheme, take the one with the most corners already in place.
(Ties are broken by the colors alone.) This is what a person does: "white
corners are on the bottom, so white is the bottom color".

The solver then *writes* that frame onto the hidden centers. It never reads
them: whatever the hidden centers held before is thrown away. From then on
the regular 3x3 solvers work as usual, because the centers they look at are
the ones the corners chose.

Why a Void Cube has parity
--------------------------
On a 3x3, every face quarter turn is a 4-cycle of corners and a 4-cycle of
edges, so corner permutation parity always equals edge permutation parity.

A middle slice quarter turn (M, E, S) is a 4-cycle of edges (and of
centers), with no corner moving. On a Void Cube nothing shows that the
centers moved, so after slice turns the corners and edges can be in a state
a normal 3x3 never reaches: corner parity != edge parity, measured in the
frame of the corners. A person then finds two corners (or two edges)
swapped at the end.

The fix is one quarter turn of the E slice: the middle horizontal layer,
between U and D, turned the same way as D (front -> right -> back -> left).
It swaps the parity of the edges and leaves every corner where it is, so
the top and bottom layers stay as they are. Any single slice quarter turn
would do; E is the one that is easiest to follow.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Sequence

from cube.domain.algs.Algs import Algs
from cube.domain.model import Color, Cube
from cube.domain.model.FaceName import FaceName
from cube.domain.model.PartEdge import PartEdge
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


def _all_orientations(frame: _Frame) -> list[_Frame]:
    """The 24 ways to hold a color scheme (all whole-cube rotations of ``frame``)."""
    seen: set[_Frame] = {frame}
    order: list[_Frame] = [frame]
    queue: deque[_Frame] = deque([frame])
    while queue:
        f = queue.popleft()
        for name in _SLICE_CENTER_CYCLES:
            nxt = _turn_frame(f, name, 1)
            if nxt not in seen:
                seen.add(nxt)
                order.append(nxt)
                queue.append(nxt)
    return order


def _permutation_is_odd(perm: Sequence[int]) -> bool:
    visited = [False] * len(perm)
    transpositions = 0
    for i in range(len(perm)):
        if visited[i]:
            continue
        length = 0
        j = i
        while not visited[j]:
            visited[j] = True
            j = perm[j]
            length += 1
        transpositions += length - 1
    return transpositions % 2 == 1


def _piece_permutation(frame: _Frame,
                       pieces: Sequence[Sequence[PartEdge]]) -> list[int] | None:
    """Where each piece belongs, in the frame ``frame``; None if colors don't fit."""
    homes: dict[frozenset[Color], int] = {}
    for i, stickers in enumerate(pieces):
        homes[frozenset(frame[_FACES.index(pe.face.name)] for pe in stickers)] = i
    perm: list[int] = []
    for stickers in pieces:
        home = homes.get(frozenset(pe.color for pe in stickers))
        if home is None:
            return None
        perm.append(home)
    if len(set(perm)) != len(perm):
        return None
    return perm


class VoidCubeAligner:
    """Chooses a Void Cube's frame from its corners and fixes Void Cube parity.

    Nothing here reads the hidden centers, except ``current_frame``, which
    exists for tests and diagnostics.
    """

    __slots__ = ["_op", "_cube"]

    def __init__(self, op: OperatorProtocol) -> None:
        self._op = op
        self._cube: Cube = op.cube

    # -- reading corners and edges only ------------------------------------

    @staticmethod
    def _corner_stickers(cube: Cube) -> list[list[PartEdge]]:
        return [list(c.slice.edges) for c in cube.corners]

    @staticmethod
    def _edge_stickers(cube: Cube) -> list[list[PartEdge]]:
        return [[e.e1, e.e2] for e in cube.edges]

    @staticmethod
    def corners_matching(cube: Cube, frame: _Frame) -> int:
        """How many corners are solved in the frame ``frame``."""
        count = 0
        for corner in cube.corners:
            if all(pe.color == frame[_FACES.index(pe.face.name)]
                   for pe in corner.slice.edges):
                count += 1
        return count

    @classmethod
    def corner_frame(cls, cube: Cube) -> _Frame:
        """The frame the corners choose: the orientation with the most corners in place.

        Uses the cube's color scheme (which colors are opposite and how they
        go around) and the corners. Never the centers.
        """
        scheme = cube.original_scheme
        start: _Frame = tuple(scheme[fn] for fn in _FACES)
        return max(
            _all_orientations(start),
            key=lambda f: (cls.corners_matching(cube, f), tuple(c.name for c in f)),
        )

    @classmethod
    def has_parity(cls, cube: Cube, frame: _Frame | None = None) -> bool:
        """Void Cube parity: corner and edge permutation parity differ.

        Measured in the frame of the corners (or ``frame``). Reads corners
        and edges only. Returns False if the stickers do not form valid
        pieces of the color scheme.
        """
        if frame is None:
            frame = cls.corner_frame(cube)
        corners = _piece_permutation(frame, cls._corner_stickers(cube))
        edges = _piece_permutation(frame, cls._edge_stickers(cube))
        if corners is None or edges is None:
            return False
        return _permutation_is_odd(corners) != _permutation_is_odd(edges)

    # -- writing the hidden centers ----------------------------------------

    @staticmethod
    def current_frame(cube: Cube) -> _Frame:
        """The color of the (hidden) center on each face. For tests only:
        the solver never reads it."""
        return tuple(
            cube.face(fn).center.get_slice((0, 0)).get_face_edge(cube.face(fn)).color
            for fn in _FACES
        )

    @staticmethod
    def write_centers(cube: Cube, frame: _Frame) -> None:
        """Set the hidden centers to ``frame``, whatever they were."""
        for fn, color in zip(_FACES, frame):
            face = cube.face(fn)
            face.center.get_slice((0, 0)).get_face_edge(face)._color = color
        cube.reset_after_faces_changes()

    @classmethod
    def make_centers_consistent(cls, cube: Cube) -> None:
        """Give the hidden centers colors that make the cube a reachable 3x3.

        Used when leaving Void mode, so the regular solvers (which do use
        centers) can solve whatever the Void Cube looked like. With parity,
        the centers are put one E quarter turn away from the corners' frame,
        which is exactly where they would be had the parity come from an E.
        """
        frame = cls.corner_frame(cube)
        if cls.has_parity(cube, frame):
            frame = _turn_frame(frame, "E", 1)
        cls.write_centers(cube, frame)

    # -- solving -------------------------------------------------------------

    def prepare(self) -> bool:
        """Get a Void Cube ready for the regular 3x3 solver.

        Chooses the frame from the corners, writes it onto the hidden
        centers, and plays one E if the cube has Void Cube parity (then
        writes the frame again, since E carried the centers along; the
        corners did not move, so it is the same frame).

        Returns True if the cube had parity (and E was played).
        """
        cube = self._cube
        frame = self.corner_frame(cube)
        self.write_centers(cube, frame)
        if not self.has_parity(cube, frame):
            return False

        with self._op.annotation.annotate(
            h1="Void Cube parity",
            h2="E: middle layer, like D (front -> right)",
            h3="top and bottom layers do not move",
        ):
            self._op.play(Algs.E)
        self.write_centers(cube, frame)
        return True

