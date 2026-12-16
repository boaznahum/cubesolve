"""Void Cube tests: a 3x3 without centers.

See ``cube.domain.solver.common.VoidCubeAligner`` for the background:
on a Void Cube the centers are hidden, so a middle slice quarter turn is
invisible and the cube can show "two corners swapped" parity.
"""
from __future__ import annotations

import pytest

from cube.application.AbstractApp import AbstractApp
from cube.domain.algs.Alg import Alg
from cube.domain.algs.Algs import Algs
from cube.domain.model import Cube
from cube.domain.model.FaceName import FaceName
from cube.domain.solver import Solvers
from cube.domain.solver.common.VoidCubeAligner import VoidCubeAligner, _turn_frame
from cube.domain.solver.SolverName import SolverName

# Ruwix's one-sequence Void Cube parity fix, from
# https://ruwix.com/twisty-puzzles/void-cube/ (M turns like L).
# Hold: solved bottom face down, the parity in the top layer.
RUWIX_PARITY_ALG = "M U M U' M' U' M' U2 M U'"

# T-perm: swaps corners UFR/UBR and edges UL/UR. Used only to read which
# stickers a two-corner (or two-edge) swap shows; never played on the test cube.
_T_PERM = "R U R' U' R' F R2 U' R' U' R U R' F'"

# Sticker cells (face, row-major index; row 0 is the bottom row) that a
# T-perm changes: the UFR/UBR corners, and the UL/UR edges.
_CORNER_SWAP_CELLS = [("F", 8), ("B", 6), ("R", 6), ("R", 8)]
_EDGE_SWAP_CELLS = [("L", 7), ("R", 7)]

_SOLVERS = [SolverName.LBL, SolverName.CFOP, SolverName.KOCIEMBA]


def _void_app() -> AbstractApp:
    app = AbstractApp.create_app(cube_size=3)
    app.cube.void_mode = True
    return app


def _fully_solved(cube: Cube) -> bool:
    """Solved including the hidden centers."""
    return all(f.solved for f in cube.faces)


def _paint_parity_case(app: AbstractApp, cells: list[tuple[str, int]]) -> None:
    """Turn a solved cube into a Void Cube parity case by painting stickers.

    The case is built without any solving sequence, so the tests that fix it
    are not circular: the given cells get the stickers a T-perm would show
    there (two corners, or two edges, swapped), and the hidden centers get
    the arrangement one E move gives. That makes it a position a real Void
    Cube can reach: corners odd, edges even, centers odd.
    """
    from cube.presentation.gui.backends.webgl.CubeStateSerializer import (
        apply_cube_colors,
        extract_cube_color_names,
    )

    cube = app.cube
    assert _fully_solved(cube)
    names = extract_cube_color_names(cube)

    t_perm = Algs.parse(_T_PERM)
    app.op.play(t_perm, animation=False)
    swapped = extract_cube_color_names(cube)
    app.op.play(t_perm.inv(), animation=False)

    app.op.play(Algs.E, animation=False)
    centers_after_e = extract_cube_color_names(cube)
    app.op.play(Algs.E.prime, animation=False)

    for face in names:
        names[face][4] = centers_after_e[face][4]
    for face, i in cells:
        names[face][i] = swapped[face][i]
    apply_cube_colors(cube, names)


def _bottom_two_layers(cube: Cube) -> dict[str, list[str]]:
    """Sticker names of the D face and the lower two rows of the side faces (centers left out)."""
    from cube.presentation.gui.backends.webgl.CubeStateSerializer import extract_cube_color_names

    names = extract_cube_color_names(cube)
    result = {"D": [c for i, c in enumerate(names["D"]) if i != 4]}
    for face in ("F", "R", "B", "L"):
        result[face] = [c for i, c in enumerate(names[face][:6]) if i != 4]
    return result


@pytest.mark.parametrize("slice_name", ["M", "E", "S"])
def test_slice_center_cycles_match_model(slice_name: str) -> None:
    """The aligner's slice table moves centers the way the model does."""
    app = AbstractApp.create_app(cube_size=3)
    before = VoidCubeAligner.current_frame(app.cube)
    app.op.play(Algs.parse(slice_name), animation=False)
    assert VoidCubeAligner.current_frame(app.cube) == _turn_frame(before, slice_name, 1)


def test_void_only_on_3x3() -> None:
    app = _void_app()
    assert app.cube.is_void
    app.cube.reset(4)
    assert app.cube.void_mode
    assert not app.cube.is_void
    app.cube.reset(3)
    assert app.cube.is_void


