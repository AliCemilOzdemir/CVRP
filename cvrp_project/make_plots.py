"""Figures from the raw results of run_experiments.py.

Usage:  python make_plots.py [results_dir]        (default: results)
Outputs (figures/ or figures/quick/):
    convergence_<instance>.png   GA vs TS, best cost vs time, all seeds
    gap_boxplot.png              gap to BKS per benchmark and algorithm
    routes_<instance>_<alg>.png  best routes (MediDrone: with the Bosphorus line)

Written for this project with AI assistance (Claude); see Appendix B of the report.
"""
import csv
import glob
import json
import os
import sys

from src.instance import read_instance
from src.plotting import plot_convergence, plot_gap_boxplot, plot_instance

CONVERGENCE_INSTANCES = ["A-n45-k6"]        # "at least one medium instance"


def main():
    resdir = sys.argv[1] if len(sys.argv) > 1 else "results"
    figdir = "figures/quick" if resdir.rstrip("/").endswith("quick") else "figures"
    os.makedirs(figdir, exist_ok=True)
    with open(f"{resdir}/runs.csv") as fh:
        rows = list(csv.DictReader(fh))

    for name in CONVERGENCE_INSTANCES:
        curves = {}
        budgets = [float(r["budget_s"]) for r in rows if r["instance"] == name and r["budget_s"]]
        for algo in ("GA", "TS"):
            curves[algo] = []
            for f in sorted(glob.glob(f"{resdir}/convergence/{name}__{algo}__seed*.csv")):
                with open(f) as fh:
                    pts = [(float(r["time_s"]), float(r["best_cost"])) for r in csv.DictReader(fh)]
                if pts and budgets:              # draw the last value until the budget ends
                    pts.append((max(budgets), pts[-1][1]))
                curves[algo].append(pts)
        if any(curves.values()):
            bks = read_instance(f"data/{name}.vrp").bks
            plot_convergence(curves, bks, f"Convergence on {name}",
                             f"{figdir}/convergence_{name}.png")

    data = []
    for name in dict.fromkeys(r["instance"] for r in rows if r["reference_type"] == "BKS"):
        for algo in ("GA", "TS"):
            gaps = [float(r["gap_percent"]) for r in rows if r["instance"] == name
                    and r["algorithm"] == algo and r["checker_ok"] == "True"]
            if gaps:
                data.append((f"{name}\n{algo}", gaps))
    if data:
        plot_gap_boxplot(data, f"{figdir}/gap_boxplot.png")

    # best routes of every algorithm on MediDrone (and on A-n45-k6 for comparison)
    files = {"A-n45-k6": "data/A-n45-k6.vrp", "MediDrone": "data/medidrone.vrp"}
    for prefix, path in files.items():
        for algo in ("GA", "TS"):
            ok = [r for r in rows if r["instance"].startswith(prefix)
                  and r["algorithm"] == algo and r["checker_ok"] == "True"]
            if ok and os.path.exists(path):
                best = min(ok, key=lambda r: float(r["cost"]))
                inst = read_instance(path)
                plot_instance(inst, f"{figdir}/routes_{prefix}_{algo}.png",
                              routes=json.loads(best["routes"]),
                              title=f"{inst.name}: best {algo} solution, cost "
                                    f"{float(best['cost']):.2f} (seed {best['seed']})")


if __name__ == "__main__":
    main()
