"""Killer Sudoku as a CSP: backtracking with MRV, forward checking and cage-sum propagation."""
import random
import time

CELLS = [(r, c) for r in range(9) for c in range(9)]
DIGITS = set(range(1, 10))


# --- Instance: random solved grid split into random cages, cage sum = sum of its digits ---
def random_solution(rng):
    grid = {}

    def fill(i):
        if i == 81:
            return True
        r, c = CELLS[i]
        values = list(DIGITS - {grid[p] for p in PEERS[(r, c)] if p in grid})
        rng.shuffle(values)
        for v in values:
            grid[(r, c)] = v
            if fill(i + 1):
                return True
        grid.pop((r, c), None)
        return False

    fill(0)
    return grid


def random_cages(solution, rng, max_size=4):
    free, cages = set(CELLS), []
    while free:
        cell = min(free)
        cage = [cell]
        free.remove(cell)
        size = rng.randint(1, max_size) if rng.random() < 0.1 else rng.randint(2, max_size)
        while len(cage) < size:
            options = [(r + dr, c + dc) for r, c in cage for dr, dc in ((0, 1), (1, 0), (0, -1), (-1, 0))
                       if (r + dr, c + dc) in free and solution[(r + dr, c + dc)] not in {solution[p] for p in cage}]
            if not options:
                break
            nxt = rng.choice(options)
            cage.append(nxt)
            free.remove(nxt)
        cages.append((sum(solution[p] for p in cage), cage))
    return cages


# --- CSP model: variables = 81 cells, domain = 1..9, constraints = all-different units + cage sums ---
def unit_peers():
    peers = {}
    for r, c in CELLS:
        box = {(br, bc) for br in range(r // 3 * 3, r // 3 * 3 + 3) for bc in range(c // 3 * 3, c // 3 * 3 + 3)}
        peers[(r, c)] = ({(r, x) for x in range(9)} | {(x, c) for x in range(9)} | box) - {(r, c)}
    return peers


PEERS = unit_peers()


def cage_ok(cage_sum, cage, domains, grid):
    """Prunes cage cells whose values cannot reach the remaining sum; False if the cage is impossible."""
    used = [grid[p] for p in cage if p in grid]
    open_cells = [p for p in cage if p not in grid]
    rest = cage_sum - sum(used)
    free = sorted(DIGITS - set(used))
    k = len(open_cells)
    if k == 0:
        return rest == 0
    if not sum(free[:k]) <= rest <= sum(free[-k:]):
        return False
    for p in open_cells:
        for v in list(domains[p]):
            rem = [x for x in free if x != v]
            if not (sum(rem[:k - 1]) <= rest - v <= sum(rem[len(rem) - (k - 1):]) if k > 1 else v == rest):
                domains[p].discard(v)
        if not domains[p]:
            return False
    return True


def solve(cages, count_limit=1):
    """Returns (solutions found up to count_limit, nodes)."""
    cage_of = {p: (s, cage) for s, cage in cages for p in cage}
    cage_peers = {p: set(cage_of[p][1]) - {p} for p in CELLS}
    domains = {p: set(DIGITS) for p in CELLS}
    for s, cage in cages:
        cage_ok(s, cage, domains, {})
    solutions, nodes = [], 0

    def search(domains, grid):
        nonlocal nodes
        if len(grid) == 81:
            solutions.append(dict(grid))
            return len(solutions) >= count_limit
        cell = min((p for p in CELLS if p not in grid), key=lambda p: len(domains[p]))  # MRV
        for v in sorted(domains[cell]):
            nodes += 1
            new = {p: set(d) for p, d in domains.items()}
            new[cell] = {v}
            grid[cell] = v
            ok = True
            for p in PEERS[cell] | cage_peers[cell]:  # forward checking
                if p not in grid:
                    new[p].discard(v)
                    if not new[p]:
                        ok = False
                        break
            if ok:
                ok = cage_ok(*cage_of[cell], new, grid)
            if ok and search(new, grid):
                return True
            del grid[cell]
        return False

    search(domains, {})
    return solutions, nodes


def make_unique(cages, solution):
    """While a second solution exists, splits a cell where they differ out of its cage."""
    while True:
        found, _ = solve(cages, count_limit=2)
        if len(found) < 2:
            return cages
        other = found[0] if found[0] != solution else found[1]
        cell = next(p for p in CELLS if other[p] != solution[p])
        i = next(i for i, (_, cage) in enumerate(cages) if cell in cage)
        rest = set(cages.pop(i)[1]) - {cell}
        cages.append((solution[cell], [cell]))
        while rest:  # the rest of the cage, split into connected parts
            part, todo = [], [rest.pop()]
            while todo:
                r, c = todo.pop()
                part.append((r, c))
                for q in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                    if q in rest:
                        rest.remove(q)
                        todo.append(q)
            cages.append((sum(solution[q] for q in part), part))


# --- Check and output ---
def check(grid, cages):
    units_ok = all(grid[p] != grid[q] for p in CELLS for q in PEERS[p])
    cages_ok = all(sum(grid[p] for p in cage) == s and len({grid[p] for p in cage}) == len(cage) for s, cage in cages)
    return units_ok and cages_ok


def print_cages(cages):
    label = {p: i for i, (_, cage) in enumerate(cages) for p in cage}
    print("Cages (cell = cage number):")
    for r in range(9):
        print(" ".join(f"{label[(r, c)]:2}" for c in range(9)))
    print("Sums:", ", ".join(f"{i}={s}" for i, (s, _) in enumerate(cages)), "\n")


def print_grid(grid):
    for r in range(9):
        if r % 3 == 0 and r:
            print("------+-------+------")
        print(" | ".join(" ".join(str(grid[(r, c)]) for c in range(b, b + 3)) for b in (0, 3, 6)))
    print()


def main():
    def read(prompt, default):
        text = input(f"{prompt} [{default}]: ").strip()
        return int(text) if text else default

    rng = random.Random(read("Random seed", 1))
    solution = random_solution(rng)
    cages = make_unique(random_cages(solution, rng, read("Maximum cage size", 4)), solution)
    cages.sort(key=lambda cage: min(cage[1]))
    print_cages(cages)

    start = time.time()
    solutions, nodes = solve(cages)
    print(f"CSP solved in {time.time() - start:.2f} s, {nodes} nodes")
    if not solutions:
        print("No solution")
        return
    print_grid(solutions[0])
    print("All constraints satisfied:", check(solutions[0], cages))

    found, _ = solve(cages, count_limit=2)
    print("Unique solution:", "yes" if len(found) == 1 else "no")


if __name__ == "__main__":
    main()
