"""Phase 1: create / check all instances and compute exact optima of tiny instances.

Usage:  python make_data.py
Outputs:
    data/medidrone.vrp, data/tiny_n7.vrp, data/tiny_n8.vrp, data/tiny_n9.vrp
    results/instances_summary.csv
    results/tiny_optima.csv
    figures/medidrone_instance.png

Written for this project with AI assistance (Claude); see AI_USAGE_AND_SECTION7.md.
"""
import csv
import os
import time

import team_config
from src.checker import check_solution
from src.exact import solve_exact
from src.generator import generate_medidrone, generate_tiny
from src.instance import read_instance, side, write_instance
from src.plotting import plot_instance

os.makedirs("results", exist_ok=True)
os.makedirs("figures", exist_ok=True)


def main():
    summary = []

    # (b) team-specific MediDrone instance
    if team_config.STUDENT_ID_LAST4 is None:
        print("SKIPPED MediDrone: set STUDENT_ID_LAST4 in team_config.py")
    else:
        seed = team_config.team_seed()
        md = generate_medidrone(seed)
        write_instance(md, "data/medidrone.vrp",
                       comment=f"MediDrone team instance, seed={seed} "
                               f"(= sum of {team_config.STUDENT_ID_LAST4})")
        md = read_instance("data/medidrone.vrp")          # always work from the file
        n_asia = sum(side(x) for x, _ in md.coords[1:])
        print(md, f"| European: {md.n - n_asia}, Asian: {n_asia}")
        plot_instance(md, "figures/medidrone_instance.png")
        summary.append(md)

    # (c) tiny instances + exact optimum
    rows = []
    for n, s in team_config.TINY_INSTANCES:
        tiny = generate_tiny(n, s)
        path = f"data/tiny_n{n}.vrp"
        write_instance(tiny, path, comment=f"tiny instance, seed={s}")
        tiny = read_instance(path)
        t0 = time.perf_counter()
        opt, routes = solve_exact(tiny)
        elapsed = time.perf_counter() - t0
        ok, cost, errors = check_solution(tiny, routes, reported_cost=opt)
        assert ok, errors
        print(f"{tiny.name}: optimum = {opt:.2f} with {len(routes)} routes "
              f"{routes} ({elapsed:.2f} s, checker OK)")
        rows.append([tiny.name, tiny.n, tiny.capacity, tiny.num_vehicles,
                     sum(tiny.demands), repr(opt), len(routes), routes, f"{elapsed:.3f}"])
        summary.append(tiny)
    with open("results/tiny_optima.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["instance", "n", "Q", "K", "total_demand", "optimal_cost",
                    "routes_used", "optimal_routes", "time_s"])
        w.writerows(rows)

    # (a) public benchmarks (files must be downloaded from CVRPLIB into data/)
    for name in team_config.BENCHMARKS:
        path = f"data/{name}.vrp"
        if not os.path.exists(path):
            print(f"MISSING: {path}  -> download it from CVRPLIB (Augerat set A)")
            continue
        inst = read_instance(path)
        print(inst)
        summary.append(inst)

    with open("results/instances_summary.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["instance", "n", "Q", "K", "total_demand", "min_routes_lb",
                    "edge_type", "BKS"])
        for i in summary:
            lb = -(-sum(i.demands) // i.capacity)       # ceil(sum q / Q)
            w.writerow([i.name, i.n, i.capacity, i.num_vehicles, sum(i.demands), lb,
                        i.edge_type, i.bks if i.bks is not None else ""])


if __name__ == "__main__":
    main()
