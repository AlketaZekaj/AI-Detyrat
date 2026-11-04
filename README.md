# AI-Detyrat

Solutions for two search problems: **Sudoku Solver** (BFS with Backtracking) and **Latin Square** (IDDFS and Backtracking).
Both are written in Python 3 and model the problem as a Constraint Satisfaction Problem (CSP).

## How to run

Requirements: Python 3.8+. The Sudoku GUI also needs PyQt5 (`pip install PyQt5`).

```bash
# Sudoku: console (choose level and algorithm)
python3 SudokuSolver/sudoku_csp_solver.py

# Sudoku: graphical interface
python3 SudokuSolver/sudoku_csp_gui.py

# Latin Square: enter n when asked
python3 LatinSquare/latinsquare.py
```

---

## 2. Sudoku Solver

The program generates a puzzle at the chosen level (**Easy**: 36 empty cells, **Medium**: 46, **Hard**: 54).
Every generated puzzle has exactly one solution. The program prints the objective function and landscape
of the puzzle, then solves it with BFS, Backtracking, or both.

| Requirement | Solution |
|---|---|
| **Variables** | The 81 cells `board[r][c]`; `0` means empty |
| **Domain** | `{1..9}`; for an empty cell, the values not already in its row, column or 3×3 box (`candidates()`) |
| **Constraints** | 27 units (9 rows, 9 columns, 9 boxes), each with 9 different values |
| **State / goal** | A partially filled board / a full board with no conflicts |
| **Objective function** | `f(B) = Σ over the 27 units of (9 − distinct values in the unit)`. Minimise `f`; `f = 0` only for a solution. A puzzle with `k` empty cells starts at `f = 3k` |
| **Landscape** | For every neighbour (one empty cell given a value), `Δf ∈ {−3, −2, −1, 0}`. A legal move always gives `Δf = −3`, so there are no local minima, only dead ends (an empty cell with no legal value). The program prints the number of legal values per cell and the distribution of `Δf` |
| **Algorithms** | **BFS with Backtracking**: FIFO queue of boards, where boards with a dead end are dropped. **Backtracking**: recursive DFS that undoes a value when it leads to a dead end. Both choose the empty cell with the fewest legal values first (MRV) |

## 3. Latin Square

Given `n`, the program builds an `n × n` grid with the values `1..n`, each appearing exactly once in every row and column.
It solves with both algorithms and prints each solution, its objective value and the landscape.

| Requirement | Solution |
|---|---|
| **Variables** | The `n²` cells `grid[r][c]`; `0` means empty |
| **Domain** | `{1..n}`; for an empty cell, the values not already in its row or column (`candidates()`) |
| **Constraints** | No value repeats in a row or column |
| **State / goal** | A partially filled grid / a full grid with no conflicts (always at depth `n²`) |
| **Objective function** | `f(G) = Σ over rows and columns of (n − distinct values in the line)`. Empty grid: `f = 2n²`; each legal value lowers it by 2; `f = 0` only for a Latin square |
| **Landscape** | Distribution of `f` over all `(n!)^n` grids whose rows are permutations of `1..n` (computed for `n ≤ 4`). The landscape is mostly flat, with few solutions (see below) |
| **Algorithms** | **Backtracking**: fills the cells in order and goes back when a cell has no legal value. **IDDFS**: depth-limited DFS with limit `0, 1, …, n²`, expanding the most constrained cell first |

Landscape for `n = 3` (216 states):

| f | 0 | 2 | 3 | 4 | 6 |
|---|---|---|---|---|---|
| states | **12** | 108 | 36 | 54 | 6 |

For `n = 4`, 576 of 331,776 states are solutions.

**Note on IDDFS:** IDDFS searches each depth limit again from the start, so the first row and column are set
to `1..n` before the search. Every Latin square can be relabeled into this form, so no solution is lost.
IDDFS solves `n ≤ 5` instantly and `n = 6` in about 3 s; for `n > 6` it is skipped, and Backtracking (instant) is used.
