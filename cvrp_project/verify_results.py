"""Final check: re-validate EVERY stored solution in results/runs.csv.

Reads the routes saved as JSON, re-runs the independent checker and compares the
recomputed cost with the cost in the CSV. Also confirms equal budgets and the
10 seeds per (instance, algorithm).

Usage:  python verify_results.py [results_dir]

Written for this project with AI assistance (Claude); see Appendix B of the report.
"""
import csv
import json
import sys
from collections import defaultdict

from src.checker import check_solution
from src.instance import read_instance

FILES = {"tiny-n7": "data/tiny_n7.vrp", "tiny-n8": "data/tiny_n8.vrp",
         "tiny-n9": "data/tiny_n9.vrp", "MediDrone": "data/medidrone.vrp"}


def path_of(name):
    for prefix, path in FILES.items():
        if name.startswith(prefix):
            return path
    return f"data/{name}.vrp"


def main():
    resdir = sys.argv[1] if len(sys.argv) > 1 else "results"
    rows = list(csv.DictReader(open(f"{resdir}/runs.csv")))
    cache, problems = {}, []
    seeds, budgets = defaultdict(set), defaultdict(set)
    n_ok = n_infeasible_cw = 0
    for r in rows:
        name = r["instance"]
        inst = cache.setdefault(name, read_instance(path_of(name)))
        if r["algorithm"] != "CW":
            seeds[(name, r["algorithm"])].add(r["seed"])
            budgets[name].add(r["budget_s"])
        if not r["routes"]:
            problems.append(f"{name} {r['algorithm']} seed {r['seed']}: no solution stored")
            continue
        ok, cost, errors = check_solution(inst, json.loads(r["routes"]),
                                          reported_cost=float(r["cost"]))
        if ok != (r["checker_ok"] == "True"):
            problems.append(f"{name} {r['algorithm']} {r['seed']}: checker disagrees with CSV")
        if ok:
            n_ok += 1
        elif r["algorithm"] == "CW":
            n_infeasible_cw += 1          # expected, e.g. > K routes; never compared
        else:
            problems.append(f"{name} {r['algorithm']} {r['seed']}: {errors}")
    for key, s in seeds.items():
        if len(s) != 10:
            problems.append(f"{key}: {len(s)} seeds instead of 10")
    for name, b in budgets.items():
        if len(b) != 1:
            problems.append(f"{name}: GA and TS budgets differ {b}")
    print(f"{len(rows)} rows: {n_ok} feasible solutions re-validated, "
          f"{n_infeasible_cw} infeasible CW solution(s) (excluded from comparison)")
    print("equal budgets:", {k: sorted(v) for k, v in budgets.items()})
    versions = defaultdict(set)
    for r in rows:
        versions[(r["instance"], r["algorithm"])].add(r.get("code_version", "?"))
    for key, v in versions.items():
        if len(v) != 1:
            problems.append(f"{key}: mixed code versions {v}")
    print("code versions:", sorted({x for v in versions.values() for x in v}),
          "(see results/CODE_VERSIONS.md)")
    print("PROBLEMS:" if problems else "no problems found", *problems, sep="\n  ")


if __name__ == "__main__":
    main()
