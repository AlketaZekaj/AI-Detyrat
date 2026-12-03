# Faza 2: Informed Search, CSP and SAT Problems

## How to run

Requirements: Python 3.8+.

```bash
# Blocked N-Queens: enter N, the number of blocked cells and a random seed (Enter keeps the default)
python3 Faza2/BlockedNQueens/blocked_nqueens.py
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
