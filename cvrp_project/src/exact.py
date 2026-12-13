"""Exact CVRP solver for tiny instances (n <= ~12) by dynamic programming.

Step 1 (Held-Karp): for every subset S of customers, the cheapest route
        0 -> (all of S in some order) -> 0.            O(2^n * n^2)
Step 2 (set partitioning DP): split the customer set into at most K
        capacity-feasible subsets of minimum total route cost.   O(K * 3^n)

Implementation of the textbook Held-Karp (1962) recurrence.
Customer c (1..n) corresponds to bit (c - 1) of a mask.

Written for this project with AI assistance (Claude); see Appendix B of the report.
"""
INF = float("inf")


def best_route_per_subset(inst):
    n, d = inst.n, inst.dist
    full = 1 << n
    # dp[mask][j]: shortest path that starts at the depot, visits exactly the
    # customers in mask and ends at customer j+1 (bit j must be in mask).
    dp = [[INF] * n for _ in range(full)]
    parent = [[-1] * n for _ in range(full)]
    for j in range(n):
        dp[1 << j][j] = d[0][j + 1]
    for mask in range(1, full):
        for j in range(n):
            cur = dp[mask][j]
            if cur == INF:
                continue
            for k in range(n):
                if mask & (1 << k):
                    continue
                nm = mask | (1 << k)
                val = cur + d[j + 1][k + 1]
                if val < dp[nm][k]:
                    dp[nm][k] = val
                    parent[nm][k] = j

    cost = [INF] * full
    route = [None] * full
    cost[0], route[0] = 0, []
    for mask in range(1, full):
        best_j = min((j for j in range(n) if mask & (1 << j)),
                     key=lambda j: dp[mask][j] + d[j + 1][0])
        cost[mask] = dp[mask][best_j] + d[best_j + 1][0]
        # reconstruct the order of the route
        seq, m, j = [], mask, best_j
        while j != -1:
            seq.append(j + 1)
            pj = parent[m][j]
            m &= ~(1 << j)
            j = pj
        route[mask] = seq[::-1]
    return cost, route


def solve_exact(inst):
    """Return (optimal_cost, routes) using at most K vehicles."""
    n, K, Q = inst.n, inst.num_vehicles, inst.capacity
    full = 1 << n
    rcost, rseq = best_route_per_subset(inst)
    load = [0] * full
    for mask in range(1, full):
        low = (mask & -mask).bit_length()          # customer id of lowest bit
        load[mask] = load[mask & (mask - 1)] + inst.demands[low]

    # f[k][mask]: min cost to serve exactly the customers in mask with k routes.
    f = [[INF] * full for _ in range(K + 1)]
    choice = [[0] * full for _ in range(K + 1)]
    f[0][0] = 0
    for k in range(1, K + 1):
        for mask in range(1, full):
            low = mask & -mask
            # The route serving the lowest customer of mask is `sub`
            # (fixing it avoids counting the same partition several times).
            rest = mask ^ low
            sub_rest = rest
            while True:
                sub = sub_rest | low
                if load[sub] <= Q:
                    val = f[k - 1][mask ^ sub] + rcost[sub]
                    if val < f[k][mask]:
                        f[k][mask] = val
                        choice[k][mask] = sub
                if sub_rest == 0:
                    break
                sub_rest = (sub_rest - 1) & rest

    best_k = min(range(K + 1), key=lambda k: f[k][full - 1])
    if f[best_k][full - 1] == INF:
        return INF, None
    routes, mask, k = [], full - 1, best_k
    while mask:
        sub = choice[k][mask]
        routes.append(rseq[sub])
        mask ^= sub
        k -= 1
    return f[best_k][full - 1], routes
