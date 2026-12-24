# Faza 3 — MiniMax and Alpha-Beta pruning in chess

At depth 4, White wins the queen with **1. Qxd5**. With Black to move in
the same position, the search prefers **1...Qxd4**, winning a pawn.
Both algorithms return the same score and principal variation at each depth.

## Run the comparison

From the repository root, use Python 3.9+ in a virtual environment.

```bash
python -m pip install -r faza3/requirements.txt
python faza3/endgame.py
```

The default run prints the tables below with new timings. For a shorter run
or to verify the full comparison, use the following commands.

```bash
python faza3/endgame.py --side black --max-depth 2
python -m unittest discover -s faza3 -v
```

## Position and search

```text
8/5pk1/6p1/3q4/3P4/5Q2/5PK1/8 w - - 0 1

8  . . . . . . . .
7  . . . . . p k .
6  . . . . . . p .
5  . . . q . . . .
4  . . . P . . . .
3  . . . . . Q . .
2  . . . . . P K .
1  . . . . . . . .
   a b c d e f g h
```

Only the side to move changes for the second experiment. The `chess` library
handles legal moves, game outcomes and notation. [endgame.py](endgame.py)
implements the evaluation, both search modes and the comparison.

- **MiniMax** explores all legal moves until the game ends or the depth limit
  is reached. One ply is one move by one player. White maximizes the score
  and Black minimizes it. Each node keeps its best move and the best reply
  sequence found below it, forming the principal variation (PV).
- **Alpha-Beta** tracks the lower bound White can guarantee (α) and the upper
  bound Black can guarantee (β). When α ≥ β, the remaining moves in that
  branch cannot improve the choice for an ancestor, so the search skips them.
- Both modes try captures first, starting with the most valuable target.
  For equal targets or non-captures, they try moves closer to the center
  first. If scores tie, they keep the first move. The program checks that
  scores and full PVs agree.

## Evaluation

Positive scores favor White. The search subtracts Black's points from White's
in centipawns (100 cp = one pawn). These weights are heuristic choices.

| Feature | Points |
|---|---|
| Material | Pawn 100, knight 320, bishop 330, rook 500, queen 900 |
| Pawn advancement | +10 per rank beyond the starting rank |
| Piece placement | +12 on d4, e4, d5 or e5, decreasing by 4 per king step away from the nearest of these squares. Applies to non-pawns, including kings once both queens are gone |
| King safety | +12 per adjacent friendly pawn while a queen remains, −25 if in check |
| Center control | +5 for each of the four central squares attacked by the side |

The program computes the placement bonus once for each of the 64 squares
and reuses it for evaluation and move ordering. Neither search caches positions.

Terminal outcomes take priority over the heuristic. A draw scores zero.
Checkmate scores ±(100,000 − plies from the root), favoring faster wins.

## Measurement

The following tables record one run with Python 3.13.5 and `chess` 1.11.2.
Nodes include the root, internal nodes and leaves. The timer uses
`perf_counter()` around the search, excluding output and move formatting.
Nodes saved = 100 × (1 − Alpha-Beta nodes / MiniMax nodes).
Speedup = MiniMax time / Alpha-Beta time. Timings vary between runs.

## White to move

| Depth | Algorithm | Nodes | Time (ms) | Best move | Score (cp) | Principal variation |
|---:|---|---:|---:|---|---:|---|
| 1 | MiniMax | 9 | 0.532 | Qxd5 | +925 | 1. Qxd5 |
| 1 | Alpha-Beta | 9 | 0.384 | Qxd5 | +925 | 1. Qxd5 |
| 2 | MiniMax | 214 | 7.921 | Qxd5 | +910 | 1. Qxd5 f6 |
| 2 | Alpha-Beta | 25 | 1.151 | Qxd5 | +910 | 1. Qxd5 f6 |
| 3 | MiniMax | 4,547 | 164.240 | Qxd5 | +927 | 1. Qxd5 f6 2. Qd7+ |
| 3 | Alpha-Beta | 112 | 4.555 | Qxd5 | +927 | 1. Qxd5 f6 2. Qd7+ |
| 4 | MiniMax | 109,986 | 3608.977 | Qxd5 | +917 | 1. Qxd5 f5 2. Qe5+ Kf7 |
| 4 | Alpha-Beta | 313 | 13.036 | Qxd5 | +917 | 1. Qxd5 f5 2. Qe5+ Kf7 |

| Depth | Nodes saved | Speedup |
|---:|---:|---:|
| 1 | 0.00% | 1.39× |
| 2 | 88.32% | 6.88× |
| 3 | 97.54% | 36.05× |
| 4 | 99.72% | 276.84× |

## Black to move

| Depth | Algorithm | Nodes | Time (ms) | Best move | Score (cp) | Principal variation |
|---:|---|---:|---:|---|---:|---|
| 1 | MiniMax | 29 | 1.113 | Qxf3+ | -940 | 1...Qxf3+ |
| 1 | Alpha-Beta | 29 | 1.096 | Qxf3+ | -940 | 1...Qxf3+ |
| 2 | MiniMax | 508 | 18.560 | Qxd4 | -3 | 1...Qxd4 2. Qxf7+ |
| 2 | Alpha-Beta | 85 | 3.717 | Qxd4 | -3 | 1...Qxd4 2. Qxf7+ |
| 3 | MiniMax | 12,720 | 462.011 | Qxd4 | -225 | 1...Qxd4 2. Kh3 Qxf2 |
| 3 | Alpha-Beta | 668 | 26.036 | Qxd4 | -225 | 1...Qxd4 2. Kh3 Qxf2 |
| 4 | MiniMax | 289,748 | 10646.418 | Qxd4 | -114 | 1...Qxd4 2. Kh1 Qh4+ 3. Kg2 |
| 4 | Alpha-Beta | 2,067 | 93.489 | Qxd4 | -114 | 1...Qxd4 2. Kh1 Qh4+ 3. Kg2 |

| Depth | Nodes saved | Speedup |
|---:|---:|---:|
| 1 | 0.00% | 1.02× |
| 2 | 83.27% | 4.99× |
| 3 | 94.75% | 17.74× |
| 4 | 99.29% | 113.88× |

## What changes with depth?

White's queen on f3 is pinned to the king on g2, but it can capture the
attacking queen on d5. Black cannot recapture. This move stays best at
all four depths.

Black's depth-1 choice, `Qxf3+`, looks like a queen gain until White replies
`Kxf3`. From depth 2 onward, Black prefers `Qxd4`, keeping both queens on
the board and taking a pawn. These choices reflect the evaluation and
search horizon. They do not establish a forced win.

At depth 1 both algorithms visit every legal move, so the small timing
differences are measurement noise. From depth 3 to 4, MiniMax visits about
24 times as many nodes for White and 23 times as many for Black. At depth 4,
Alpha-Beta skips **99.72%** of nodes for White and **99.29%** for Black.
For White, the search time drops from 3.61 s to 13 ms. For Black, it drops
from 10.65 s to 93 ms. Trying high-value captures early helps Alpha-Beta
set useful bounds in this position. Savings depend on the position and
the order of moves.
