"""Latin Square: problem model, objective function, landscape, IDDFS and Backtracking."""
import time
from collections import Counter
from itertools import permutations, product

# --- Problem model ---
# Model: the variables are the n*n cells grid[r][c] (0 = empty), the domain of each cell is {1..n},
# and the constraint is that no value repeats in a row or a column.


def print_grid(grid):
    for row in grid:
        print(" ".join(str(v) for v in row))
    print()


def candidates(grid, row, col):
    """Domain of a cell: the values that do not appear in its row or column."""
    n = len(grid)
    used = set(grid[row]) | {grid[r][col] for r in range(n)}
    return [v for v in range(1, n + 1) if v not in used]


# --- Objective function: missing values per row/column, 0 = solved ---
def objective(grid):
    """Objective function f: values missing from all rows and columns. Empty grid: 2n^2, Latin square: 0."""
    n = len(grid)
    lines = grid + [list(col) for col in zip(*grid)]
    return sum(n - len(set(line) - {0}) for line in lines)


# --- Landscape: how many states have each value of f ---
def landscape(n):
    """f for every state where each row is a permutation of 1..n ((n!)^n states). Returns {f: count}."""
    rows = list(permutations(range(1, n + 1)))
    return Counter(objective([list(r) for r in grid]) for grid in product(rows, repeat=n))


def print_landscape(n):
    if n > 4:
        print("Landscape is only computed for n <= 4 (there are (n!)^n states).")
        return
    counts = landscape(n)
    print(f"Landscape ({sum(counts.values())} states, every row a permutation of 1..{n}):")
    for f in sorted(counts):
        print(f"  f = {f}: {counts[f]} states" + ("  <- solutions" if f == 0 else ""))


# --- Algorithm 1: Backtracking ---
def backtracking(grid, index=0):
    """Fill the cells in order; if no value fits a cell, undo it and go back to the previous cell."""
    n = len(grid)
    if index == n * n:
        return True
    row, col = divmod(index, n)
    for v in candidates(grid, row, col):
        grid[row][col] = v
        if backtracking(grid, index + 1):
            return True
    grid[row][col] = 0
    return False


# --- Algorithm 2: IDDFS (depth-limited DFS with growing limit) ---
def most_constrained_cell(grid):
    """Empty cell with the fewest legal values as (row, col, values); None if the grid is full."""
    n = len(grid)
    best = None
    for r in range(n):
        for c in range(n):
            if grid[r][c] == 0:
                options = candidates(grid, r, c)
                if best is None or len(options) < len(best[2]):
                    best = (r, c, options)
                    if len(options) <= 1:
                        return best
    return best


def depth_limited(grid, limit):
    """DFS that places at most `limit` more values, always in the empty cell with the fewest options."""
    cell = most_constrained_cell(grid)
    if cell is None:
        return True
    if limit == 0:
        return False
    row, col, options = cell
    for v in options:
        grid[row][col] = v
        if depth_limited(grid, limit - 1):
            return True
    grid[row][col] = 0
    return False


def iddfs(grid):
    """Run depth_limited with limit 0, 1, 2, ... n*n until one of them finds a Latin square.

    IDDFS searches every limit again from the start, so the first row and column are fixed to 1..n
    first. Any Latin square can be renamed into this form, so no solution is lost and the search is much smaller.
    """
    n = len(grid)
    for i in range(n):
        grid[0][i] = grid[i][0] = i + 1
    for limit in range(n * n + 1):
        if depth_limited(grid, limit):
            return True
    return False


def main():
    n = int(input("Enter n: "))
    print(f"Objective function: f(empty grid) = {objective([[0] * n for _ in range(n)])}  (2 * n^2)\n")

    for name, solve in (("Backtracking", backtracking), ("IDDFS", iddfs)):
        if name == "IDDFS" and n > 6:
            print("IDDFS: skipped for n > 6 (it searches every depth limit again and takes too long)\n")
            continue
        grid = [[0] * n for _ in range(n)]
        start = time.perf_counter()
        found = solve(grid)
        ms = (time.perf_counter() - start) * 1000
        if found:
            print(f"{name}: Latin square found ({ms:.1f} ms), f(solution) = {objective(grid)}")
            print_grid(grid)
        else:
            print(f"{name}: no solution\n")

    print_landscape(n)


if __name__ == "__main__":
    main()
