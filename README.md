


# Python Big Cube Solver - A place to develop your algorithm

Yet another Big Cube solver
Python

Don't search for sophisticated algorithm, my challenge was exactly the contrary - to mimic the way I solve the cube – a
very beginner solver. So, when animation is turn on – you even can see how the cube does a whole rotate just to put the
parts in front face – the way I know to solve.

But the code is organized(see below) in such way that you can enhance and even replace the solver, the model and the
viewer are totally seperated from other layers(as should be :wink:)

## Credits:
[Ruwix](https://ruwix.com/the-rubiks-cube/notation/advanced)

[cubing](https://alg.cubing.net/?alg=mx)

[Daniel Walton (dwalton76)](https://github.com/dwalton76/rubiks-cube-NxNxN-solver) — The Dwalton solver is inspired by his rubiks-cube-NxNxN-solver project, which uses precomputed lookup/pruning tables with IDA* search based on Herbert Kociemba's two-phase algorithm.

[Herbert Kociemba](http://kociemba.org/cube.htm) — Two-phase algorithm for optimal 3x3 cube solving, the foundation of the Dwalton table-based solver.

## Installing and running

Better to create a virtual environment, then

```
  python -m pip install -U -r requirements.txt
  python main_g.py

```

### Recent Updates

**Dependencies Cleanup** - Removed unused dependencies:
- ✅ Removed unused `glooey` dependency
- Staying on `pyglet 1.5.x` (codebase uses deprecated OpenGL 1.x functions)
- Future: Gradual migration to modern OpenGL planned

https://user-images.githubusercontent.com/3913990/172692615-eb9aacf8-bc06-4a95-9aeb-c8ddd9519647.mp4

## Quick Help

**Click the "Help" button in the GUI** to print detailed keyboard and mouse help to the console. This shows all available commands organized by category.

## Keyboard/Mouse Control

    This can also be done by dragging mouse + right button

### Modes

    O - Turn animation on/off
    Ctrl+O - Turn on/off solver debug level
    Alt+O - Turn on/off cube sanity (corruption) check (run after each step)
    Shift+Up/Down or Num Pad +/- - Change animation speed
    +/- (EQUAL/MINUS) - Change cube size

    S - During animation, stop the solver
    Q - Quit application (during animation: abort and quit)

    Ctrl+Space - Enter/exit single step mode. In this mode, animation is suspended until user hits 'SPACE' (or Ctrl+SPACE)
                 Very useful for debugging new algorithms
    SPACE - In single step mode, advance to next step

    \ - Switch solver

### Face Rotate and Slicing

    R, L, F, B, U, D - As usual - rotate faces
    X, Y, Z - Entire cube over R, U and F axes
    M, E, S - Single middle slice over L, D and F
    m, e, s - All middle slices (lowercase, MM/EE/SS in code)
    2F, 2R, 3R ... - Inner slice (SiGN standard: nth layer from face)

According to: [Ruwix](https://ruwix.com/the-rubiks-cube/notation/advanced) and [cubing](https://alg.cubing.net/?alg=mx)

    Ctrl+R/L/F/B/U/D - Adaptive wide rotations ([:-1]Rw, all-but-last layers)

    Shift + Face key - Rotate face counterclockwise (inverse)

    [ and ] - Control slice range (used with Shift/Alt modifiers)

    Drag mouse on corner face to rotate this face (TBD - fix it to rotate the adjacent face)
    On edge, if parallel to wing then slice that wing, otherwise rotate face according to parallel direction of edge
    On center pieces - slice according to direction

    Shift/Ctrl + Mouse click on wing/corner - Rotate slice/face clockwise/counterclockwise

### Panning

    Alt + Mouse drag
    Arrow keys (Up/Down/Left/Right)

### Zoom In/Out

    Ctrl+Up/Down - Zoom in/out
    Mouse wheel

### Rotating Model

    Mouse + Right button - Rotate model

    Ctrl+X/Y/Z - Rotate around X/Y/Z axis (negative direction)
    Alt+X/Y/Z - Rotate around X/Y/Z axis (positive direction)

### LBD Faces Shadow
    F10/F11/F12 - Toggle on/off shadowing of L, D and B faces

https://user-images.githubusercontent.com/3913990/172851026-05582a7f-1c12-4732-a18f-719876cb7b59.mp4

### Lighting (pyglet2 backend only)
    Ctrl+[ - Decrease ambient light brightness
    Ctrl+] - Increase ambient light brightness
    Ctrl+Shift+[ - Decrease background gray level
    Ctrl+Shift+] - Increase background gray level

    Brightness: Adjusts ambient lighting from 10% to 150%. Displayed as "Light:XX%".
    Background: Adjusts background from black (0%) to gray (50%). Displayed as "BG:XX%" when non-zero.
    Both work during animation.

### Textures (pyglet2 backend only)
    Ctrl+Shift+T - Cycle through texture sets (set1 → numbers → solid → ...)

    Textures allow you to put custom images (family photos, logos) on cube faces.
    Configure texture sets in `config.py`:

    ```python
    TEXTURE_SETS: list[str | None] = ["set1", "numbers", "family", None]
    ```

    Each texture set is a folder with 6 images: F.png, B.png, R.png, L.png, U.png, D.png
    Built-in presets are in `src/cube/resources/faces/`

    **Creating textures from family photos:**
    ```bash
    # Install dependencies (use existing venv)
    .venv_pyglet2/Scripts/pip.exe install opencv-python pillow

    # Step 1: Extract all faces from photos
    .venv_pyglet2/Scripts/python.exe make_face_textures.py extract "C:/Photos/Family" src/cube/resources/faces/family

    # Step 2: Review faces in src/cube/resources/faces/family/all_faces/
    #         Note which face numbers (001, 002, ...) you want to use

    # Step 3: Select 6 faces for the cube (F, B, R, L, U, D)
    .venv_pyglet2/Scripts/python.exe make_face_textures.py select src/cube/resources/faces/family 1 3 5 7 9 11

    # Add "family" to TEXTURE_SETS in config.py
    ```

### Full Mode (Focus Mode)
    F8 - Toggle full mode (hide toolbar & status text, show only cube + annotations)
    ESC - Exit full mode (return to normal view)

    In full mode, only the 3D cube and solver step annotations are visible.
    A small "X" button at the top-right corner also exits full mode.
    The "Full" button in the toolbar toggles full mode on.
    Configure `FULL_MODE = True` in config.py to start in full mode.

### Undo/Reset

    , (COMMA) - Undo last move (user or solver)

    C - Reset the cube
    Ctrl+C - Reset the cube and view
    Alt+C - Reset view only

### Scrambling

    0 to 9 - Scramble with different random seed (only 0 is animated)
    Shift/Alt + 0-9 - Special scramble variations
    Ctrl + 1-9 - Scramble with animation and step-by-step testing
    F9 - Special scramble with configured key

### Solving

    / - Solve the cube (see animation mode above)
    Shift+/ - Solve the cube instantly (no animation)
    F1 - First Layer
    Ctrl+F1 - First Layer cross only
    F2 - Second Layer
    F3 - Third Layer
    Ctrl+F3 - Third Layer cross only
    F4 - Big cube centers
    F5 - Big cube edges
    Ctrl + click on any toolbar solve button forces animation off

### Void Cube

Press `V`, or click **Void** in the WebGL toolbar, to toggle Void Cube mode: a 3x3 without centers. The centers are drawn
as empty holes, and the cube counts as solved when every face shows one color on
its corners and edges. The mode is kept across resets and size changes, and only
takes effect on a 3x3. Turning it off shows the centers again, colored to match the
corners.

**Void Cube parity.** Because the centers are invisible, a middle slice quarter
turn can leave the hidden centers a quarter turn away from the frame the corners
define. Solving relative to the corners then ends with two corners (or two edges)
swapped.

**The solver does not peek.** A real Void Cube has no centers, so the solver never
looks at the hidden ones. It decides which color goes on which side from the corners,
the way a person does, and works from corners and edges only.

**The solver finds it like a person.** It builds the first two layers, then solves
the last layer. With parity, the last layer ends with **two corners swapped**, as on
your real cube. Only then does it play a single `E`, under the heading "Void Cube
parity: two corners are swapped", re-solve the middle layer and finish the last
layer. It reports `Void Center` parity. (Kociemba and the other solvers without a
first-two-layers step build the first two layers with the beginner method.)

**The fix: one E move.**

- `E` turns only the **middle horizontal layer**, between the top (U) and bottom (D)
  layers, in the same direction as `D`: as seen from the front, the front middle
  edges move to the **right** (front → right → back → left).
- The top and bottom layers do not move, so a bottom face you have built stays as
  it is. Only the four middle-layer edges move; re-solve them afterwards.
- `E'` (front → left) fixes the parity just as well. The direction doesn't matter,
  only that it is a single quarter turn (not `E2`).

**Another way: one sequence.** Instead of `E` and re-solving the middle edges, hold the
solved bottom face down with the parity in the top layer and play
`M U M U' M' U' M' U2 M U'` (from [Ruwix](https://ruwix.com/twisty-puzzles/void-cube/);
`M` turns like `L`). The bottom two layers come back as they were, and the top layer
becomes an ordinary last-layer case. The solver itself still uses `E`.

### Recording
    Ctrl+P - Start/stop recording manual sequences, scrambling, solutions
    P - Play last recording
    Shift+P - Play last recording in reverse
    Alt+P - Reset (clear) last recording

    You can do nice things with it:
        Ctrl+P - Start recording
        1 - Scramble
        / - Solve
        Ctrl+P - Stop recording
        Shift+P - Play recording in reverse: (scramble, solve)' brings you back to solved cube

### Testing

    T - Run heavy testing on the solver. During this, GUI does not respond. TBD
    Alt+T - Rerun last test
    Ctrl+T - Rerun last scramble

    Use it if you are going to improve the solver

### Debug/Development (Internal)

    I - Print debug information (camera angles, distribution)
    W - Annotation test
    A - Special algorithm test

## Complete Command Reference

> **Note:** Key bindings shown below are for the **pyglet backend**. Other backends (tkinter, console, headless) may have different or limited key mappings.

All commands below can be executed via keyboard or programmatically via `--commands` CLI option:

```bash
python -m cube.main_any_backend --commands="SCRAMBLE_1,SOLVE_ALL,QUIT"
python -m cube.main_any_backend -c "SPEED_UP+SPEED_UP+SCRAMBLE_1+SOLVE_ALL+QUIT"
```

| Category | Key | Modifiers | Command | Description |
|----------|-----|-----------|---------|-------------|
| **Face Rotations** | R | - | `ROTATE_R` | Rotate right face clockwise |
| | R | Shift | `ROTATE_R_PRIME` | Rotate right face counter-clockwise |
| | R | Ctrl | `ROTATE_RW` | Wide rotation ([:-1]Rw) - all-but-last layers |
| | R | Ctrl+Shift | `ROTATE_RW_PRIME` | Wide rotation ([:-1]Rw') counter-clockwise |
| | L | - | `ROTATE_L` | Rotate left face clockwise |
| | L | Shift | `ROTATE_L_PRIME` | Rotate left face counter-clockwise |
| | L | Ctrl | `ROTATE_LW` | Wide rotation ([:-1]Lw) - all-but-last layers |
| | L | Ctrl+Shift | `ROTATE_LW_PRIME` | Wide rotation ([:-1]Lw') counter-clockwise |
| | U | - | `ROTATE_U` | Rotate up face clockwise |
| | U | Shift | `ROTATE_U_PRIME` | Rotate up face counter-clockwise |
| | U | Ctrl | `ROTATE_UW` | Wide rotation ([:-1]Uw) - all-but-last layers |
| | U | Ctrl+Shift | `ROTATE_UW_PRIME` | Wide rotation ([:-1]Uw') counter-clockwise |
| | D | - | `ROTATE_D` | Rotate down face clockwise |
| | D | Shift | `ROTATE_D_PRIME` | Rotate down face counter-clockwise |
| | D | Ctrl | `ROTATE_DW` | Wide rotation ([:-1]Dw) - all-but-last layers |
| | D | Ctrl+Shift | `ROTATE_DW_PRIME` | Wide rotation ([:-1]Dw') counter-clockwise |
| | F | - | `ROTATE_F` | Rotate front face clockwise |
| | F | Shift | `ROTATE_F_PRIME` | Rotate front face counter-clockwise |
| | F | Ctrl | `ROTATE_FW` | Wide rotation ([:-1]Fw) - all-but-last layers |
| | F | Ctrl+Shift | `ROTATE_FW_PRIME` | Wide rotation ([:-1]Fw') counter-clockwise |
| | B | - | `ROTATE_B` | Rotate back face clockwise |
| | B | Shift | `ROTATE_B_PRIME` | Rotate back face counter-clockwise |
| | B | Ctrl | `ROTATE_BW` | Wide rotation ([:-1]Bw) - all-but-last layers |
| | B | Ctrl+Shift | `ROTATE_BW_PRIME` | Wide rotation ([:-1]Bw') counter-clockwise |
| **Slice Moves** | M | - | `SLICE_M` | Middle slice (parallel to L) |
| | M | Shift | `SLICE_M_PRIME` | Middle slice counter-clockwise |
| | E | - | `SLICE_E` | Equatorial slice (parallel to D) |
| | E | Shift | `SLICE_E_PRIME` | Equatorial slice counter-clockwise |
| | S | - | `SLICE_S` | Standing slice (parallel to F) |
| | S | Shift | `SLICE_S_PRIME` | Standing slice counter-clockwise |
| **Cube Rotations** | X | - | `CUBE_X` | Rotate entire cube on R axis |
| | X | Shift | `CUBE_X_PRIME` | Rotate entire cube on R axis (inverse) |
| | Y | - | `CUBE_Y` | Rotate entire cube on U axis |
| | Y | Shift | `CUBE_Y_PRIME` | Rotate entire cube on U axis (inverse) |
| | Z | - | `CUBE_Z` | Rotate entire cube on F axis |
| | Z | Shift | `CUBE_Z_PRIME` | Rotate entire cube on F axis (inverse) |
| **Scramble** | 0 | - | `SCRAMBLE_0` | Scramble with seed 0 (animated) |
| | 1 | - | `SCRAMBLE_1` | Scramble with seed 1 |
| | 2 | - | `SCRAMBLE_2` | Scramble with seed 2 |
| | 3 | - | `SCRAMBLE_3` | Scramble with seed 3 |
| | 4 | - | `SCRAMBLE_4` | Scramble with seed 4 |
| | 5 | - | `SCRAMBLE_5` | Scramble with seed 5 |
| | 6 | - | `SCRAMBLE_6` | Scramble with seed 6 |
| | 7 | - | `SCRAMBLE_7` | Scramble with seed 7 |
| | 8 | - | `SCRAMBLE_8` | Scramble with seed 8 |
| | 9 | - | `SCRAMBLE_9` | Scramble with seed 9 |
| | F9 | - | `SCRAMBLE_F9` | Scramble with configured key |
| **Solve** | / | - | `SOLVE_ALL` | Solve the entire cube |
| | / | Shift | `SOLVE_ALL_NO_ANIMATION` | Solve instantly (no animation) |
| | F1 | - | `SOLVE_L1` | Solve layer 1 (cross + corners) |
| | F1 | Ctrl | `SOLVE_L1X` | Solve layer 1 cross only |
| | F2 | - | `SOLVE_L2` | Solve layer 2 |
| | F3 | - | `SOLVE_L3` | Solve layer 3 (OLL + PLL) |
| | F3 | Ctrl | `SOLVE_L3X` | Solve layer 3 cross only |
| | F4 | - | `SOLVE_CENTERS` | Solve big cube centers (NxN) |
| | F5 | - | `SOLVE_EDGES` | Solve big cube edges (NxN) |
| **View Control** | X | Ctrl | `VIEW_ALPHA_X_DEC` | Rotate view around X axis (negative) |
| | X | Alt | `VIEW_ALPHA_X_INC` | Rotate view around X axis (positive) |
| | Y | Ctrl | `VIEW_ALPHA_Y_DEC` | Rotate view around Y axis (negative) |
| | Y | Alt | `VIEW_ALPHA_Y_INC` | Rotate view around Y axis (positive) |
| | Z | Ctrl | `VIEW_ALPHA_Z_DEC` | Rotate view around Z axis (negative) |
| | Z | Alt | `VIEW_ALPHA_Z_INC` | Rotate view around Z axis (positive) |
| | Up | - | `PAN_UP` | Pan view up |
| | Down | - | `PAN_DOWN` | Pan view down |
| | Left | - | `PAN_LEFT` | Pan view left |
| | Right | - | `PAN_RIGHT` | Pan view right |
| | Up | Ctrl | `ZOOM_IN` | Zoom in |
| | Down | Ctrl | `ZOOM_OUT` | Zoom out |
| | C | Alt | `VIEW_RESET` | Reset view to default |
| **Animation** | Up or + (NumPad) | Shift or - | `SPEED_UP` | Increase animation speed |
| | Down or - (NumPad) | Shift or - | `SPEED_DOWN` | Decrease animation speed |
| | Space | - | `PAUSE_TOGGLE` | Pause/resume animation |
| | Space | Ctrl | `SINGLE_STEP_TOGGLE` | Toggle single-step mode |
| | S | - | `STOP_ANIMATION` | Stop animation (during animation only) |
| **Shadow** | F10 | - | `SHADOW_TOGGLE_L` | Toggle left face shadow |
| | F11 | - | `SHADOW_TOGGLE_D` | Toggle down face shadow |
| | F12 | - | `SHADOW_TOGGLE_B` | Toggle back face shadow |
| **Lighting** | [ | Ctrl | `BRIGHTNESS_DOWN` | Decrease brightness (pyglet2 only) |
| | ] | Ctrl | `BRIGHTNESS_UP` | Increase brightness (pyglet2 only) |
| | [ | Ctrl+Shift | `BACKGROUND_DOWN` | Decrease background gray (pyglet2 only) |
| | ] | Ctrl+Shift | `BACKGROUND_UP` | Increase background gray (pyglet2 only) |
| **Textures** | T | Ctrl+Shift | `TEXTURE_SET_CYCLE` | Cycle texture sets (pyglet2 only) |
| **Cube Size** | = | - | `SIZE_INC` | Increase cube size |
| | - | - | `SIZE_DEC` | Decrease cube size |
| **Void Cube** | V | - | `VOID_MODE_TOGGLE` | Toggle Void Cube mode (3x3 without centers) |
| **Slice Selection** | [ | - | `SLICE_START_INC` | Increase slice start index |
| | [ | Shift | `SLICE_START_DEC` | Decrease slice start index |
| | [ | Alt | `SLICE_RESET` | Reset slice selection |
| | ] | - | `SLICE_STOP_INC` | Increase slice stop index |
| | ] | Shift | `SLICE_STOP_DEC` | Decrease slice stop index |
| **Recording** | P | - | `RECORDING_PLAY` | Play recorded sequence |
| | P | Shift | `RECORDING_PLAY_PRIME` | Play recording in reverse |
| | P | Ctrl | `RECORDING_TOGGLE` | Start/stop recording |
| | P | Alt | `RECORDING_CLEAR` | Clear recording |
| **Debug/Config** | O | - | `TOGGLE_ANIMATION` | Toggle animation on/off |
| | O | Ctrl | `TOGGLE_DEBUG` | Toggle solver debug output |
| | O | Alt | `TOGGLE_SANITY_CHECK` | Toggle cube sanity checking |
| | I | - | `DEBUG_INFO` | Print debug information |
| **Testing** | T | - | `TEST_RUN` | Run solver tests |
| | T | Alt | `TEST_RUN_LAST` | Rerun last test |
| | T | Ctrl | `TEST_SCRAMBLE_LAST` | Rerun last scramble |
| **Application** | Q | - | `QUIT` | Quit application |
| | C | - | `RESET_CUBE` | Reset cube to solved state |
| | C | Ctrl | `RESET_CUBE_AND_VIEW` | Reset cube and view |
| | , | - | `UNDO` | Undo last move |
| | \ | - | `SWITCH_SOLVER` | Switch between solvers |
| **Full Mode** | F8 | - | `FULL_MODE_TOGGLE` | Toggle full mode (hide toolbar/status) |
| | ESC | - | `FULL_MODE_EXIT` | Exit full mode |
| **Special** | W | - | `ANNOTATE` | Toggle annotation mode |
| | A | - | `SPECIAL_ALG` | Run special algorithm test |

# Code layout

## Architecture Overview

The application is organized into distinct layers:

- **Entry Points** - `main_pyglet.py`, `main_headless.py`, `main_any_backend.py`
- **GUI Layer** - Window, Viewer, Animation Manager
- **Application Core** - App, Cube, Operator, Solver, ViewState
- **Backend Abstraction** - Renderer, EventLoop protocols with multiple implementations

![Architecture](/readme_files/architecture.png)

## Algs

All basic algs are in algs.py
Algs can be combined, inverted sliced and multiplied

   ```python
    @property


def rf(self) -> algs.Alg:
    return Algs.R + Algs.F.prime + Algs.U + Algs.R.prime + Algs.F


....

slice_alg = Algs.EE[[ltr + 1 for ltr in ltrs]]
   ```

![Algs](/readme_files/algs.png)

## Model

    In package model:
     Cube, Face, Slice, Corner, Edge, Center ...

![Model](/readme_files/cube_model.png)

## Operator

    Operator accept any algorithn and apply it on cube, if animation is enabled then play it ...
    Keep history of operation and can undo them
    Contained in Solver to animate and track solutionx

    Still have a probelm that I need to solve, animation manager <-> window/operator runtime relation are bidirectional 

![Operator-Animation](/readme_files/win-animation.png)

## Solver

nxn_edges.py
nxn_centers.py
l1_cross.py
l1_corners.py
l2.py
l3_cross.py
l3_corners.py

Solver operates on cube using Operator

![Solver](/readme_files/solver.png)

The operator is very naive, it is simply mimics the beginner solver, for example from l2.py, bring edge from top to its
location

  ```python
            if te().on_face(cube.right):
self.op.op(self._ur_alg)  # U R U' R' U' F' U F 
else:
self.op.op(self._ul_alg)

...


@property
def _ur_alg(self) -> Alg:
    return Algs.alg("L2-UR", Algs.U, Algs.R, Algs.U.prime, Algs.R.prime, Algs.U.prime, Algs.F.prime, Algs.U, Algs.F)


@property
def _ul_alg(self) -> Alg:
    return Algs.alg("L2-UL",
                    Algs.U.prime + Algs.L.prime + Algs.U + Algs.L + Algs.U + Algs.F + Algs.U.prime + Algs.F.prime)


  ```

## Viewer/GUI

The GUI layer uses a **backend abstraction** pattern to support multiple rendering backends:

| Backend | Description | Use Case |
|---------|-------------|----------|
| **Pyglet** | OpenGL-based 3D rendering | Main GUI, full features |
| **Headless** | No-op renderer | Testing, CI/CD |
| **Tkinter** | Canvas-based rendering | Alternative GUI |
| **Console** | Text-based display | Debugging |

### Backend Architecture

Each backend implements three protocols:
- **Renderer** - Shape drawing, display lists, view transformations
- **EventLoop** - Event scheduling, run loop management
- **AppWindow** - Window creation, input handling

![GUI Backends](/readme_files/gui-backends.png)

### Command System

Keyboard input flows through a **Command pattern**:

1. Backend receives native key event
2. Converts to abstract `Keys` value
3. `lookup_command()` finds matching `Command` enum
4. `command.execute(ctx)` runs the handler

![Command Flow](/readme_files/command-flow.png)

This design allows:
- Type-safe command injection for testing
- Declarative key bindings in one place
- Lazy handler creation for fast startup

    
    
      



