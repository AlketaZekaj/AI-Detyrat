"""Torso Decompositions (ESA SpOC-3): Hill Climbing and Simulated Annealing on permutations."""
import math
import os
import random
import time
from collections import deque

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
MAX_TW = 500  # official rule: a degree above 500 anywhere scores width 501


# --- Problem model: solution = permutation of the vertices + threshold t ---
def read_graph(name):
    edges = [tuple(map(int, line.split())) for line in open(os.path.join(DATA, name + ".gr")) if line.strip()]
    n = max(max(e) for e in edges) + 1
    adj = [set() for _ in range(n)]
    for u, v in edges:
        adj[u].add(v)
        adj[v].add(u)
    return adj


def out_degrees(perm, adj):
    """Out-degree of every position after the elimination (fill edges included)."""
    pos = [0] * len(perm)
    for i, u in enumerate(perm):
        pos[u] = i
    later = [{v for v in adj[u] if pos[v] > pos[u]} for u in range(len(perm))]
    deg = []
    for u in perm:
        out = later[u]
        deg.append(len(out))
        if len(out) > 1:  # the earliest out-neighbour gets the others (same fill as a full clique)
            w = min(out, key=pos.__getitem__)
            later[w] |= out - {w}
    return deg


def widths(perm, adj):
    """widths[t] = width of the torso made of the last n - t vertices."""
    deg = out_degrees(perm, adj)
    if max(deg) > MAX_TW:
        return [MAX_TW + 1] * len(deg)
    result, best = [0] * len(deg), 0
    for t in range(len(deg) - 1, -1, -1):
        best = max(best, deg[t])
        result[t] = best
    return result


# --- Objective: official score = -hypervolume of (width, t) points, reference point (n, n) ---
def hypervolume(points, n):
    """2D hypervolume for minimising (t, width); for one permutation it is n * n - sum of widths."""
    area, last_t = 0, n
    for t, w in sorted(points, key=lambda p: (p[1], -p[0])):
        if t < last_t and w < n:
            area += (last_t - t) * (n - w)
            last_t = t
    return area


# --- Initial solutions: min-degree order and reverse BFS from a root (torso = ball around the root) ---
def min_degree_order(adj):
    g = [set(a) for a in adj]
    left, order = set(range(len(adj))), []
    while left:
        u = min(left, key=lambda v: len(g[v]))
        order.append(u)
        left.remove(u)
        for v in g[u]:
            g[v] |= g[u] - {v}
            g[v].discard(u)
    return order


def reverse_bfs(adj, root):
    seen, order, queue = {root}, [], deque([root])
    while queue:
        u = queue.popleft()
        order.append(u)
        for v in adj[u]:
            if v not in seen:
                seen.add(v)
                queue.append(v)
    return order[::-1]


# --- Local search: neighbour = move one vertex to a position at most 20 places away ---
def local_search(perm, adj, iterations, rng, archive, temperature=0.0, cooling=0.997):
    """temperature = 0 gives Hill Climbing, temperature > 0 gives Simulated Annealing."""
    perm, cur = perm[:], sum(widths(perm, adj))
    best_cost = cur
    for _ in range(iterations):
        i = rng.randrange(len(perm))
        j = min(len(perm) - 1, max(0, i + rng.randint(-20, 20)))
        new = perm[:]
        new.insert(j, new.pop(i))
        w = widths(new, adj)
        if sum(w) <= cur or (temperature > 0 and rng.random() < math.exp((cur - sum(w)) / temperature)):
            perm, cur = new, sum(w)
            update_archive(archive, perm, w)
            best_cost = min(best_cost, cur)
        temperature *= cooling
    return best_cost


# --- Pareto archive: for every width the smallest t found, with its permutation ---
def update_archive(archive, perm, w):
    for t, width in enumerate(w):
        if width not in archive or t < archive[width][0]:
            archive[width] = (t, perm[:])


def pareto_front(archive, n, limit=20):
    front, best_t = [], None
    for width in sorted(archive):
        t, perm = archive[width]
        if best_t is None or t < best_t:
            front.append((t, width, perm))
            best_t = t
    while len(front) > limit:  # drop the point whose removal loses the least hypervolume
        hv = lambda f: hypervolume([(t, w) for t, w, _ in f], n)
        front.pop(max(range(len(front)), key=lambda i: hv(front[:i] + front[i + 1:])))
    return front


def score(archive, n):
    """Leaderboard score of the 20 submitted solutions: -hypervolume (lower is better)."""
    return -hypervolume([(t, w) for t, w, _ in pareto_front(archive, n)], n)


def main():
    def read(prompt, default):
        return input(f"{prompt} [{default}]: ").strip() or default

    graph = read("Graph (easy / medium)", "easy")
    roots = int(read("Random roots for reverse BFS", 30))
    iterations = int(read("Iterations per algorithm", 1500))
    adj = read_graph(graph)
    n, rng = len(adj), random.Random(1)
    print(f"\n{graph}: {n} vertices, {sum(map(len, adj)) // 2} edges, HV reference point (width = {n}, t = {n})\n")

    start = time.time()
    archive = {}
    md = min_degree_order(adj)
    update_archive(archive, md, widths(md, adj))
    print(f"{'Min-degree order:':27} sum of widths {sum(widths(md, adj)):7},        score {score(archive, n)}")
    starts = [md] + [reverse_bfs(adj, r) for r in rng.sample(range(n), roots)]
    for p in starts[1:]:
        update_archive(archive, p, widths(p, adj))
    best = min(starts, key=lambda p: sum(widths(p, adj)))
    print(f"{f'+ {roots} reverse BFS orders:':27} sum of widths {sum(widths(best, adj)):7} (best), score {score(archive, n)}"
          f"  ({time.time() - start:.1f} s)")

    for name, temperature in (("Hill Climbing", 0.0), ("Simulated Annealing", 30.0)):
        start = time.time()
        best_cost = local_search(best, adj, iterations, random.Random(1), archive, temperature)
        print(f"{'+ ' + name + ':':27} sum of widths {best_cost:7} (best), score {score(archive, n)}"
              f"  ({time.time() - start:.1f} s)")

    front = pareto_front(archive, n)
    print(f"\nPareto front ({len(front)} solutions, leaderboard score {score(archive, n)}):")
    print("   t  size  width")
    for t, width, _ in front:
        print(f"{t:4} {n - t:5} {width:6}")
    vectors = [perm + [t] for t, _, perm in front]
    assert all(sorted(x[:-1]) == list(range(n)) and 0 <= x[-1] < n for x in vectors)
    print(f"\n{len(vectors)} decision vectors [p1..pn, t] ready for submission")


if __name__ == "__main__":
    main()
