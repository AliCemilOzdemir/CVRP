"""Turn results/runs.csv into the report tables.

Usage:  python summarize.py [results_dir]          (default: results)
Outputs: <dir>/summary.csv and <dir>/summary.md

Rules:
  * Statistics (best / mean / std / gap) use ONLY runs that passed the checker.
  * An infeasible Clarke-Wright solution (more than K routes) is shown as
    "infeasible" without a gap; it is never compared with feasible results.
  * Tiny instances: number of runs (out of 10) that reached the exact optimum.
  * MediDrone: number of routes that cross the Bosphorus (best solution).

Written for this project with AI assistance (Claude); see Appendix B of the report.
"""
import csv
import json
import statistics
import sys
from collections import defaultdict

from src.instance import side

OPT_TOL = 1e-6


def crossing_info(inst_path, routes):
    """(routes with at least one Bosphorus crossing, total crossing arcs,
    routes that serve both sides)."""
    from src.instance import read_instance
    inst = read_instance(inst_path)
    n_routes, n_arcs, n_mixed = 0, 0, 0
    for r in routes:
        n_mixed += len({side(inst.coords[c][0]) for c in r}) == 2
        path = [0] + r + [0]
        arcs = sum(side(inst.coords[a][0]) != side(inst.coords[b][0])
                   for a, b in zip(path, path[1:]))
        n_routes += arcs > 0
        n_arcs += arcs
    return n_routes, n_arcs, n_mixed


def fmt(x, nd=2):
    return "" if x == "" or x is None else f"{x:.{nd}f}"


def main():
    outdir = sys.argv[1] if len(sys.argv) > 1 else "results"
    with open(f"{outdir}/runs.csv") as fh:
        rows = list(csv.DictReader(fh))

    groups = defaultdict(list)
    for r in rows:
        groups[(r["instance"], r["algorithm"])].append(r)
    instances = list(dict.fromkeys(r["instance"] for r in rows))

    table = []
    for name in instances:
        for algo in ("CW", "GA", "TS"):
            runs = groups.get((name, algo), [])
            if not runs:
                continue
            ok = [r for r in runs if r["checker_ok"] == "True"]
            costs = [float(r["cost"]) for r in ok]
            gaps = [float(r["gap_percent"]) for r in ok if r["gap_percent"] != ""]
            ref = runs[0]["reference"]
            row = {
                "instance": name, "algorithm": algo, "runs": len(runs),
                "feasible_runs": len(ok),
                "best": min(costs) if costs else "",
                "mean": statistics.mean(costs) if costs else "",
                "std": statistics.stdev(costs) if len(costs) > 1 else "",
                "best_gap": min(gaps) if gaps else "",
                "mean_gap": statistics.mean(gaps) if gaps else "",
                "mean_runtime_s": statistics.mean(float(r["runtime_s"]) for r in runs)
                if algo != "CW" else "",
                "mean_time_to_best_s": statistics.mean(float(r["time_to_best_s"]) for r in ok
                                                       if r["time_to_best_s"] != "")
                if algo != "CW" and ok else "",
                "optimum_hits": "", "note": "",
            }
            if algo == "CW" and not ok:
                row["note"] = (f"infeasible: {runs[0]['routes_used']} routes > K={runs[0]['K']}"
                               f" (cost {float(runs[0]['cost']):.2f}, not compared)")
            if runs[0]["reference_type"] == "exact optimum":
                hits = sum(abs(c - float(ref)) < OPT_TOL for c in costs)
                row["optimum_hits"] = f"{hits}/{len(runs)}"
            if name.startswith("MediDrone") and costs:
                best_run = min(ok, key=lambda r: float(r["cost"]))
                cr, ca, cm = crossing_info("data/medidrone.vrp", json.loads(best_run["routes"]))
                row["note"] = (f"best solution: {cr} routes cross the Bosphorus ({ca} crossing "
                               f"arcs; {cm} of them serve both sides); lower bound: "
                               f"ceil(European demand / Q) crossing routes")
            table.append(row)

    fields = list(table[0].keys())
    with open(f"{outdir}/summary.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(table)

    with open(f"{outdir}/summary.md", "w") as fh:
        fh.write("| Instance | Alg. | feasible | best | mean | std | best gap % | mean gap % "
                 "| mean time-to-best s | optimum hits | note |\n")
        fh.write("|---|---|---|---|---|---|---|---|---|---|---|\n")
        for r in table:
            fh.write(f"| {r['instance']} | {r['algorithm']} | {r['feasible_runs']}/{r['runs']} "
                     f"| {fmt(r['best'])} | {fmt(r['mean'])} | {fmt(r['std'])} "
                     f"| {fmt(r['best_gap'])} | {fmt(r['mean_gap'])} "
                     f"| {fmt(r['mean_time_to_best_s'], 1)} | {r['optimum_hits']} | {r['note']} |\n")
    print(open(f"{outdir}/summary.md").read())


if __name__ == "__main__":
    main()
