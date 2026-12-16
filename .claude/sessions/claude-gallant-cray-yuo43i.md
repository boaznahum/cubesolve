# Session: Void Cube support (branch claude/gallant-cray-yuo43i)

## Goal
Add Void Cube (3x3 without centers) support: display, solved check, solver with
Void Cube parity handling.

## Design
- `Cube.void_mode` (user switch, kept across reset/size change), `Cube.is_void`
  (void_mode and size == 3), `Cube.is_void_center(part_slice)`.
- `Cube.solved` in void mode -> `Face.solved_ignoring_center` on all faces.
- `VoidCubeAligner` (src/cube/domain/solver/common/): BFS over the 24 center
  arrangements reachable by M/E/S, picks the one matching most corners (ties by
  colors only). Odd quarter-turn distance = Void parity.
- Parity fix = a single annotated `E` (user's request: U and D layers stay, easier
  to follow than M). Reported as `ParityType.VoidCenter`.
- Hooked in `AbstractSolver.solve()` (all solvers): early return if void-solved,
  else `fix_parity()`, then `_solve_impl()` (solves relative to hidden centers).
- Rendering: pyglet2 (`_modern_gl_face.py`), WebGL (`CubeStateSerializer.py`),
  console (`ConsoleViewer.py`) draw void centers as `Color.UNCOLORED` (now dark
  gray 0.12, was an unrendered 0.5 sentinel), no texture/markers.
- Command `VOID_MODE_TOGGLE` on key `V`, help entry, README section.

## Status
- tests/solvers/test_void_cube.py: 34 tests pass (slice table vs model, solved
  check, the 2-corner-swap state, LBL/CFOP/Kociemba solves, parity frequency).
- ruff, mypy, pyright clean (fixed pre-existing Linux mypy error on msvcrt.getwch).
- Tests need a display for pyglet: run with `xvfb-run -a`.

## WebGL Void button (v1.86)
- `static/index.html`: `#btn-void` (data-cmd="toggle_void") next to Anim.
- `SessionState.void_mode` -> `toolbar.void_mode` -> `AppState.voidMode`;
  `Toolbar.js` shows Void:ON/OFF, green only when ON and size is 3x3.
- `ClientSession`: "toggle_void" -> `Commands.VOID_MODE_TOGGLE`, refused unless FSM
  is IDLE/READY; `FlowStateMachine._BUTTON_TABLE["toggle_void"]` disables the button
  while solving/playing/editing. Tests in tests/webgl/test_flow_state_machine.py.
- Checked by hand in headless Chromium (three.js served from npm tarball because the
  CDN is blocked here). tests/webgl E2E cannot run in this container (Playwright
  browser build mismatch + CDN blocked).

## Ruwix's one-sequence fix (v1.86.2)
- Boaz's decision (relayed via the cubes-solutions session, confirmed by Boaz here):
  drop the 19-move Kociemba two-corner swap, use Ruwix's `M U M U' M' U' M' U2 M U'`
  (https://ruwix.com/twisty-puzzles/void-cube/), credited in the README. The solver
  keeps playing E.
- Tests build the parity cases by painting stickers (`_paint_parity_case`: T-perm's
  corner or edge stickers + centers as after one E), so no solving sequence is
  needed to set them up. Ruwix: on solved = (0 corners, 3 edges) out, parity flips;
  on both cases (after scramble + CFOP solve, seeds 0-4) the bottom two layers are
  unchanged, the parity is gone, and the solver finishes with no Void parity.

## Solver no longer reads the hidden centers (v1.86.3)
- Boaz: the solver was "cheating" by using the hidden center colors.
- `VoidCubeAligner.prepare()` picks the frame from the corners only (24 orientations
  of `cube.original_scheme`, most corners in place, ties by color names), WRITES it
  onto the centers (never reads them), checks corner-vs-edge permutation parity in
  that frame, plays one E if odd, then writes the frame again.
- `find_alignment` / `fix_parity` / `VoidAlignment` removed.
- Leaving Void mode: `make_centers_consistent()` (frame, or frame turned by one E if
  parity) so the visible 3x3 is reachable and solvable.
- Test `test_void_solver_does_not_read_hidden_centers`: same scramble, garbage hidden
  centers, identical moves (LBL/CFOP/Kociemba). Checked it fails if prepare does
  not overwrite the centers.

## Parity found at the last layer, like a person (v1.86.4)
- Boaz: detecting parity at the start (and playing E on the scrambled cube) is not
  what a person can do; the tutorial finds it at the end. Asked to change and publish.
- `VoidCubeAligner.solve()`: write corners' frame; first two layers (L2 / F2L /
  beginner L2 helper for Kociemba etc.); if parity: last layer on top, LL moves worked
  out on the cube with UFR/UBR swapped back (`swap_ufr_ubr`), played on the real cube
  -> exactly two corners swapped; heading + E; re-solve. Nested solvers skip the flow
  (`is_solving`). `prepare()` removed.
- Tests: all user-visible 3x3 solvers (LBL, CFOP, Kociemba, Cage, Big LBL) solve seeds
  0-9; on seeds 0/2/3 the state just before the heading is exactly 2 corners wrong on
  U, E keeps U and D; swap_ufr_ubr == T-perm on corners.

## Next steps / ideas
- Status bar could show "Void" when the mode is on.
- v1.86.4: user asked to publish.
