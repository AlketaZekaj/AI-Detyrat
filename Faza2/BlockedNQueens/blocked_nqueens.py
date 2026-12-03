"""Blocked N-Queens: A* search with three heuristics and one admissible heuristic."""
import heapq
import random
import time

INF = float("inf")


# --- Problem model: state = columns of the queens in rows 0..k-1, blocked = set of (row, col) ---
def random_instance(n, blocked_count, seed=1):
    rng = random.Random(seed)
    cells = [(r, c) for r in range(n) for c in range(n)]
    return set(rng.sample(cells, blocked_count))


def safe_cells(state, row, n, blocked):
    """Columns in `row` that are not blocked and not attacked by the placed queens."""
    return [c for c in range(n)
            if (row, c) not in blocked
            and all(c != qc and abs(c - qc) != row - qr for qr, qc in enumerate(state))]


def print_board(state, n, blocked):
    for r in range(n):
        print(" ".join("Q" if r < len(state) and state[r] == c else "#" if (r, c) in blocked else "."
                       for c in range(n)))
    print()


# --- Heuristics: estimate of the queens still to place ---
def h1_remaining(state, n, blocked):
    """Queens still to place. Admissible, but the same for every state at one depth."""
    return n - len(state)


def h2_attacked(state, n, blocked):
    """Blocked or attacked cells in the remaining rows. Not admissible."""
    return sum(n - len(safe_cells(state, r, n, blocked)) for r in range(len(state), n))


def h3_most_constrained(state, n, blocked):
    """n minus the safe cells of the most constrained remaining row. Not admissible."""
    rows = range(len(state), n)
    return n - min(len(safe_cells(state, r, n, blocked)) for r in rows) if rows else 0


def h4_admissible(state, n, blocked):
    """Queens still to place, or INF when a remaining row has no safe cell (dead end)."""
    if any(not safe_cells(state, r, n, blocked) for r in range(len(state), n)):
        return INF
    return n - len(state)


HEURISTICS = [("h1 remaining queens", h1_remaining),
              ("h2 attacked cells", h2_attacked),
              ("h3 most constrained row", h3_most_constrained),
              ("h4 admissible (h1 + dead end)", h4_admissible)]


# --- A*: g = queens placed (cost 1 per queen), f = g + h, ties go to the deeper state ---
def a_star(n, blocked, h, limit=200_000):
    counter = 0
    frontier = [(h((), n, blocked), 0, counter, ())]
    expanded = 0
    while frontier and expanded < limit:
        _, neg_g, _, state = heapq.heappop(frontier)
        if len(state) == n:
            return state, expanded
        expanded += 1
        for c in safe_cells(state, len(state), n, blocked):
            child = state + (c,)
            hc = h(child, n, blocked)
            if hc < INF:
                counter += 1
                heapq.heappush(frontier, (len(child) + hc, neg_g - 1, counter, child))
    return None, expanded


def main():
    def read(prompt, default):
        text = input(f"{prompt} [{default}]: ").strip()
        return int(text) if text else default

    n = read("Board size N", 8)
    blocked = random_instance(n, read("Number of blocked cells", n), read("Random seed", 1))
    print("\nBoard (# = blocked):")
    print_board((), n, blocked)

    for name, h in HEURISTICS:
        start = time.time()
        state, expanded = a_star(n, blocked, h)
        print(f"{name}: expanded {expanded} nodes in {time.time() - start:.3f} s")
        if state:
            print_board(state, n, blocked)
        else:
            print("No solution found (or node limit reached)\n")


if __name__ == "__main__":
    main()
