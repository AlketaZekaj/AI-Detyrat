"""Sudoku Solver: problem model, objective function, landscape, BFS and Backtracking."""
import random
import time
from collections import deque
from dataclasses import dataclass

# --- Problem model (CSP): variables = 81 cells, domain = {1..9},
# constraints = no repeat in a row, column or 3x3 box (the UNITS) ---
N = 9
LEVELS = {"Easy": 36, "Medium": 46, "Hard": 54}

UNITS = (
    [[(r, c) for c in range(N)] for r in range(N)]
    + [[(r, c) for r in range(N)] for c in range(N)]
    + [[(r + br, c + bc) for r in range(3) for c in range(3)] for br in (0, 3, 6) for bc in (0, 3, 6)]
)


def copy_board(board):
    return [row[:] for row in board]


def print_board(board):
    for r, row in enumerate(board):
        if r and r % 3 == 0:
            print("------+-------+------")
        cells = [str(v) if v else "." for v in row]
        print(" | ".join(" ".join(cells[i:i + 3]) for i in range(0, N, 3)))
    print()


def candidates(board, row, col):
    """Domain of a cell: the values that do not appear in its row, column or 3x3 box."""
    used = set(board[row]) | {board[r][col] for r in range(N)}
    br, bc = 3 * (row // 3), 3 * (col // 3)
    used |= {board[r][c] for r in range(br, br + 3) for c in range(bc, bc + 3)}
    return [v for v in range(1, N + 1) if v not in used]


def conflicting_cells(board):
    """Cells that share their value with another cell of the same row, column or box."""
    bad = set()
    for unit in UNITS:
        values = [board[r][c] for r, c in unit]
        bad |= {(r, c) for (r, c) in unit if board[r][c] and values.count(board[r][c]) > 1}
    return bad


# --- Objective function: missing values per unit, 0 = solved ---
def objective(board):
    """Objective function f(B): number of values missing from the rows, columns and boxes. f = 0 only for a solution."""
    return sum(N - len({board[r][c] for r, c in unit} - {0}) for unit in UNITS)


def is_solved(board):
    """True when the board is full and f = 0 (every row, column and box holds all 9 values)."""
    return objective(board) == 0 and all(v for row in board for v in row)


# --- Landscape: Δf for every one-move neighbour ---
def landscape(board):
    """Δf = f(B') - f(B) for every neighbour B' (one empty cell set to a value v). Returns {(r, c): {v: Δf}}."""
    f0 = objective(board)
    deltas = {}
    for r in range(N):
        for c in range(N):
            if board[r][c] == 0:
                deltas[(r, c)] = {}
                for v in range(1, N + 1):
                    board[r][c] = v
                    deltas[(r, c)][v] = objective(board) - f0
                board[r][c] = 0
    return deltas


def print_landscape(board):
    deltas = landscape(board)
    # a move is legal exactly when Δf = -3, so this counts the legal values of each empty cell
    valid = {cell: sum(1 for d in moves.values() if d == -3) for cell, moves in deltas.items()}
    print("Landscape: legal moves (Δf = -3) for each empty cell (. = given)")
    for r in range(N):
        print("  " + " ".join(str(valid[(r, c)]) if (r, c) in valid else "." for c in range(N)))
    all_deltas = [d for moves in deltas.values() for d in moves.values()]
    print("Δf over all neighbours:", ", ".join(f"Δf={d}: {all_deltas.count(d)}" for d in (-3, -2, -1, 0)))
    print(f"Cells with only 1 legal value: {list(valid.values()).count(1)}")
    print(f"Cells with no legal value    : {list(valid.values()).count(0)}\n")


# --- Search algorithms (MRV heuristic, Backtracking, BFS) ---
@dataclass
class Result:
    algorithm: str
    status: str  
    solution: list = None
    nodes: int = 0  
    dead_ends: int = 0  
    peak: int = 0  
    seconds: float = 0.0


def most_constrained_cell(board):
    """Empty cell with the smallest domain (MRV) as (row, col, values); None if the board is full.

    The values list is empty when some cell has no legal value (a dead end).
    """
    best = None
    for r in range(N):
        for c in range(N):
            if board[r][c] == 0:
                options = candidates(board, r, c)
                if best is None or len(options) < len(best[2]):
                    best = (r, c, options)
                    if len(options) <= 1:  
                        return best
    return best


# --- Algorithm 1: Backtracking ---
def solve_backtracking(puzzle, rng=None):
    """Recursive depth-first search: place a value and go deeper; if stuck, undo it and try the next one.

    `rng` is only used to try the values in random order (to generate random full boards).
    """
    start = time.perf_counter()
    board = copy_board(puzzle)
    stats = {"nodes": 0, "dead_ends": 0, "depth": 0}

    def search(depth):
        stats["nodes"] += 1
        stats["depth"] = max(stats["depth"], depth)
        cell = most_constrained_cell(board)
        if cell is None: 
            return True
        row, col, options = cell
        if not options: 
            stats["dead_ends"] += 1
        if rng is not None:
            rng.shuffle(options)
        for v in options:
            board[row][col] = v
            if search(depth + 1):
                return True
        board[row][col] = 0  
        return False

    found = search(0)
    return Result("Backtracking", "solved" if found else "no solution", board if found else None,
                  stats["nodes"], stats["dead_ends"], stats["depth"], time.perf_counter() - start)


# --- Algorithm 2: BFS with Backtracking (dead-end boards are dropped) ---
def solve_bfs(puzzle, max_states=500_000):
    """Breadth-first search with a FIFO queue of partial boards.

    A state is expanded into one child per value in the domain of its most constrained cell, so the
    boards with k placements are always processed before the boards with k + 1 placements. A state
    with a cell that has no legal value is dropped (the backtracking part). `max_states` stops the
    search if the queue grows too large (for example on an almost empty board).
    """
    start = time.perf_counter()
    queue = deque([copy_board(puzzle)])
    nodes = dead_ends = peak = 0

    def result(status, solution=None):
        return Result("BFS", status, solution, nodes, dead_ends, peak, time.perf_counter() - start)

    while queue:
        board = queue.popleft()
        nodes += 1
        cell = most_constrained_cell(board)
        if cell is None: 
            return result("solved", board)
        row, col, options = cell
        if not options:  
            dead_ends += 1
            continue
        for v in options:
            child = copy_board(board)
            child[row][col] = v
            queue.append(child)
        peak = max(peak, len(queue))
        if len(queue) > max_states:
            return result("limit reached")
    return result("no solution")


ALGORITHMS = {"BFS": solve_bfs, "Backtracking": solve_backtracking}


# --- Levels (Easy / Medium / Hard): puzzle generation ---
def count_solutions(board, limit=2):
    """Number of solutions, counting stops at `limit`. Used to make sure a puzzle has exactly one solution."""
    cell = most_constrained_cell(board)
    if cell is None:
        return 1
    row, col, options = cell
    total = 0
    for v in options:
        board[row][col] = v
        total += count_solutions(board, limit - total)
        if total >= limit:
            break
    board[row][col] = 0  # restore the board
    return total


def generate_sudoku(level, seed=None):
    """Build a random full board, then empty cells one by one, keeping a removal only if the puzzle
    still has a single solution, until the level's number of empty cells is reached."""
    rng = random.Random(seed)
    target = LEVELS[level]
    while True:
        puzzle = solve_backtracking([[0] * N for _ in range(N)], rng).solution
        cells = [(r, c) for r in range(N) for c in range(N)]
        rng.shuffle(cells)
        removed = 0
        for r, c in cells:
            kept, puzzle[r][c] = puzzle[r][c], 0  
            if count_solutions(puzzle) == 1:
                removed += 1
                if removed == target:
                    return puzzle
            else:
                puzzle[r][c] = kept  


def ask(question, options):
    """Show the numbered options and return the one the user picks."""
    print(question)
    for i, option in enumerate(options, 1):
        print(f"{i}. {option}")
    while True:
        choice = input(f"Enter a number (1-{len(options)}): ").strip()
        if choice.isdigit() and 1 <= int(choice) <= len(options):
            print()
            return options[int(choice) - 1]
        print("Invalid choice.")


def print_result(result):
    print(f"{result.algorithm}: {result.status}")
    if result.solution:
        print_board(result.solution)
        print(f"f(solution) = {objective(result.solution)}")
    print(f"States expanded: {result.nodes} | Dead ends: {result.dead_ends} | "
          f"Peak (frontier / depth): {result.peak} | Time: {result.seconds * 1000:.1f} ms\n")


def main():
    level = ask("Choose the difficulty level:", list(LEVELS))
    puzzle = generate_sudoku(level)
    print(f"Starting board ({level}, {LEVELS[level]} empty cells):")
    print_board(puzzle)
    print(f"Objective function: f(B) = {objective(puzzle)}  (3 * {LEVELS[level]} empty cells)\n")
    print_landscape(puzzle)

    choice = ask("Choose the algorithm:", ["BFS", "Backtracking", "Both (comparison)"])
    chosen = ALGORITHMS if choice.startswith("Both") else {choice: ALGORITHMS[choice]}
    for solve in chosen.values():
        print_result(solve(puzzle))


if __name__ == "__main__":
    main()
