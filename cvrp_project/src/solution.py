"""Solution representation and evaluation.

A solution is a list of routes; a route is a list of customer indices WITHOUT the
depot, e.g. [[3, 1, 7], [2, 5]] means 0-3-1-7-0 and 0-2-5-0.

Written for this project with AI assistance (Claude); see Appendix B of the report.
"""


def route_cost(inst, route):
    """Length of 0 -> route[0] -> ... -> route[-1] -> 0.  O(len(route))."""
    if not route:
        return 0
    d = inst.dist
    cost = d[0][route[0]] + d[route[-1]][0]
    for a, b in zip(route, route[1:]):
        cost += d[a][b]
    return cost


def route_load(inst, route):
    return sum(inst.demands[i] for i in route)


def total_cost(inst, routes):
    """Full evaluation of a solution: O(n)."""
    return sum(route_cost(inst, r) for r in routes)
