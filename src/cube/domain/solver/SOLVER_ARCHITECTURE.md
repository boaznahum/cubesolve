# Solver Architecture

This document describes the class hierarchy for the solver module, including solvers, reducers, and their supporting components.

## Overview

The solver architecture consists of two parallel hierarchies that share common infrastructure:
1. **Solvers** - Solve 3x3 cubes (BeginnerSolver3x3, CFOP3x3, Kociemba3x3)
2. **Reducers** - Reduce NxN cubes to virtual 3x3 state (BeginnerReducer)

Both hierarchies share solver components (SolverHelper subclasses) through the `SolverElementsProvider` protocol.

## Class Hierarchy Diagram

```
+-----------------------------------------------------------------------------+
|                           PROTOCOLS                                          |
+-----------------------------------------------------------------------------+
|                                                                              |
|  +-----------------------------+     +----------------------------------+    |
|  | <<protocol>>                |     | <<protocol>>                     |    |
|  | SolverElementsProvider      |     | ReducerProtocol                  |    |
|  +-----------------------------+     +----------------------------------+    |
|  | + op: OperatorProtocol      |     | + op: OperatorProtocol           |    |
|  | + cube: Cube                |     | + is_reduced(): bool             |    |
|  | + cmn: CommonOp             |     | + reduce(): ReductionResults     |    |
|  | + debug(*args): None        |     | + fix_edge_parity(): None        |    |
|  +-----------------------------+     | + fix_corner_parity(): None      |    |
|               ^                      +----------------------------------+    |
|               | implements                           ^                       |
|    +----------+-----------+                          | implements            |
|    |                      |                          |                       |
+----+----------------------+--+-----------------------+-----------------------+
     |                      |  |                       |
+----+----------------------+--+-----------------------+-----------------------+
|    |     SOLVERS          |  |                       |      REDUCERS         |
+----+----------------------+--+-----------------------+-----------------------+
|    |                      |  |                       |                       |
|    v                      |  |                       v                       |
| BaseSolver ---------------+  |          AbstractReducer                      |
|    |                         |               |                               |
|    +-- BeginnerSolver3x3     |               +-- BeginnerReducer             |
|    +-- CFOP3x3               |                   (passes SELF to elements)   |
|    +-- Kociemba3x3           |                                               |
|                              |                                               |
+------------------------------+-----------------------------------------------+
                               |
                               | uses
                               v
+-----------------------------------------------------------------------------+
|                           SOLVER ELEMENTS                                    |
+-----------------------------------------------------------------------------+
|                                                                              |
|  SolverHelper(provider: SolverElementsProvider)                             |
|       |                                                                      |
|       +-- NxNCenters         (center reduction for NxN cubes)                |
|       +-- NxNEdges           (edge reduction for NxN cubes)                  |
|       +-- L3Cross            (last layer cross)                              |
|       +-- L3Corners          (last layer corners)                            |
|       +-- OLL                (orientation of last layer)                     |
|       +-- PLL                (permutation of last layer)                     |
|       +-- ...                                                                |
|                                                                              |
|  CommonOp(provider: SolverElementsProvider)                                  |
|       - Shared operations for cube manipulation                              |
|                                                                              |
+-----------------------------------------------------------------------------+
```

## Key Design Decisions

### 1. SolverElementsProvider Protocol

The `SolverElementsProvider` protocol defines the minimal interface that `SolverHelper` and `CommonOp` need from a solver or reducer:

```python
class SolverElementsProvider(Protocol, metaclass=ABCMeta):
    @property
    def op(self) -> OperatorProtocol: ...

    @property
    def cube(self) -> Cube: ...

    @property
    def cmn(self) -> CommonOp: ...

    def debug(self, *args: LazyArg) -> None: ...
```

This protocol allows:
- **Solvers** (`BaseSolver` subclasses) to use solver elements
- **Reducers** (`AbstractReducer` subclasses) to use the same solver elements
- **No facade classes needed** - reducers can pass `self` directly to solver elements

### 2. AbstractReducer Base Class

`AbstractReducer` provides a common implementation of `SolverElementsProvider` for all reducers:

