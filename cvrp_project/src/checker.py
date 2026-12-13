"""Independent feasibility checker.

It deliberately does NOT use inst.dist or src/solution.py: distances are
recomputed from the coordinates, so a bug in the distance matrix or in the
evaluation code used by the algorithms would be detected here.

Written for this project with AI assistance (Claude); see Appendix B of the report.
"""
from .instance import DISTANCE_FUNCTIONS


def check_solution(inst, routes, reported_cost=None, tol=1e-6):
    """Return (is_feasible, recomputed_cost, list_of_error_messages).

    Checks: (1) every route is non-empty and contains only customer ids 1..n,
    (2) every customer is visited exactly once, (3) load <= Q on every route,
    (4) at most K routes, (5) reported cost equals recomputed cost.
    """
    errors = []
    n, Q, K = inst.n, inst.capacity, inst.num_vehicles
    dist = DISTANCE_FUNCTIONS[inst.edge_type]
    xy = inst.coords

    visits = [0] * (n + 1)
    cost = 0
    for r, route in enumerate(routes):
        if not route:
            errors.append(f"route {r} is empty")
            continue
        bad = [c for c in route if not (isinstance(c, int) and 1 <= c <= n)]
        if bad:
            errors.append(f"route {r} contains invalid ids {bad}")
            continue
        load = 0
        prev = 0                                  # start at the depot
        for c in route:
            visits[c] += 1
            load += inst.demands[c]
            cost += dist(xy[prev], xy[c])
            prev = c
        cost += dist(xy[prev], xy[0])             # return to the depot
        if load > Q:
            errors.append(f"route {r} overloaded: load {load} > Q={Q}")

    missing = [c for c in range(1, n + 1) if visits[c] == 0]
    repeated = [c for c in range(1, n + 1) if visits[c] > 1]
    if missing:
        errors.append(f"customers not visited: {missing}")
    if repeated:
        errors.append(f"customers visited more than once: {repeated}")
    if len(routes) > K:
        errors.append(f"{len(routes)} routes used but only K={K} vehicles")
    if reported_cost is not None and abs(reported_cost - cost) > tol:
        errors.append(f"reported cost {reported_cost} != recomputed cost {cost}")

    return len(errors) == 0, cost, errors