def test_void_solved_ignores_centers() -> None:
    app = _void_app()
    cube = app.cube
    assert cube.solved

    # A single slice turn moves 4 edges: not solved, even on a Void Cube
    app.op.play(Algs.M, animation=False)
    assert not cube.solved
    app.op.play(Algs.M.prime, animation=False)
    assert cube.solved

    # Whole-cube rotations keep it solved
    app.op.play(Algs.parse("x y z'"), animation=False)
    assert cube.solved


def test_void_center_hidden_only_in_void_mode() -> None:
    app = AbstractApp.create_app(cube_size=3)
    cube = app.cube
    center = cube.front.center.get_slice((0, 0))
    corner = cube.front.corner_top_left.slice
    assert not cube.is_void_center(center)
    cube.void_mode = True
    assert cube.is_void_center(center)
    assert not cube.is_void_center(corner)


def test_two_corners_swapped_is_void_parity() -> None:
    """The state from the user's question: two corners swapped on a Void Cube."""
    app = _void_app()
    cube = app.cube
    _paint_parity_case(app, _CORNER_SWAP_CELLS)

    # In the frame the corners define, 6 corners are home and 2 are swapped:
    # corner parity is odd, edge parity even. That is the Void parity.
    assert VoidCubeAligner.has_parity(cube)
    assert not cube.solved
    corners_frame = VoidCubeAligner.corner_frame(cube)
    assert VoidCubeAligner.corners_matching(cube, corners_frame) == 6

    solver = Solvers.by_name(SolverName.LBL, app.op)
    result = solver.solve(debug=False, animation=False)
    assert cube.solved
    assert result.was_void_center_parity is not None


def test_single_slice_turn_needs_parity_fix() -> None:
    """From solved, a single M is undone by the aligner with Void parity."""
    app = _void_app()
    app.op.play(Algs.M, animation=False)
    solver = Solvers.by_name(SolverName.LBL, app.op)
    result = solver.solve(debug=False, animation=False)
    assert app.cube.solved
    assert _fully_solved(app.cube)
    assert result.was_void_center_parity is not None


def test_solved_void_cube_plays_nothing() -> None:
    app = _void_app()
    app.op.play(Algs.parse("x2 y"), animation=False)
    count_before = app.op.count
    Solvers.by_name(SolverName.CFOP, app.op).solve(debug=False, animation=False)
    assert app.op.count == count_before


@pytest.mark.parametrize("solver_name", _SOLVERS, ids=lambda s: s.value)
@pytest.mark.parametrize("seed", range(8))
def test_void_solve(solver_name: SolverName, seed: int) -> None:
    app = _void_app()
    app.scramble(seed, None, animation=False, verbose=False)
    solver = Solvers.by_name(solver_name, app.op)
    solver.solve(debug=False, animation=False)
    assert app.cube.solved
    # The solver wrote the corners' frame onto the hidden centers
    # and solved relative to it, so they end up solved too.
    assert _fully_solved(app.cube)


def test_void_parity_happens_in_scrambles() -> None:
    """Over many scrambles, some have Void parity and some do not."""
    app = _void_app()
    parities: list[bool] = []
    for seed in range(12):
        app.scramble(seed, None, animation=False, verbose=False)
        result = Solvers.by_name(SolverName.KOCIEMBA, app.op).solve(debug=False, animation=False)
        assert app.cube.solved
        parities.append(result.was_void_center_parity is not None)
    assert any(parities)
    assert not all(parities)


def test_webgl_serializer_hides_void_centers() -> None:
    from cube.domain.model.Color import Color, color2rgb_int
    from cube.presentation.gui.backends.webgl.CubeStateSerializer import extract_cube_state

    app = AbstractApp.create_app(cube_size=3)
    hole = list(color2rgb_int(Color.UNCOLORED))

    def center_colors() -> list[list[int]]:
        state = extract_cube_state(app.cube)
        return [face["colors"][4] for face in state["faces"].values()]

    assert hole not in center_colors()
    app.cube.void_mode = True
    assert all(c == hole for c in center_colors())


def _face_stickers(cube: Cube, face_name: str) -> list[object]:
    face = next(f for f in cube.faces if f.name.name == face_name)
    return [p.face_color(face) for p in (*face.corners, *face.edges)]


def _solve_and_split_at_parity_fix(app: AbstractApp,
                                   solver_name: SolverName) -> tuple[list[Alg], list[Alg]] | None:
    """Solve, and return the moves (before the Void parity heading, from it on).

    The cube is left as it was before solving. None if there was no parity.
    """
    from cube.presentation.gui.backends.webgl.CubeStateSerializer import (
        apply_cube_colors,
        extract_cube_color_names,
    )

    start = extract_cube_color_names(app.cube)
    n = len(app.op.history())
    result = Solvers.by_name(solver_name, app.op).solve(debug=False, animation=False)
    assert app.cube.solved
    algs = list(app.op.history()[n:])
    apply_cube_colors(app.cube, start)
    if result.was_void_center_parity is None:
        return None
    at = next(i for i, a in enumerate(algs) if "Void Cube parity" in str(a))
    return algs[:at], algs[at:]


