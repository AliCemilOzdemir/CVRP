"""Split procedure (Prins, 2004): optimal cutting of a giant tour into routes.

Implementation of the shortest-path / dynamic-programming formulation.

DAG: nodes 0, 1, ..., n (node j = "the first j customers of the tour are served").
Arc (i, j), i < j, exists if customers tour[i..j-1] fit in one vehicle
(sum of demands <= Q); its cost is the length of the route
0 -> tour[i] -> ... -> tour[j-1] -> 0.
The best split is a shortest path from node 0 to node n.

Unlimited fleet (Bellman recurrence on the DAG):
    V[0] = 0,   V[j] = min_{i < j, arc (i,j) exists} V[i] + cost(i, j)

Fleet limited to K routes (one extra index = number of routes used):
    V_k[j] = min_{i < j, arc (i,j) exists} V_{k-1}[i] + cost(i, j),   k = 1..K
    answer = min_{k <= K} V_k[n]

For a fixed i the inner loop over j extends the route by one customer, so
cost(i, j) is updated in O(1) and the loop stops as soon as the load exceeds Q.
If a route has at most L customers this gives O(n L) (unlimited) and O(K n L)
(limited) time; in the worst case L = n, i.e. O(n^2) and O(K n^2).

Written for this project with AI assistance (Claude); see Appendix B of the report.
"""
INF = float("inf")


def _arcs(inst, tour, i):
    """Yield (j, cost(i, j)) for all feasible arcs leaving node i."""
    d, q, Q = inst.dist, inst.demands, inst.capacity
    load, cost, prev = 0, 0, 0
    for j in range(i + 1, len(tour) + 1):
        c = tour[j - 1]
        load += q[c]
        if load > Q:
            break
        if j == i + 1:
            cost = d[0][c] + d[c][0]
        else:                      # extend route: remove arc prev->0, add prev->c->0
            cost += d[prev][c] + d[c][0] - d[prev][0]
        prev = c
        yield j, cost


def _unlimited_routes(tour, pred):
    routes, j = [], len(tour)
    while j > 0:
        routes.append(list(tour[pred[j]:j]))
        j = pred[j]
    return routes[::-1]


def split(inst, tour):
    """Return (cost, routes, feasible).

    feasible is True if the returned split uses at most K routes. If no split of
    this giant tour with <= K routes exists, the unlimited-fleet optimum is
    returned with feasible = False.
    """
    n, K = len(tour), inst.num_vehicles

    # 1) unlimited fleet, O(n L). Also remember the number of routes.
    V = [0] + [INF] * n
    pred = [0] * (n + 1)
    nroutes = [0] * (n + 1)
    for i in range(n):
        if V[i] == INF:
            continue
        for j, c in _arcs(inst, tour, i):
            if V[i] + c < V[j]:
                V[j], pred[j], nroutes[j] = V[i] + c, i, nroutes[i] + 1
    if nroutes[n] <= K:
        # The unrestricted optimum already respects K, so it is also optimal
        # for the restricted problem (its feasible set is a subset).
        return V[n], _unlimited_routes(tour, pred), True

    # 2) fleet-limited DP, O(K n L)
    W = [[INF] * (n + 1) for _ in range(K + 1)]
    P = [[0] * (n + 1) for _ in range(K + 1)]
    W[0][0] = 0
    for k in range(1, K + 1):
        prev_row, row, prow = W[k - 1], W[k], P[k]
        for i in range(n):
            if prev_row[i] == INF:
                continue
            for j, c in _arcs(inst, tour, i):
                if prev_row[i] + c < row[j]:
                    row[j], prow[j] = prev_row[i] + c, i
    best_k = min(range(1, K + 1), key=lambda k: W[k][n])
    if W[best_k][n] == INF:
        return V[n], _unlimited_routes(tour, pred), False

    routes, j, k = [], n, best_k
    while j > 0:                      # walk back: route k serves tour[P[k][j]:j]
        i = P[k][j]
        routes.append(list(tour[i:j]))
        j, k = i, k - 1
    return W[best_k][n], routes[::-1], True
