"""Party seating as SAT: 100 guests, 10 tables of 10, CNF encoding solved with PySAT."""
import random
import time

from pysat.card import CardEnc, EncType
from pysat.formula import CNF, IDPool
from pysat.solvers import Glucose3

GUESTS, TABLES, SEATS, MAX_DIFF = 100, 10, 10, 3


# --- Instance: genders, pairs that must be apart, pairs that must sit together ---
def random_instance(apart_count, together_count, seed=1):
    """Builds the lists from a hidden valid seating, so the instance is always satisfiable."""
    rng = random.Random(seed)
    men = set(rng.sample(range(GUESTS), GUESTS // 2))
    guests_men, guests_women = sorted(men), sorted(set(range(GUESTS)) - men)
    rng.shuffle(guests_men); rng.shuffle(guests_women)
    hidden = [guests_men[t * 5:(t + 1) * 5] + guests_women[t * 5:(t + 1) * 5] for t in range(TABLES)]
    table_of = {g: t for t, table in enumerate(hidden) for g in table}

    apart, together = set(), set()
    while len(apart) < apart_count:
        a, b = sorted(rng.sample(range(GUESTS), 2))
        if table_of[a] != table_of[b]:
            apart.add((a, b))
    while len(together) < together_count:
        a, b = sorted(rng.sample(hidden[rng.randrange(TABLES)], 2))
        together.add((a, b))
    return men, sorted(apart), sorted(together)


# --- CNF encoding: x(g, t) = guest g sits at table t ---
def encode(men, apart, together):
    pool = IDPool()
    x = lambda g, t: pool.id((g, t))
    cnf = CNF()

    for g in range(GUESTS):  # each guest at exactly one table
        cnf.extend(CardEnc.equals([x(g, t) for t in range(TABLES)], 1, vpool=pool, encoding=EncType.pairwise))
    for t in range(TABLES):  # each table has exactly 10 guests
        cnf.extend(CardEnc.equals([x(g, t) for g in range(GUESTS)], SEATS, vpool=pool, encoding=EncType.seqcounter))
    low, high = (SEATS - MAX_DIFF + 1) // 2, (SEATS + MAX_DIFF) // 2  # |men - women| <= 3  ->  4..6 men
    for t in range(TABLES):
        lits = [x(g, t) for g in men]
        cnf.extend(CardEnc.atleast(lits, low, vpool=pool, encoding=EncType.seqcounter))
        cnf.extend(CardEnc.atmost(lits, high, vpool=pool, encoding=EncType.seqcounter))
    for a, b in apart:  # not at the same table
        for t in range(TABLES):
            cnf.append([-x(a, t), -x(b, t)])
    for a, b in together:  # at the same table
        for t in range(TABLES):
            cnf.append([-x(a, t), x(b, t)])
            cnf.append([-x(b, t), x(a, t)])
    cnf.append([x(0, 0)])  # symmetry: guest M1 at table 1
    return cnf, x


def solve(men, apart, together):
    cnf, x = encode(men, apart, together)
    with Glucose3(bootstrap_with=cnf.clauses) as solver:
        if not solver.solve():
            return None, cnf
        model = set(l for l in solver.get_model() if l > 0)
    return [[g for g in range(GUESTS) if x(g, t) in model] for t in range(TABLES)], cnf


# --- Check of the solution against every condition ---
def check(tables, men, apart, together):
    table_of = {g: t for t, table in enumerate(tables) for g in table}
    return (len(table_of) == GUESTS
            and all(len(table) == SEATS for table in tables)
            and all(abs(2 * sum(g in men for g in table) - SEATS) <= MAX_DIFF for table in tables)
            and all(table_of[a] != table_of[b] for a, b in apart)
            and all(table_of[a] == table_of[b] for a, b in together))


def main():
    def read(prompt, default):
        text = input(f"{prompt} [{default}]: ").strip()
        return int(text) if text else default

    men, apart, together = random_instance(read("Pairs that must sit apart", 200),
                                           read("Pairs that must sit together", 30),
                                           read("Random seed", 1))
    name = lambda g: f"M{g + 1}{'(m)' if g in men else '(f)'}"
    print("\nApart:", ", ".join(f"({name(a)}, {name(b)})" for a, b in apart[:10]), "...")
    print("Together:", ", ".join(f"({name(a)}, {name(b)})" for a, b in together[:10]), "...")

    start = time.time()
    tables, cnf = solve(men, apart, together)
    print(f"\nCNF: {cnf.nv} variables, {len(cnf.clauses)} clauses, solved in {time.time() - start:.2f} s")
    if tables is None:
        print("UNSATISFIABLE: no seating meets all the conditions")
        return
    for t, table in enumerate(tables, 1):
        m = sum(g in men for g in table)
        print(f"Table {t:2}: {m} men, {SEATS - m} women | " + " ".join(name(g) for g in table))
    print("\nAll conditions satisfied:", check(tables, men, apart, together))


if __name__ == "__main__":
    main()