_ALL_3X3_SOLVERS = [s for s in SolverName
                    if s.meta.user_visible and s.meta.implemented and s.meta.get_skip_reason(3) is None]


@pytest.mark.parametrize("solver_name", _ALL_3X3_SOLVERS, ids=lambda s: s.value)
@pytest.mark.parametrize("seed", [0, 2, 3])
def test_parity_is_found_at_the_last_layer_like_a_person(solver_name: SolverName, seed: int) -> None:
    """Like a person: the first two layers and the last layer get solved, two
    corners stay swapped, and only then one E fixes it, keeping U and D."""
    app = _void_app()
    cube = app.cube
    app.scramble(seed, None, animation=False, verbose=False)
    split = _solve_and_split_at_parity_fix(app, solver_name)
    assert split is not None, "scrambles 0, 2, 3 have Void parity"
    before_fix, fix_and_rest = split

    for alg in before_fix:
        app.op.play(alg, animation=False)

    # Just before the fix: exactly two corners swapped, everything else home,
    # and the last layer (with the two corners) on top
    assert _wrong_pieces_in_corners_frame(cube) == (2, 0)
    frame = VoidCubeAligner.corner_frame(cube)
    up = cube.up
    faces = list(FaceName)
    wrong_on_top = [c for c in up.corners
                    if not all(pe.color == frame[faces.index(pe.face.name)]
                               for pe in c.slice.edges)]
    assert len(wrong_on_top) == 2

    # The fix is one E: U and D do not move
    moves = [a for a in fix_and_rest if a.count() > 0]
    assert str(moves[0]) == str(Algs.E)
    up_before = _face_stickers(cube, "U")
    down_before = _face_stickers(cube, "D")
    app.op.play(Algs.E, animation=False)
    assert _face_stickers(cube, "U") == up_before
    assert _face_stickers(cube, "D") == down_before

    for alg in fix_and_rest:
        if alg is not moves[0]:
            app.op.play(alg, animation=False)
    assert cube.solved


@pytest.mark.parametrize("solver_name", _ALL_3X3_SOLVERS, ids=lambda s: s.value)
@pytest.mark.parametrize("seed", range(10))
def test_every_solver_solves_void_cube(solver_name: SolverName, seed: int) -> None:
    app = _void_app()
    app.scramble(seed, None, animation=False, verbose=False)
    Solvers.by_name(solver_name, app.op).solve(debug=False, animation=False)
    assert app.cube.solved


def test_swap_ufr_ubr_is_what_a_t_perm_does_to_the_corners() -> None:
    from cube.domain.solver.common.VoidCubeAligner import swap_ufr_ubr

    def corner_stickers(cube: Cube) -> list[object]:
        return [pe.color for c in cube.corners for pe in c.slice.edges]

    a = _void_app()
    b = _void_app()
    for app in (a, b):
        app.op.play(Algs.parse("R U F' L2 B D'"), animation=False)
    a.op.play(Algs.parse(_T_PERM), animation=False)
    swap_ufr_ubr(b.cube)
    assert corner_stickers(a.cube) == corner_stickers(b.cube)


def _wrong_pieces_in_corners_frame(cube: Cube) -> tuple[int, int]:
    """(wrong corners, wrong edges) relative to the frame the corners define."""

    frame = VoidCubeAligner.corner_frame(cube)
    order = tuple(FaceName)

    def home(edges: object) -> bool:
        return all(pe.color == frame[order.index(pe.face.name)] for pe in edges)  # type: ignore[attr-defined]

    wrong_corners = sum(1 for c in cube.corners if not home(c.slice.edges))
    wrong_edges = sum(1 for e in cube.edges if not home(e.get_slice(0).edges))
    return wrong_corners, wrong_edges


def test_parity_cases_are_what_they_claim() -> None:
    """The painted cases: two corners, or two edges, swapped, with Void parity."""
    for cells, expected in ((_CORNER_SWAP_CELLS, (2, 0)), (_EDGE_SWAP_CELLS, (0, 2))):
        app = _void_app()
        _paint_parity_case(app, cells)
        assert app.cube.is_sanity(force_check=True)
        assert not app.cube.solved
        assert VoidCubeAligner.has_parity(app.cube)
        assert _wrong_pieces_in_corners_frame(app.cube) == expected


