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

## Next steps / ideas
- WebGL browser toolbar has no Void button (key V works via key forwarding).
- Status bar could show "Void" when the mode is on.
- Not committed yet: waiting for user approval.
