"""Phase 2 validation (not the final experiments of Phase 3).

* Tiny instances: Clarke-Wright once, GA and TS 10 times (seeds 0..9, 2 s each),
  both with and without the Clarke-Wright start (CW alone is often optimal here),
  compared with the exact optimum (src/exact.py).
* Larger instances that exist in data/: Clarke-Wright + one short GA/TS smoke run.
Every solution is validated by the independent checker.

Usage:  python validate_phase2.py                (everything)
        python validate_phase2.py --benchmarks   (CVRPLIB instances only)
Output: results/phase2_validation.csv or results/phase2_benchmark_check.csv

Written for this project with AI assistance (Claude); see AI_USAGE_AND_SECTION7.md.
"""
import csv
import os
import sys

import team_config
from src.checker import check_solution
from src.clarke_wright import clarke_wright
from src.exact import solve_exact
from src.ga import genetic_algorithm
from src.instance import read_instance
from src.solution import total_cost
from src.tabu import tabu_search

TINY_TIME, SMOKE_TIME, SEEDS = 2.0, 5.0, range(10)


def checked(inst, routes, cost):
    ok, recomputed, errors = check_solution(inst, routes, reported_cost=cost)
    if not ok:
        print("   CHECKER ERRORS:", errors)
    return ok


def main():
    rows = []
    files = [f"data/tiny_n{n}.vrp" for n, _ in team_config.TINY_INSTANCES]
    files += ["data/medidrone.vrp"] + [f"data/{b}.vrp" for b in team_config.BENCHMARKS]
    if "--benchmarks" in sys.argv:          # only the CVRPLIB instances (about 40 s)
        files = [f"data/{b}.vrp" for b in team_config.BENCHMARKS]
        out = "results/phase2_benchmark_check.csv"
    else:
        out = "results/phase2_validation.csv"
    for path in files:
        if not os.path.exists(path):
            print("skip (missing):", path)
            continue
        inst = read_instance(path)
        # exact optimum recomputed here (full precision) for tiny instances
        opt = solve_exact(inst)[0] if inst.n <= 12 else None
        ref = opt if opt is not None else inst.bks
        print(f"\n{inst}  reference={ref}")

        cw = clarke_wright(inst)
        cw_cost = total_cost(inst, cw)
        ok = checked(inst, cw, cw_cost)
        print(f"  CW : cost={cw_cost:.2f}, routes={len(cw)} (K={inst.num_vehicles}), "
              f"checker={'OK' if ok else 'FAIL (see above)'}")
        rows.append([inst.name, "CW", "-", cw_cost, len(cw), inst.num_vehicles, ok, ref, 0])

        tiny = opt is not None
        trivial = [[c] for c in range(1, inst.n + 1)]       # one route per customer
        variants = [("GA", genetic_algorithm, {}), ("TS", tabu_search, {})]
        if tiny:   # CW alone is often optimal on tiny instances, so also start without it
            variants += [("GA-noCW", genetic_algorithm, {"seed_with_cw": False}),
                         ("TS-noCW", tabu_search, {"init_routes": trivial})]
        for name, algo, extra in variants:
            hits = 0
            for seed in (SEEDS if tiny else [0]):
                res = algo(inst, time_limit=TINY_TIME if tiny else SMOKE_TIME, seed=seed, **extra)
                cost, routes = res["best_cost"], res["best_routes"]
                ok = routes is not None and checked(inst, routes, cost)
                hit = tiny and ok and abs(cost - opt) < 1e-6
                hits += hit
                rows.append([inst.name, name, seed, cost, len(routes) if routes else "",
                             inst.num_vehicles, ok, ref, res["iterations"]])
                if not tiny:
                    print(f"  {name} (smoke, {SMOKE_TIME:.0f}s): cost={cost:.2f}, "
                          f"routes={len(routes)}, iterations={res['iterations']}, checker={ok}")
            if tiny:
                print(f"  {name}: reached the optimum in {hits}/10 runs")

    with open(out, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["instance", "algorithm", "seed", "cost", "routes", "K",
                    "checker_ok", "reference", "iterations"])
        w.writerows(rows)


if __name__ == "__main__":
    main()
