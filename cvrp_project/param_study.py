"""Parameter studies (Task 7, "parameter sensitivity").

  ga     : GA tuning on A-n32-k5 (the instance the project assigns to tuning):
           population size x mutation rate x (CW-seeded or random start)
  tenure : Tabu tenure vs. gap on A-n80-k10 (incl. tenure 0 = no tabu list)

Each configuration: seeds 0..4, budget 10 s (shorter than the main experiments;
state this in the report).

Usage:  python param_study.py ga        [--quick 0.2]
        python param_study.py tenure    [--quick 0.2]
Outputs: results[/quick]/param_<study>.csv, figures[/quick]/param_<study>.png

Written for this project with AI assistance (Claude); see Appendix B of the report.
"""
import argparse
import csv
import multiprocessing as mp
import os
import statistics

import experiment_config as cfg
from src.checker import check_solution
from src.ga import genetic_algorithm
from src.instance import read_instance
from src.tabu import tabu_search

SEEDS = range(5)
BUDGET = 10.0
STUDIES = {
    # seed_with_cw: start from the CW giant tour (True) or only random tours (False).
    # Added after a diagnosis run: with the CW seed the population converged
    # prematurely around the CW solution.
    "ga": ("A-n32-k5", genetic_algorithm, "pop_size / pm / initial population",
           [{"pop_size": p, "pc": 0.9, "pm": m, "seed_with_cw": c}
            for c in (True, False) for p in (20, 50, 100) for m in (0.1, 0.3, 0.6)]),
    # A-n80-k10: on A-n45-k6 TS reached the BKS with every tenure (uninformative).
    # tenure (0, 0) = no tabu restriction at all (control).
    "tenure": ("A-n80-k10", tabu_search, "tenure range",
               [dict(cfg.TS_PARAMS, tenure=t)
                for t in ((0, 0), (1, 3), (5, 15), (15, 30), (30, 60))]),
}


def run(task):
    study, params, seed, budget = task
    name, fn, _, _ = STUDIES[study]
    inst = read_instance(f"data/{name}.vrp")
    res = fn(inst, time_limit=budget, seed=seed, **params)
    ok = res["best_routes"] is not None and \
        check_solution(inst, res["best_routes"], res["best_cost"])[0]
    gap = 100 * (res["best_cost"] - inst.bks) / inst.bks if ok else None
    return params, seed, res["best_cost"] if ok else None, gap, res["iterations"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("study", choices=STUDIES)
    ap.add_argument("--quick", type=float, default=None)
    args = ap.parse_args()
    out_res = "results/quick" if args.quick else "results"
    out_fig = "figures/quick" if args.quick else "figures"
    os.makedirs(out_res, exist_ok=True)
    os.makedirs(out_fig, exist_ok=True)

    name, _, label, configs = STUDIES[args.study]
    budget = BUDGET * (args.quick or 1)
    tasks = [(args.study, p, s, budget) for p in configs for s in SEEDS]
    with mp.Pool(cfg.JOBS) as pool:
        results = pool.map(run, tasks)

    path = f"{out_res}/param_{args.study}.csv"
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["instance", "params", "seed", "budget_s", "cost", "gap_percent", "iterations"])
        for params, seed, cost, gap, its in results:
            w.writerow([name, params, seed, budget, cost, gap, its])

    summary = []
    for p in configs:
        gaps = [g for q, _, _, g, _ in results if q == p and g is not None]
        summary.append((p, statistics.mean(gaps) if gaps else None,
                        statistics.stdev(gaps) if len(gaps) > 1 else 0.0, len(gaps)))
        print(f"{p}: mean gap = {summary[-1][1]}  (feasible {len(gaps)}/{len(SEEDS)})")

    from src.plotting import plot_param_study
    plot_param_study(summary, args.study, f"{name}, {len(SEEDS)} seeds, {budget:g} s each",
                     label, f"{out_fig}/param_{args.study}.png")


if __name__ == "__main__":
    main()
