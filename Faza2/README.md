# Faza 2: Informed Search, CSP and SAT Problems

## How to run

Requirements: Python 3.8+. The seating problem also needs PySAT (`pip install python-sat`).

```bash
# Blocked N-Queens: enter N, the number of blocked cells and a random seed (Enter keeps the default)
python3 Faza2/BlockedNQueens/blocked_nqueens.py

# Party seating (SAT): enter the number of "apart" and "together" pairs and a random seed
python3 Faza2/PartySeating/seating_sat.py

# Killer Sudoku (CSP): enter a random seed and the maximum cage size
python3 Faza2/KillerSudoku/killer_sudoku.py

# Torso Decompositions (local search): choose the graph, number of roots and iterations
python3 Faza2/TorsoDecompositions/torso.py
```

---

## 1. Blocked N-Queens Problem

Problem description: [ASP Competition: Blocked N-Queens](https://dtai.cs.kuleuven.be/events/ASP-competition/Benchmarks/BlockedQueens.shtml).
Place `N` queens on an `N × N` board so that no queen stands on a blocked square and no two queens share a row,
column or diagonal. Blocked squares only forbid placing a queen there; they do not stop attacks.

| Requirement | Solution |
|---|---|
| **State** | Tuple of columns of the queens in rows `0..k−1` (one queen per row) |
| **Actions** | Put a queen in row `k` on a safe cell (not blocked, not attacked) |
| **Goal** | `k = N` |
| **Cost** | `g = k`, each queen costs 1, so every solution costs `N` |
| **Algorithm** | **A\***: priority queue ordered by `f = g + h`; on equal `f` the deeper state goes first. States with `h = ∞` are dropped |

### Heuristics

| Heuristic | Definition | Admissible? |
|---|---|---|
| **h1** remaining queens | `N − k` | Yes: each remaining queen costs exactly 1 |
| **h2** attacked cells | Σ over the remaining rows of the blocked or attacked cells in that row | No: it can be much larger than `N − k` |
| **h3** most constrained row | `N −` the safe cells of the remaining row with the fewest safe cells | No: it can be larger than `N − k` |
| **h4** admissible (proposed) | `∞` if some remaining row has no safe cell, otherwise `N − k` | Yes (see below) |

### Results

Random boards with `N` blocked cells (seed 1), node limit 50,000. Nodes expanded / time:

| N | h1 | h2 | h3 | h4 |
|---|---|---|---|---|
| 8 | 90 / 0.00 s | 32 / 0.00 s | 649 / 0.02 s | 40 / 0.00 s |
| 10 | 289 / 0.00 s | 270 / 0.02 s | 13,592 / 0.25 s | **125** / 0.00 s |
| 12 | 421 / 0.00 s | 440 / 0.11 s | limit / 4.47 s | **170** / 0.01 s |
| 16 | 19,441 / 0.18 s | 10,701 / 6.55 s | limit / 28.71 s | **7,780** / 0.61 s |

- **h1** is admissible but gives every state at the same depth the same `f = N`, so it does not guide the search.
- **h2** expands fewer nodes than h1 because it notices rows that are running out of safe cells, but it overestimates
  and is slow to compute.
- **h3** looks only at one row and often prefers shallow states, so it is the worst.

### Proposed admissible heuristic (h4)

The results show that what helps is spotting rows with no safe cell left (from h2 and h3), while the value itself
must not exceed `N − k` (from h1). h4 combines the two:

```
h4(s) = ∞        if some remaining row has no safe cell
        N − k    otherwise
```

h4 is admissible: from a state where a remaining row has no safe cell no solution can be reached, so the true cost
is `∞`; from any other state the true cost is at least `N − k`, because each remaining queen costs 1.
It expands the fewest nodes at every N in the table.

## 2. SAT Problem: Party Seating

100 guests must sit at 10 tables with 10 chairs each. Given a list of pairs who cannot sit at the same table and a
list of pairs who must sit at the same table, seat everyone so that at every table the difference between men and
women is at most 3. The problem is encoded in CNF and solved with a SAT solver (Glucose, from PySAT).

### SAT formula

**Notation:** `G = {1..100}` guests, `T = {1..10}` tables, `M` = men, `W` = women, `A` = pairs that cannot sit
together, `B` = pairs that must sit together.

**Variables:** `x(g,t)` is true when guest `g` sits at table `t` (100 × 10 = 1000 Boolean variables).

The formula is the conjunction `F = F1 ∧ F2 ∧ F3 ∧ F4 ∧ F5 ∧ F6`, where every part is a set of clauses (CNF):

```
F1  each guest sits at some table:      ⋀_{g∈G}  ( x(g,1) ∨ x(g,2) ∨ … ∨ x(g,10) )

F2  each guest sits at one table only:  ⋀_{g∈G} ⋀_{t<t'}  ( ¬x(g,t) ∨ ¬x(g,t') )

F3  at most 10 guests per table:        ⋀_{t∈T} ⋀_{S⊆G, |S|=11}  ( ⋁_{g∈S} ¬x(g,t) )

F4  gender, at most 6 men and           ⋀_{t∈T} ⋀_{S⊆M, |S|=7}  ( ⋁_{g∈S} ¬x(g,t) )
    at most 6 women per table:        ∧ ⋀_{t∈T} ⋀_{S⊆W, |S|=7}  ( ⋁_{g∈S} ¬x(g,t) )

F5  (a,b) cannot sit together:          ⋀_{(a,b)∈A} ⋀_{t∈T}  ( ¬x(a,t) ∨ ¬x(b,t) )

F6  (a,b) must sit together:            ⋀_{(a,b)∈B} ⋀_{t∈T}  ( ¬x(a,t) ∨ x(b,t) ) ∧ ( x(a,t) ∨ ¬x(b,t) )
```

**Why these clauses express the conditions:**

- **F3** says "at most 10": in every group of 11 guests, at least one is not at table `t`. F1 and F2 seat every guest
  at exactly one table, and 100 guests fit in 10 tables of at most 10 only if every table has **exactly 10**.
- **F4**: a table has 10 guests, so at most 6 men and at most 6 women means 4, 5 or 6 men. The difference between
  men and women is then 0 or 2, so it is never more than 3.
- **F5** forbids `a` and `b` at the same table; **F6** says `a` is at table `t` exactly when `b` is.

A seating that meets all conditions exists exactly when `F` is satisfiable, and a satisfying assignment gives the
seating: guest `g` sits at the table `t` with `x(g,t) = true`.

**In the program:** F1, F2, F5 and F6 are added clause by clause. F3 and F4 written with subsets would need
`C(100,11)` clauses, so the program writes the same "at most k" rules with a sequential counter encoding (PySAT
`CardEnc`), which adds helper variables but has the same solutions on `x`. The clause `x(1,1)` (guest M1 at
table 1) is added because the tables are interchangeable. The full CNF has about 23,000 variables and
52,000 clauses.

**Input.** The program builds a random instance (genders 50/50, the given number of "apart" and "together" pairs).
The lists are drawn from a hidden valid seating, so the instance is always satisfiable. If the solver answers
UNSAT, the program prints that no seating meets the conditions.

**Output.** The guests at each table with the number of men and women, followed by a check of every condition
on the solution.

Results (default instance: 200 "apart" pairs, 30 "together" pairs): solved in 0.07 s; every table has 4 to 6 men
and all conditions hold. With 400 "apart" and 60 "together" pairs it is also solved in under a second.

## 3. Constraint Programming: Killer Sudoku

[Killer Sudoku](https://sudoku.com/killer) is a 9×9 Sudoku with no given digits. Instead, the grid is divided into
cages (groups of neighbouring cells), and each cage shows the sum of its digits. The problem is solved as a CSP.

| Requirement | Solution |
|---|---|
| **Variables** | The 81 cells `(r, c)` |
| **Domain** | `{1..9}` |
| **Constraints** | All-different in the 9 rows, 9 columns and 9 boxes; in every cage the digits are all different and add up to the cage sum |
| **Algorithm** | **Backtracking** with: **MRV** (the cell with the fewest values left goes first), **forward checking** (a value is removed from the row, column, box and cage of the cell), **cage-sum propagation** (see below) |

**Cage-sum propagation.** For a cage with remaining sum `R` and `k` empty cells, the `k` smallest unused digits
must add up to at most `R` and the `k` largest to at least `R`. A value `v` stays in an empty cell only if the
other `k − 1` empty cells can still make `R − v`. Example: a cage of 2 cells with sum 3 can only hold 1 and 2.
This runs once at the start and after every assignment.

**Input.** The program builds a puzzle: a random solved grid is divided into random cages of up to 4 cells, and
each cage sum is computed. While the puzzle has a second solution, a cell where the two solutions differ is split
off into its own cage. The result has exactly one solution, like the puzzles on sudoku.com.

**Output.** The cage map with the sums, the solution, a check of every constraint and whether the solution is unique.

Results (maximum cage size 4):

| Seed | Cages | Nodes | Time |
|---|---|---|---|
| 1 | 33 | 233 | 0.01 s |
| 2 | 34 | 329 | 0.01 s |
| 3 | 31 | 651 | 0.02 s |
| 4 | 32 | 8,499 | 0.22 s |
| 5 | 32 | 735 | 0.02 s |

Building the puzzle (with the uniqueness check) takes a few seconds; solving it takes well under a second.

## 4. Metaheuristics: Local Search, Torso Decompositions

Problem: [ESA SpOC-3: Torso Decompositions](https://optimise.esa.int/challenge/spoc-3-torso-decompositions/About)
(definition and graphs from the [esa/SpOC3](https://github.com/esa/SpOC3) repository, GPL-3.0; `easy.gr` and
`medium.gr` are copied into `TorsoDecompositions/data/`). The scoring follows the official evaluation code of the
challenge (`graph_torso_udp` and `combine_scores`, downloadable from the Optimise platform).

Given a connected graph with `n` vertices, a solution is a vector `x = [p1, …, pn, t]`: a permutation of the
vertices and a threshold `t`. The permutation orients every edge from the earlier to the later vertex. Going from
left to right, the later neighbours of every vertex are joined into a clique (fill edges). The **torso** is the last
`n − t` vertices; its **width** is the largest out-degree of a torso vertex (fill edges included).

| Requirement | Solution |
|---|---|
| **Objectives** | Maximise the torso size `n − t` (minimise `t`) and minimise the width: a bi-objective problem |
| **Fitness** | Official: `fitness(x) = [width, t]`, both minimised. If any vertex has more than 500 neighbours when it is eliminated (also before the torso), the width is 501 |
| **Score** | Up to 20 decision vectors. Leaderboard score = **−hypervolume** of their `[width, t]` points with reference point `(n, n)`; lower (more negative) is better |
| **Evaluation** | One pass over the permutation gives the out-degree of every vertex; the width for threshold `t` is the largest out-degree from position `t` to the end. So one permutation gives a point `(t, width(t))` for every `t` |
| **Cost for the local search** | `Σ_t width(t)`. For one permutation the hypervolume is `n² − Σ_t width(t)`, so minimising the sum maximises the hypervolume |
| **Initial solutions** | Min-degree elimination order, and **reverse BFS** from random roots (the farthest vertices first, the root last), so every torso is a ball around the root |
| **Neighbour** | Move one vertex to a position at most 20 places away |
| **Algorithms** | **Hill Climbing** (accepts a neighbour if the cost does not get worse) and **Simulated Annealing** (also accepts a worse neighbour with probability `e^(−Δ/T)`, `T0 = 30`, `T ← 0.997 · T`), both from the best initial solution |
| **Pareto archive** | For every width the smallest `t` found, with its permutation, from every accepted solution. At the end the non-dominated points are kept; while there are more than 20, the point whose removal loses the least hypervolume is dropped |

**Why reverse BFS.** The min-degree order leaves a dense part at the end of the permutation, so a torso of
`k + 1` vertices already has width `k`. With reverse BFS the torso is a region around the root, and the dense part
is eliminated before it. On `easy` this gives a torso of 266 vertices with width 1, where min-degree gives 2.

### Results

Default settings (30 roots, 1500 iterations per algorithm). Leaderboard score (−HV) of the submitted solutions:

| Step | easy (n = 1357) | medium (n = 1399) |
|---|---|---|
| Min-degree order | −1,814,518 | −1,597,238 |
| + 30 reverse BFS orders | −1,828,920 | −1,660,378 |
| + Hill Climbing | −1,828,936 | −1,660,384 |
| + Simulated Annealing | −1,828,936 | −1,660,661 |

**Check against the official code.** Every submitted vector was evaluated with a port of the official fitness
function and the score with `pygmo.hypervolume`, exactly as in `combine_scores`. The widths and the scores are
identical to the ones printed by the program.

Pareto front for `easy` (1357 vertices):

| width | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| torso size | 1 | 266 | 282 | 306 | 338 | 374 | 420 | 475 | 540 | 609 | 712 | 821 | 885 | 948 | 1008 | 1214 | 1357 |

The initial solutions give the largest gain; Hill Climbing and Simulated Annealing improve the sum of widths a
little (on `medium` from 326,917 to 325,769) and with it the hypervolume. A run takes about 6 s on `easy` and about
1 minute on `medium`. The `hard` graph (253,894 edges) is too large for this pure Python evaluation.
