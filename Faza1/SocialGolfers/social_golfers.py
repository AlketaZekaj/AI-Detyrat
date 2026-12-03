"""Social Golfers Problem: problem model, objective function, landscape, DFS with Backtracking."""
import random
import time
from collections import Counter
from itertools import combinations

# --- Problem model: variable = schedule[week][group], domain = p-subsets of the golfers ---


def print_schedule(schedule):
    for week, groups in enumerate(schedule, 1):
        print(f"Week {week}: " + " | ".join(",".join(map(str, sorted(grp))) for grp in groups))
    print()


def is_valid(schedule, g, p):
    """True when every week is a partition of all golfers and no pair meets twice."""
    n = g * p
    for groups in schedule:
        if len(groups) != g or sorted(x for grp in groups for x in grp) != list(range(n)):
            return False
    return objective(schedule) == 0


# --- Objective function: number of repeated meetings, 0 = valid schedule ---
def objective(schedule):
    """f(S) = Σ over pairs of max(0, meetings - 1)."""
    meets = Counter(pair for groups in schedule for grp in groups for pair in combinations(sorted(grp), 2))
    return sum(m - 1 for m in meets.values() if m > 1)



# --- Landscape: Δf for every neighbour (swap two golfers of different groups in one week) ---
def random_schedule(g, p, w, rng):
    """Each week is a random partition of the golfers into g groups of p."""
    schedule = []
    for _ in range(w):
        golfers = list(range(g * p))
        rng.shuffle(golfers)
        schedule.append([set(golfers[i:i + p]) for i in range(0, g * p, p)])
    return schedule


def landscape(schedule):
    """Returns Counter {Δf: number of neighbours}."""
    f0 = objective(schedule)
    deltas = Counter()
    for groups in schedule:
        for a, b in combinations(range(len(groups)), 2):
            for x in list(groups[a]):
                for y in list(groups[b]):
                    groups[a].remove(x); groups[b].remove(y)
                    groups[a].add(y); groups[b].add(x)
                    deltas[objective(schedule) - f0] += 1
                    groups[a].remove(y); groups[b].remove(x)
                    groups[a].add(x); groups[b].add(y)
    return deltas


def print_landscape(g, p, w, seed=0):
    schedule = random_schedule(g, p, w, random.Random(seed))
    deltas = landscape(schedule)
    print(f"Landscape around a random schedule (f = {objective(schedule)}, {sum(deltas.values())} neighbours):")
    for d in sorted(deltas):
        print(f"  Δf = {d:+d}: {deltas[d]} neighbours")
    print()


# --- Algorithm: DFS with Backtracking ---
def dfs_backtracking(g, p, w, rng=None, node_limit=None):
    """Fills the groups week by week; a group always starts with the lowest free golfer (symmetry).
    If no group fits, undo the last group and try the next one.
    Returns (schedule, stats); schedule is None if there is no solution or the node limit is reached."""
    n = g * p
    met = [[False] * n for _ in range(n)]
    schedule = [[] for _ in range(w)]
    free = [set(range(n)) for _ in range(w)]
    stats = {"nodes": 0, "backtracks": 0, "limit": False}

    def place(week, group, value):
        for x, y in combinations(group, 2):
            met[x][y] = met[y][x] = value
        if value:
            schedule[week].append(set(group))
            free[week].difference_update(group)
        else:
            schedule[week].pop()
            free[week].update(group)

    def can_finish(week):
        """Forward check: every free golfer still has p-1 free golfers it has not met."""
        return all(sum(not met[x][y] for y in free[week] if y != x) >= p - 1 for x in free[week])

    def search(week):
        stats["nodes"] += 1
        if node_limit and stats["nodes"] > node_limit:
            stats["limit"] = True
            return False
        if week == w:
            return True
        if not free[week]:
            return search(week + 1)
        first = min(free[week])
        # only golfers that first has not met yet
        options = sorted(x for x in free[week] if x != first and not met[first][x])
        if rng:
            rng.shuffle(options)
        for rest in combinations(options, p - 1):
            if any(met[x][y] for x, y in combinations(rest, 2)):
                continue
            group = (first,) + rest
            place(week, group, True)
            if can_finish(week) and search(week):
                return True
            place(week, group, False)
            if stats["limit"]:
                return False
        stats["backtracks"] += 1
        return False

    # week 1 can always be 0..p-1, p..2p-1, ... (symmetry)
    for i in range(g):
        place(0, tuple(range(i * p, (i + 1) * p)), True)
    found = search(1) if w > 0 else True
    return (schedule if found else None), stats


def solve(g, p, w, seconds=5, node_limit=20_000, seed=0):
    """DFS with restarts: if a try hits the node limit, start again with a new random value order.
    Returns (schedule, stats, status) with status "found", "no solution" or "time limit"."""
    rng, start = None, time.perf_counter()
    total = {"nodes": 0, "backtracks": 0, "restarts": 0}
    while True:
        schedule, stats = dfs_backtracking(g, p, w, rng, node_limit)
        total["nodes"] += stats["nodes"]
        total["backtracks"] += stats["backtracks"]
        if schedule:
            return schedule, total, "found"
        if not stats["limit"]:
            return None, total, "no solution"
        if time.perf_counter() - start > seconds:
            return None, total, "time limit"
        rng = rng or random.Random(seed)
        total["restarts"] += 1


def run(g, p, w):
    start = time.perf_counter()
    schedule, stats, status = solve(g, p, w)
    ms = (time.perf_counter() - start) * 1000
    print(f"DFS with Backtracking, {w} weeks: {status} ({ms:.1f} ms) | Nodes: {stats['nodes']} | "
          f"Backtracks: {stats['backtracks']} | Restarts: {stats['restarts']}")
    if schedule:
        print(f"f = {objective(schedule)}, valid = {is_valid(schedule, g, p)}")
        print_schedule(schedule)
    return schedule


def main():
    def read(prompt, default):
        text = input(f"{prompt} [{default}]: ").strip()
        return int(text) if text else default

    g = read("Number of groups g", 8)
    p = read("Group size p", 4)
    w = read("Number of weeks w (0 = find the maximum)", 5)
    print(f"\n{g * p} golfers, {g} groups of {p}\n")

    print_landscape(g, p, w or 5)  # 1 week would give a flat landscape

    if w:
        run(g, p, w)
        return
    # how many weeks: add one week until the search fails
    best, w = None, 1
    while True:
        schedule = run(g, p, w)
        if not schedule:
            break
        best, w = schedule, w + 1
    print(f"Maximum weeks found: {len(best) if best else 0} (known optimum for 8 groups of 4: 10)")


if __name__ == "__main__":
    main()
