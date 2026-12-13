"""Main experiments (Task 7): GA and TS, 10 seeds, equal time budget per instance.

Usage:
    python run_experiments.py                       # all instances that exist in data/
    python run_experiments.py --only A-n32-k5       # one instance
    python run_experiments.py --quick 0.05          # smoke test: 5% of the budgets,
                                                    # written to results/quick/
Outputs (results/ or results/quick/):
    runs.csv                 one row per run (raw results, incl. the routes as JSON)
    convergence/*.csv        best feasible cost vs. time, one file per run
    hardware.txt             machine description
The script can be interrupted and restarted: finished runs are skipped.
Every solution is validated by the independent checker (column checker_ok).

Written for this project with AI assistance (Claude); see Appendix B of the report.
"""
import argparse
import csv
import json
import multiprocessing as mp
import os
import platform

import experiment_config as cfg
from src.checker import check_solution
from src.clarke_wright import clarke_wright
from src.exact import solve_exact
from src.ga import genetic_algorithm
from src.instance import read_instance
from src.solution import total_cost
from src.tabu import tabu_search

FIELDS = ["instance", "n", "K", "algorithm", "seed", "budget_s", "cost", "reference",
          "reference_type", "gap_percent", "routes_used", "feasible", "checker_ok",
          "checker_errors", "iterations", "runtime_s", "time_to_best_s", "params", "routes", "code_version"]
ALGORITHMS = {"GA": (genetic_algorithm, cfg.GA_PARAMS), "TS": (tabu_search, cfg.TS_PARAMS)}


def reference(inst):
    """Exact optimum for tiny instances, BKS for CVRPLIB, none for MediDrone."""
    if inst.n <= 12:
        return solve_exact(inst)[0], "exact optimum"
    if inst.bks is not None:
        return inst.bks, "BKS"
    return None, ""


def make_row(inst, algo, seed, budget, cost, routes, ref, ref_type, res, params):
    if routes is None:
        ok, errors = False, ["no feasible solution found"]
    else:
        ok, _, errors = check_solution(inst, routes, reported_cost=cost)
    gap = 100 * (cost - ref[0]) / ref[0] if (ok and ref[0]) else ""
    if gap != "" and abs(gap) < 1e-9:      # floating-point noise (e.g. -1e-14) -> 0
        gap = 0.0
    conv = res.get("convergence", [])
    return {
        "instance": inst.name, "n": inst.n, "K": inst.num_vehicles, "algorithm": algo,
        "seed": seed, "budget_s": budget, "cost": cost if routes else "",
        "reference": ref[0] if ref[0] else "", "reference_type": ref_type,
        "gap_percent": gap, "routes_used": len(routes) if routes else "",
        "feasible": ok, "checker_ok": ok, "checker_errors": "; ".join(errors),
        "iterations": res.get("iterations", ""), "runtime_s": res.get("time", ""),
        "time_to_best_s": conv[-1][0] if conv else "",
        "params": json.dumps(params), "routes": json.dumps(routes) if routes else "",
        "code_version": code_version(),
    }


def one_run(task):
    path, algo, seed, budget, outdir = task
    inst = read_instance(path)
    fn, params = ALGORITHMS[algo]
    res = fn(inst, time_limit=budget, seed=seed, **params)
    ref = reference(inst)
    row = make_row(inst, algo, seed, budget, res["best_cost"], res["best_routes"],
                   ref, ref[1], res, params)
    conv_path = os.path.join(outdir, "convergence", f"{inst.name}__{algo}__seed{seed}.csv")
    with open(conv_path, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["time_s", "best_cost"])
        w.writerows(res["convergence"])
    return row


def code_version():
    """SHA-256 of all algorithm source files + experiment settings: shows which
    code produced the results (if the team replaces a module, rerun!)."""
    import glob
    import hashlib
    h = hashlib.sha256()
    for f in sorted(glob.glob("src/*.py")) + ["experiment_config.py"]:
        with open(f, "rb") as fh:
            h.update(fh.read())
    return h.hexdigest()[:16]


def write_hardware(outdir):
    cpu = platform.processor()
    try:
        with open("/proc/cpuinfo") as fh:
            cpu = next(l.split(":", 1)[1].strip() for l in fh if l.startswith("model name"))
    except (OSError, StopIteration):
        pass
    with open(os.path.join(outdir, "hardware.txt"), "w") as fh:
        fh.write(f"CPU: {cpu}\nlogical cores: {os.cpu_count()}\n"
                 f"OS: {platform.platform()}\nPython: {platform.python_version()}\n"
                 f"parallel worker processes: {cfg.JOBS} (each run single-threaded)\n"
                 f"code version (sha256 of src/*.py + experiment_config.py): {code_version()}\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", help="instance names to run")
    ap.add_argument("--quick", type=float, default=None,
                    help="scale all budgets by this factor (smoke test)")
    args = ap.parse_args()

    outdir = "results/quick" if args.quick else "results"
    os.makedirs(os.path.join(outdir, "convergence"), exist_ok=True)
    write_hardware(outdir)
    runs_path = os.path.join(outdir, "runs.csv")

    done = set()
    if os.path.exists(runs_path):
        with open(runs_path) as fh:
            done = {(r["instance"], r["algorithm"], r["seed"]) for r in csv.DictReader(fh)}
    new_file = not os.path.exists(runs_path)
    fh = open(runs_path, "a", newline="")
    writer = csv.DictWriter(fh, fieldnames=FIELDS)
    if new_file:
        writer.writeheader()

    tasks = []
    for path in cfg.instance_files():
        if not os.path.exists(path):
            print("skip (missing):", path)
            continue
        inst = read_instance(path)
        if args.only and inst.name not in args.only:
            continue
        budget = cfg.budget_seconds(inst.n) * (args.quick or 1)
        # Clarke-Wright: deterministic, one run. An infeasible result (> K routes)
        # is recorded with feasible=False and NO gap, so it is never compared
        # with feasible solutions.
        if (inst.name, "CW", "-") not in done:
            routes = clarke_wright(inst)
            ref = reference(inst)
            writer.writerow(make_row(inst, "CW", "-", "", total_cost(inst, routes), routes,
                                     ref, ref[1], {}, {}))
            fh.flush()
        for algo in ALGORITHMS:
            for seed in cfg.SEEDS:
                if (inst.name, algo, str(seed)) not in done:
                    tasks.append((path, algo, seed, budget, outdir))

    print(f"{len(tasks)} runs to do with {cfg.JOBS} parallel workers")
    with mp.Pool(cfg.JOBS) as pool:
        for row in pool.imap_unordered(one_run, tasks):
            writer.writerow(row)
            fh.flush()
            print(f"  {row['instance']:>22} {row['algorithm']} seed={row['seed']}: "
                  f"cost={row['cost']} gap={row['gap_percent']} checker={row['checker_ok']}")
    fh.close()


if __name__ == "__main__":
    main()
