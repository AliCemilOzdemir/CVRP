"""Which experiments are affected by the Tabu Search fix (code ac2f5cfb -> 34804228)?

The fix (results/archive/tabu_fix_ac2f5cfb_to_34804228.diff) only changes what
happens when the incrementally tracked cost cur_dist suggests a new best: the
cost is now recomputed exactly before it is recorded.

Argument: on CVRPLIB instances every distance is a Python int (EUC_2D rounded), so
every delta and cur_dist are exact integers: cur_dist == total_cost(routes)
always, the recomputation changes nothing, and the search trajectory (moves, RNG
calls, recorded improvements) is identical. Only float-distance instances
(tiny, MediDrone) can be affected. GA and CW do not use this code at all.

This script checks the argument empirically: old and new TS are run with the same
seed and the same fixed number of iterations (independent of wall-clock time), and
their convergence sequences (cost values) and best routes are compared.

Usage:  python check_tabu_fix_scope.py
Output: results/archive/tabu_fix_scope_check.csv

Written for this project with AI assistance (Claude); see AI_USAGE_AND_SECTION7.md.
"""
import csv
import importlib.util
import sys

import experiment_config as cfg
from src.instance import read_instance
from src.tabu import tabu_search as ts_new

spec = importlib.util.spec_from_file_location(
    "src.tabu_old", "results/archive/code_ac2f5cfbd192c9f7/tabu.py",
    submodule_search_locations=None)
old_module = importlib.util.module_from_spec(spec)
old_module.__package__ = "src"
sys.modules["src.tabu_old"] = old_module
spec.loader.exec_module(old_module)
ts_old = old_module.tabu_search

CASES = [("A-n32-k5", 20000), ("A-n45-k6", 10000), ("A-n60-k9", 6000), ("A-n80-k10", 4000),
         ("tiny_n9", 200000)]
SEEDS = [0, 1]


def main():
    rows = []
    for name, iters in CASES:
        inst = read_instance(f"data/{name}.vrp")
        ints = all(isinstance(x, int) for r in inst.dist for x in r)
        for seed in SEEDS:
            a = ts_old(inst, time_limit=1e9, seed=seed, max_iters=iters, **cfg.TS_PARAMS)
            b = ts_new(inst, time_limit=1e9, seed=seed, max_iters=iters, **cfg.TS_PARAMS)
            same_curve = [c for _, c in a["convergence"]] == [c for _, c in b["convergence"]]
            same = same_curve and a["best_routes"] == b["best_routes"]
            rows.append([name, ints, seed, iters, len(a["convergence"]), len(b["convergence"]),
                         a["best_cost"], b["best_cost"], same])
            print(f"{name:>10} integer distances={ints} seed={seed} iters={iters}: "
                  f"improvements old/new = {len(a['convergence'])}/{len(b['convergence'])}, "
                  f"best old/new = {a['best_cost']}/{b['best_cost']}, identical={same}")
    with open("results/archive/tabu_fix_scope_check.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["instance", "integer_distances", "seed", "iterations",
                    "improvements_old", "improvements_new", "best_old", "best_new",
                    "identical_trajectory"])
        w.writerows(rows)


if __name__ == "__main__":
    main()
