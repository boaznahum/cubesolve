"""Void Cube tests: a 3x3 without centers.

See ``cube.domain.solver.common.VoidCubeAligner`` for the background:
on a Void Cube the centers are hidden, so a middle slice quarter turn is
invisible and the cube can show "two corners swapped" parity.
"""
from __future__ import annotations

import pytest

from cube.application.AbstractApp import AbstractApp
from cube.domain.algs.Algs import Algs
from cube.domain.model import Cube
from cube.domain.solver import Solvers
from cube.domain.solver.common.VoidCubeAligner import VoidCubeAligner, _turn_frame
from cube.domain.solver.SolverName import SolverName

# A 3x3 state that, on a Void Cube, shows exactly two corners swapped
# (UFR <-> UBR) and everything else solved. It is the inverse of a
# 19-move solution found with the Kociemba solver for that state.
_TWO_CORNERS_SWAPPED_SOLUTION = "U R U B D2 F2 R' D F' L' F B2 D' F2 D2 L2 U' R2 L2"

_SOLVERS = [SolverName.LBL, SolverName.CFOP, SolverName.KOCIEMBA]


def _void_app() -> AbstractApp:
    app = AbstractApp.create_app(cube_size=3)
    app.cube.void_mode = True
    return app


def _fully_solved(cube: Cube) -> bool:
    """Solved including the hidden centers."""
    return all(f.solved for f in cube.faces)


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
    app.op.play(Algs.parse(_TWO_CORNERS_SWAPPED_SOLUTION).inv(), animation=False)

    # Relative to the corners' frame, exactly two corners are out of place,
    # and the centers must move by a slice quarter turn: that is the parity.
    alignment = VoidCubeAligner.find_alignment(cube)
    assert alignment.parity
    assert len(alignment.moves) == 1

    # In the frame the corners define, 6 corners are home and 2 are swapped
    assert not cube.solved
    (slice_name, turns), = alignment.moves
    corners_frame = _turn_frame(VoidCubeAligner.current_frame(cube), slice_name, turns)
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
    # The regular solver solves relative to the hidden centers,
    # so they end up solved too.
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


def test_parity_fix_is_one_e_move_keeping_top_and_bottom() -> None:
    """The parity fix is a single E: the U and D layers do not move."""
    app = _void_app()
    cube = app.cube
    app.op.play(Algs.parse(_TWO_CORNERS_SWAPPED_SOLUTION).inv(), animation=False)

    up_before = _face_stickers(cube, "U")
    down_before = _face_stickers(cube, "D")
    history_before = len(app.op.history())

    aligner = VoidCubeAligner(app.op)
    assert aligner.fix_parity()

    # Headings (the on-screen explanation) are in the history too; keep moves only
    played = [a for a in app.op.history()[history_before:] if a.count() > 0]
    assert [str(a) for a in played] == [str(Algs.E)]
    assert _face_stickers(cube, "U") == up_before
    assert _face_stickers(cube, "D") == down_before

    # The parity is gone: a second look plays nothing
    history_after = len(app.op.history())
    assert not aligner.fix_parity()
    assert len(app.op.history()) == history_after


def _wrong_pieces_in_corners_frame(cube: Cube) -> tuple[int, int]:
    """(wrong corners, wrong edges) relative to the frame the corners define."""
    from cube.domain.model.FaceName import FaceName

    alignment = VoidCubeAligner.find_alignment(cube)
    frame = VoidCubeAligner.current_frame(cube)
    for name, n in alignment.moves:
        frame = _turn_frame(frame, name, n)
    order = tuple(FaceName)

    def home(edges: object) -> bool:
        return all(pe.color == frame[order.index(pe.face.name)] for pe in edges)  # type: ignore[attr-defined]

    wrong_corners = sum(1 for c in cube.corners if not home(c.slice.edges))
    wrong_edges = sum(1 for e in cube.edges if not home(e.get_slice(0).edges))
    return wrong_corners, wrong_edges


def test_two_corner_swap_alg_swaps_only_two_corners() -> None:
    """Played on a solved Void Cube, the 19-move algorithm swaps exactly two
    corners and moves nothing else (checked forward, not via its inverse)."""
    app = _void_app()
    app.op.play(Algs.parse(_TWO_CORNERS_SWAPPED_SOLUTION), animation=False)

    assert not app.cube.solved
    assert VoidCubeAligner.find_alignment(app.cube).parity
    assert _wrong_pieces_in_corners_frame(app.cube) == (2, 0)


@pytest.mark.parametrize("seed", range(5))
def test_two_corner_swap_alg_after_scramble_and_solve(seed: int) -> None:
    """Scramble, solve with the solver, create the two-corner swap, fix it with the algorithm."""
    app = _void_app()
    cube = app.cube
    app.scramble(seed, None, animation=False, verbose=False)
    Solvers.by_name(SolverName.CFOP, app.op).solve(debug=False, animation=False)
    assert cube.solved

    app.op.play(Algs.parse(_TWO_CORNERS_SWAPPED_SOLUTION).inv(), animation=False)
    assert not cube.solved
    assert _wrong_pieces_in_corners_frame(cube) == (2, 0)

    app.op.play(Algs.parse(_TWO_CORNERS_SWAPPED_SOLUTION), animation=False)
    assert cube.solved