def test_ruwix_alg_on_solved_cube() -> None:
    """On a solved Void Cube, Ruwix's sequence flips the parity and moves no corners:
    UF and UR swap and UL flips in place (3 edges out of place)."""
    app = _void_app()
    app.op.play(Algs.parse(RUWIX_PARITY_ALG), animation=False)

    assert not app.cube.solved
    assert VoidCubeAligner.has_parity(app.cube)
    assert _wrong_pieces_in_corners_frame(app.cube) == (0, 3)


@pytest.mark.parametrize("case", ["corners", "edges"])
@pytest.mark.parametrize("seed", range(5))
def test_ruwix_alg_fixes_parity_after_scramble_and_solve(seed: int, case: str) -> None:
    """Scramble and solve, set up the parity case, then Ruwix's sequence fixes the
    parity: the bottom two layers are as before, and the solver finishes the
    last layer with no Void parity left to fix."""
    app = _void_app()
    cube = app.cube
    app.scramble(seed, None, animation=False, verbose=False)
    Solvers.by_name(SolverName.CFOP, app.op).solve(debug=False, animation=False)
    assert _fully_solved(cube)

    _paint_parity_case(app, _CORNER_SWAP_CELLS if case == "corners" else _EDGE_SWAP_CELLS)
    assert VoidCubeAligner.has_parity(cube)
    bottom_before = _bottom_two_layers(cube)

    app.op.play(Algs.parse(RUWIX_PARITY_ALG), animation=False)

    assert not VoidCubeAligner.has_parity(cube)
    assert _bottom_two_layers(cube) == bottom_before

    result = Solvers.by_name(SolverName.CFOP, app.op).solve(debug=False, animation=False)
    assert cube.solved
    assert result.was_void_center_parity is None


def _scramble_hidden_centers(cube: Cube, seed: int) -> None:
    """Give the hidden centers arbitrary colors (even impossible ones)."""
    import random

    from cube.domain.model.Color import Color

    rng = random.Random(seed)
    colors = [c for c in Color if c is not Color.UNCOLORED]
    VoidCubeAligner.write_centers(cube, tuple(rng.choice(colors) for _ in range(6)))


@pytest.mark.parametrize("solver_name", _SOLVERS, ids=lambda s: s.value)
@pytest.mark.parametrize("seed", range(4))
def test_void_solver_does_not_read_hidden_centers(solver_name: SolverName, seed: int) -> None:
    """The solver must not peek at the centers a real Void Cube does not have.

    Solve the same scramble several times, each time with different garbage
    in the hidden centers: the moves played must be the same every time.
    """
    from cube.presentation.gui.backends.webgl.CubeStateSerializer import (
        apply_cube_colors,
        extract_cube_color_names,
    )

    app = _void_app()
    app.scramble(seed, None, animation=False, verbose=False)
    scrambled = extract_cube_color_names(app.cube)

    solutions: list[list[str]] = []
    for centers_seed in range(3):
        apply_cube_colors(app.cube, scrambled)
        if centers_seed:
            _scramble_hidden_centers(app.cube, 100 * seed + centers_seed)
        history_before = len(app.op.history())
        Solvers.by_name(solver_name, app.op).solve(debug=False, animation=False)
        assert app.cube.solved
        solutions.append([str(a) for a in app.op.history()[history_before:] if a.count() > 0])

    assert solutions[1] == solutions[0]
    assert solutions[2] == solutions[0]


@pytest.mark.parametrize("cells", [_CORNER_SWAP_CELLS, _EDGE_SWAP_CELLS], ids=["corners", "edges"])
def test_leaving_void_mode_gives_a_solvable_3x3(cells: list[tuple[str, int]]) -> None:
    """Turning Void off gives the centers colors that make a normal 3x3,
    even when the Void Cube has parity and the hidden centers are garbage."""
    from types import SimpleNamespace

    from cube.presentation.gui.commands import Commands
    from cube.presentation.gui.commands.base import CommandContext

    app = _void_app()
    _paint_parity_case(app, cells)
    _scramble_hidden_centers(app.cube, 7)
    stickers_before = [_face_stickers(app.cube, f) for f in "UDFBRL"]

    # The toolbar's Void button / key V
    ctx = CommandContext(window=SimpleNamespace(app=app))  # type: ignore[arg-type]
    Commands.VOID_MODE_TOGGLE.execute(ctx)
    assert not app.cube.void_mode

    assert [_face_stickers(app.cube, f) for f in "UDFBRL"] == stickers_before
    assert app.cube.is_sanity(force_check=True)
    Solvers.by_name(SolverName.LBL, app.op).solve(debug=False, animation=False)
    assert _fully_solved(app.cube)
