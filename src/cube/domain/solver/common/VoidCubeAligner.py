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

How the solver finds it: like a person
-------------------------------------
A person cannot see the parity at the start. They solve the first two
layers, then the last layer, and only at the end find two corners swapped.
The solver does the same (``solve``):

1. Build the first two layers.
2. If the cube has Void Cube parity, solve the last layer as far as it
   goes: it ends with two corners swapped, exactly what a person sees.
3. Fix it with one quarter turn of the E slice: the middle horizontal
   layer, between U and D, turned the same way as D (front -> right ->
   back -> left). It moves no corner, so the top and bottom layers stay
   as they are; only the four middle-layer edges move. Any single slice
   quarter turn would do; E is the one that is easiest to follow.
4. Re-solve the middle layer and finish the last layer.

Whether there is parity is decided after the first two layers by counting
swaps (corner vs edge permutation parity), from corners and edges only.

How step 2 is done: the last layer cannot be solved as it is, so the solver
works the last-layer moves out on a copy of the cube with the two corners
(UFR, UBR) swapped back, then plays those moves on the real cube. On the real
cube they leave exactly those two corners swapped.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager

from cube.domain.algs.Alg import Alg
from cube.domain.algs.Algs import Algs
from cube.domain.model import Color, Cube
from cube.domain.model.FaceName import FaceName
from cube.domain.model.PartEdge import PartEdge
from cube.domain.solver.protocols import OperatorProtocol
from cube.domain.solver.solver import SolverResults, SolveStep

# Steps that end before the last layer: Void Cube parity does not show yet.
_BEFORE_LAST_LAYER: frozenset[SolveStep] = frozenset(
    {SolveStep.L1x, SolveStep.L1, SolveStep.L2, SolveStep.F2L}
)

# Cubes being solved right now in Void mode (by id), so that solvers called
# from inside the Void Cube flow (sub-solvers, helpers) just solve.
_SOLVING: set[int] = set()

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

    @staticmethod
    def is_solving(cube: Cube) -> bool:
        """True while the Void Cube flow is solving ``cube``."""
        return id(cube) in _SOLVING

    @staticmethod
    @contextmanager
    def solving(cube: Cube) -> Iterator[None]:
        _SOLVING.add(id(cube))
        try:
            yield
        finally:
            _SOLVING.discard(id(cube))

    def write_corner_frame(self) -> _Frame:
        """Choose the frame from the corners and write it onto the hidden centers."""
        frame = self.corner_frame(self._cube)
        self.write_centers(self._cube, frame)
        return frame

    def solve(self,
              solve_step: Callable[[SolveStep], SolverResults],
              supported_steps: Sequence[SolveStep],
              what: SolveStep) -> tuple[SolverResults, bool]:
        """Solve a Void Cube the way a person does (see the module docstring).

        ``solve_step`` runs the regular solver for one step. Returns the
        solver's results and whether the cube had Void Cube parity.
        """
        self.write_corner_frame()
        if what in _BEFORE_LAST_LAYER:
            return solve_step(what), False

        # 1. The first two layers
        self._solve_first_two_layers(solve_step, supported_steps)

        frame = self.write_corner_frame()
        if not self.has_parity(self._cube, frame):
            return solve_step(what), False

        # 2. The last layer, as far as it goes: two corners stay swapped
        self._bring_last_layer_up()
        self._solve_last_layer_leaving_two_corners_swapped(solve_step, what)

        # 3. The fix: one E, with the last layer on top
        self._bring_last_layer_up()
        with self._op.annotation.annotate(
            h1="Void Cube parity: two corners are swapped",
            h2="E: middle layer, like D (front -> right)",
            h3="then re-solve the middle layer and the last layer",
        ):
            self._op.play(Algs.E)

        # 4. Re-solve the middle layer and finish
        self.write_corner_frame()
        return solve_step(what), True

    def _solve_first_two_layers(self,
                                solve_step: Callable[[SolveStep], SolverResults],
                                supported_steps: Sequence[SolveStep]) -> None:
        if SolveStep.L2 in supported_steps:
            solve_step(SolveStep.L2)
        elif SolveStep.F2L in supported_steps:
            solve_step(SolveStep.F2L)
        else:
            # Solvers without a first-two-layers step (e.g. Kociemba): build
            # them with the beginner method, as a person would.
            from cube.domain.solver import Solvers
            from cube.domain.solver.SolverName import SolverName

            Solvers.by_name(SolverName.LBL, self._op).solve(
                debug=None, animation=None, what=SolveStep.L2)

    def _last_layer_face(self) -> FaceName | None:
        """The face whose layer is the only one not solved (corners' frame)."""
        cube = self._cube
        frame = self.corner_frame(cube)

        def home(stickers: Sequence[PartEdge]) -> bool:
            return all(pe.color == frame[_FACES.index(pe.face.name)] for pe in stickers)

        pieces = [*self._corner_stickers(cube), *self._edge_stickers(cube)]
        for fn in _FACES:
            if all(home(st) for st in pieces if all(pe.face.name != fn for pe in st)):
                return fn
        return None

    def _bring_last_layer_up(self) -> None:
        face = self._last_layer_face()
        if face is None or face == FaceName.U:
            return
        alg = self._cube.layout.get_bring_face_alg(FaceName.U, face).simplify()
        with self._op.annotation.annotate(h2="Last layer on top"):
            self._op.play(alg)

    def _solve_last_layer_leaving_two_corners_swapped(
            self,
            solve_step: Callable[[SolveStep], SolverResults],
            what: SolveStep) -> None:
        """Play the last-layer moves that leave only UFR and UBR swapped."""
        op = self._op
        cube = self._cube

        # Work the moves out on the cube with UFR/UBR swapped back (a normal 3x3)
        swap_ufr_ubr(cube)
        self.write_corner_frame()
        moves: list[Alg] = []
        try:
            with op.with_animation(animation=False), op.save_history():
                n = len(op.history())
                solve_step(what)
                moves = list(op.history()[n:])
                for alg in reversed(moves):
                    op.play(alg, True, animation=False)
        finally:
            swap_ufr_ubr(cube)
            self.write_corner_frame()

        # Play them on the real cube
        for alg in moves:
            op.play(alg)


def swap_ufr_ubr(cube: Cube) -> None:
    """Swap the stickers of the UFR and UBR corners, as a T-perm moves them.

    UFR -> UBR keeps the U sticker on U, F goes to R, R goes to B (a quarter
    turn about U), and back. Used to work out the last-layer moves of a cube
    with Void Cube parity; the stickers are always swapped back.
    """
    up, front, right, back = cube.up, cube.front, cube.right, cube.back
    ufr = front.corner_top_right.slice
    ubr = right.corner_top_right.slice
    for f1, f2 in ((up, up), (front, right), (right, back)):
        e1 = ufr.get_face_edge(f1)
        e2 = ubr.get_face_edge(f2)
        e1._color, e2._color = e2._color, e1._color
    cube.reset_after_faces_changes()
