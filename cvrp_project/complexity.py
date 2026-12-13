"""Task 6: empirical validation of the per-iteration complexity.

Synthetic scaling instances (uniform customers, same demand rules, rounded
Euclidean distance, fixed seeds) with n = 25 ... 400. They are NOT the team
MediDrone instance; they only serve to vary n.

Measured, for every n (median of 3 instances/seeds):
  * GA  : time per child (OX + mutation + Split + replacement)
  * Split: time per call on a random giant tour (with the fleet limit K and
           without it), the average route length L and how often the
           fleet-limited DP is needed
  * TS  : time per iteration (full relocate + swap + 2-opt neighbourhood)
  * one relocate move: O(1) delta evaluation vs. full re-evaluation of the solution

Usage:  python complexity.py            (a few minutes)
Outputs: results/complexity.csv, figures/complexity_loglog.png, printed slopes.

Written for this project with AI assistance (Claude); see Appendix B of the report.
"""
import csv
import math
import random
import statistics
import time

import experiment_config as cfg
from src.clarke_wright import clarke_wright
from src.ga import genetic_algorithm
from src.generator import generate_uniform
from src.solution import total_cost
from src.split import split
from src.tabu import tabu_search

SIZES = [25, 50, 100, 200, 400]
REPS = 3
GA_CHILDREN = 300
TS_ITERS = {25: 200, 50: 100, 100: 50, 200: 20, 400: 10}
MOVES = 2000


def slope(xs, ys):
    """Least-squares slope of log(y) against log(x)."""
    lx, ly = [math.log(x) for x in xs], [math.log(y) for y in ys]
    mx, my = statistics.mean(lx), statistics.mean(ly)
    return sum((a - mx) * (b - my) for a, b in zip(lx, ly)) / sum((a - mx) ** 2 for a in lx)


def measure(n, rep):
    inst = generate_uniform(n, seed=1000 + rep)
    rng = random.Random(rep)
    out = {}

    ga = genetic_algorithm(inst, time_limit=1e9, seed=rep, max_iters=GA_CHILDREN, **cfg.GA_PARAMS)
    out["ga_child_s"] = ga["loop_time"] / ga["iterations"]

    tours = [rng.sample(range(1, n + 1), n) for _ in range(50)]
    t0 = time.perf_counter()
    splits = [split(inst, t) for t in tours]
    out["split_s"] = (time.perf_counter() - t0) / len(tours)
    out["avg_route_len_L"] = statistics.mean(n / len(s[1]) for s in splits)
    # Share of tours whose unlimited-fleet optimum uses more than K routes, so that
    # the fleet-limited DP (O(K n L), K grows with n) has to run.
    k_saved = inst.num_vehicles
    inst.num_vehicles = n                    # K = n: the limited DP is never needed
    t0 = time.perf_counter()
    unlimited = [split(inst, t) for t in tours]
    out["split_unlimited_s"] = (time.perf_counter() - t0) / len(tours)
    inst.num_vehicles = k_saved
    out["split_fallback_share"] = statistics.mean(len(u[1]) > k_saved for u in unlimited)

    ts = tabu_search(inst, time_limit=1e9, seed=rep, max_iters=TS_ITERS[n], **cfg.TS_PARAMS)
    out["ts_iter_s"] = ts["loop_time"] / ts["iterations"]

    # one relocate move: delta (4 lookups) vs. full re-evaluation of the new solution
    routes = [r for r in clarke_wright(inst) if len(r) >= 2]
    d = inst.dist
    moves = []
    for _ in range(MOVES):
        r, t = rng.sample(range(len(routes)), 2)
        i, j = rng.randrange(len(routes[r])), rng.randrange(len(routes[t]) + 1)
        moves.append((r, i, t, j))
    padded = [[0] + x + [0] for x in routes]
    t0 = time.perf_counter()
    for r, i, t, j in moves:
        pr, pt = padded[r], padded[t]
        a, u, b = pr[i], pr[i + 1], pr[i + 2]
        c, e = pt[j], pt[j + 1]
        _ = d[a][b] - d[a][u] - d[u][b] + d[c][u] + d[u][e] - d[c][e]
    out["delta_move_s"] = (time.perf_counter() - t0) / MOVES
    t0 = time.perf_counter()
    for r, i, t, j in moves:
        new = [list(x) for x in routes]
        u = new[r].pop(i)
        new[t].insert(j, u)
        _ = total_cost(inst, new)
    out["full_move_s"] = (time.perf_counter() - t0) / MOVES
    out["K"] = inst.num_vehicles
    return out


def main():
    rows = []
    for n in SIZES:
        reps = [measure(n, rep) for rep in range(REPS)]
        row = {"n": n}
        for key in reps[0]:
            row[key] = statistics.median(r[key] for r in reps)
        rows.append(row)
        print({k: (f"{v:.3g}" if isinstance(v, float) else v) for k, v in row.items()})

    with open("results/complexity.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    ns = [r["n"] for r in rows]
    print("\nEstimated log-log slopes (time ~ n^slope):")
    for key in ("ga_child_s", "split_s", "split_unlimited_s", "ts_iter_s",
                "delta_move_s", "full_move_s"):
        print(f"  {key:>14}: {slope(ns, [r[key] for r in rows]):.2f}")

    from src.plotting import plot_loglog
    plot_loglog(rows, "figures/complexity_loglog.png", slope)


if __name__ == "__main__":
    main()
