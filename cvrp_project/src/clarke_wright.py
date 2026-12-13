"""Clarke-Wright savings algorithm (parallel version).

Based on the description in Clarke & Wright (1964) and
Toth & Vigo (2014).

Complexity: computing the n(n-1)/2 savings is O(n^2), sorting them O(n^2 log n),
and every merge relabels at most n customers (at most n-1 merges): O(n^2).
Total: O(n^2 log n).

Note on the fleet size K: Clarke-Wright is a greedy heuristic and does NOT
guarantee <= K routes. It only merges while capacity allows, so the result may
use more than K routes; callers must check this (the checker reports it).

Written for this project with AI assistance (Claude); see Appendix B of the report.
"""


def clarke_wright(inst):
    n, d, q, Q = inst.n, inst.dist, inst.demands, inst.capacity

    # 1. one route per customer: 0 -> i -> 0
    routes = {i: [i] for i in range(1, n + 1)}   # route id -> customer list
    load = {i: q[i] for i in range(1, n + 1)}
    route_of = list(range(n + 1))                # customer -> route id

    # 2. savings s(i, j) = d(0,i) + d(0,j) - d(i,j), sorted in decreasing order
    #    (ties broken by (i, j) so that the result is deterministic)
    savings = [(d[0][i] + d[0][j] - d[i][j], i, j)
               for i in range(1, n + 1) for j in range(i + 1, n + 1)]
    savings.sort(key=lambda s: (-s[0], s[1], s[2]))

    # 3. greedy merging
    for s, i, j in savings:
        if s <= 0:
            break                                # no more profitable merges
        ri, rj = route_of[i], route_of[j]
        if ri == rj or load[ri] + load[rj] > Q:
            continue
        a, b = routes[ri], routes[rj]
        # i and j must be end points of their routes (adjacent to the depot).
        # Distances are symmetric, so a route may be reversed freely.
        if a[-1] != i:
            if a[0] != i:
                continue
            a.reverse()
        if b[0] != j:
            if b[-1] != j:
                continue
            b.reverse()
        # merge: ... -> i -> j -> ...   (arc i-j replaces arcs i-0 and 0-j)
        a.extend(b)
        load[ri] += load[rj]
        for c in b:
            route_of[c] = ri
        del routes[rj], load[rj]

    return list(routes.values())