```python
class AbstractReducer(ReducerProtocol, SolverElementsProvider, ABC):
    def __init__(self, op: OperatorProtocol) -> None:
        self._op = op
        self._cube = op.cube
        self._cmn = CommonOp(self)  # Pass self - we implement the protocol!
```

Before this refactoring, `BeginnerReducer` used a `_ReducerSolverFacade` hack to satisfy the `BaseSolver` type requirement of solver elements. Now it simply extends `AbstractReducer` and passes `self`.

### 3. Dependency Flow

```
Orchestrator
    |
    +-- Reducer (AbstractReducer)
    |       |
    |       +-- NxNCenters(self)  -- self implements SolverElementsProvider
    |       +-- NxNEdges(self)
    |       +-- L3Corners(self)
    |
    +-- Solver (BaseSolver)
            |
            +-- L3Cross(self)
            +-- L3Corners(self)
            +-- OLL(self)
            +-- PLL(self)
```

## File Structure

```
solver/
    protocols/
        __init__.py
        OperatorProtocol.py
        AnnotationProtocol.py
        ReducerProtocol.py
        Solver3x3Protocol.py
        SolverElementsProvider.py    <-- NEW: Minimal interface for components

    common/
        BaseSolver.py                <-- Implements SolverElementsProvider
        CommonOp.py                  <-- Uses SolverElementsProvider
        SolverHelper.py             <-- Uses SolverElementsProvider
        ...

    reducers/
        AbstractReducer.py           <-- NEW: Base class implementing SolverElementsProvider
        BeginnerReducer.py           <-- Extends AbstractReducer

    beginner/
        NxNCenters.py                <-- SolverHelper subclass
        NxNEdges.py                  <-- SolverHelper subclass
        L3Cross.py                   <-- SolverHelper subclass
        L3Corners.py                 <-- SolverHelper subclass
        ...

    cfop/
        ...
```

## Related Documentation

- `arch.md` - Main architecture document
- `readme_files/solver.puml` - PlantUML class diagrams
- `PARITY_HANDLING_ORCHESTRATOR.md` - Parity detection and fixing flow

## Void Cube (3x3 without centers)

`Cube.void_mode` turns a 3x3 into a Void Cube (`Cube.is_void` is True only on a 3x3).
The centers still exist in the model but are hidden: viewers draw them as holes
(`Cube.is_void_center()`), and `Cube.solved` ignores them
(`Face.solved_ignoring_center`).

`AbstractSolver.solve()` handles it for every solver, before `_solve_impl()`:

1. If the Void Cube is already solved, nothing is played.
2. `VoidCubeAligner.solve()` (in `common/`) never reads the hidden centers, as a
   person holding a real Void Cube cannot. It picks the frame from the corners: of
   the 24 orientations of the color scheme, the one with the most corners in place
   (ties broken by colors only). It **writes** that frame onto the hidden centers,
   discarding whatever they held, so the regular solvers (which find faces by their
   center color) work relative to the corners.
3. It solves like a person, who only finds the parity at the end:
   - the first two layers (`SolveStep.L2`, else `F2L`, else the beginner solver's L2);
   - if corner and edge permutation parity differ in the corners' frame, the last
     layer is solved "as far as it goes": the moves are worked out on the cube with
     UFR/UBR swapped back (`swap_ufr_ubr`, what a T-perm does to the corners), then
     played on the real cube, which ends with exactly those two corners swapped;
   - one `E` (middle horizontal layer, turned like D) under the heading
     "Void Cube parity: two corners are swapped", with the last layer on top, so the
     U and D layers do not move; reported as `ParityType.VoidCenter`;
   - the regular solver re-solves the middle layer and finishes.
4. Solvers called from inside this flow (sub-solvers of an orchestrator, the
   beginner helper) see `VoidCubeAligner.is_solving()` and just solve. Steps that end
   before the last layer (`L1x`, `L1`, `L2`, `F2L`) only write the frame and solve.

`tests/solvers/test_void_cube.py::test_void_solver_does_not_read_hidden_centers`
solves the same scramble with different garbage in the hidden centers and checks
the moves are identical.

Leaving Void mode (`VoidModeToggleCommand`) calls
`VoidCubeAligner.make_centers_consistent()`: the centers get the corners' frame
(one E quarter turn away if the cube has parity), so the visible cube is a
reachable 3x3 that the regular solvers can solve.
