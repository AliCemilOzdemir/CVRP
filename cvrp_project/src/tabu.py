"""Tabu Search on a route-based solution.

The general scheme (tabu list of move attributes, tenure,
aspiration, adaptive penalty for capacity) follows Glover & Laguna (1997) and
Gendreau, Hertz & Laporte (1994).

Solution: exactly K route "slots" (lists of customers, a slot may be empty), so
the fleet constraint "at most K routes" can never be violated.

Capacity: overloaded routes are allowed during the search with the penalised
objective
        f(s) = distance(s) + lam * sum_r max(0, load_r - Q),
and lam is adapted every iteration (x1.2 if the current solution is infeasible,
/1.2 if it is feasible). Only feasible solutions are stored as "best".
Reason: with tight instances it can be hard to move between feasible solutions
(Task 1.3: feasibility itself is NP-complete); the penalty lets the search
cross infeasible regions.

Neighbourhood (all moves are evaluated in O(1) with delta formulas):
  * relocate : move customer u from route r to any position of another route t
  * swap     : exchange customers u (route r) and v (route t), r != t
  * 2-opt    : reverse a segment inside one route

Delta formulas (a, b = neighbours of u;  c, e = consecutive nodes in route t):
  relocate:  d(a,b) - d(a,u) - d(u,b)  +  d(c,u) + d(u,e) - d(c,e)
  swap:      d(a,v) + d(v,b) - d(a,u) - d(u,b)  +  d(c,u) + d(u,e) - d(c,v) - d(v,e)
  2-opt (route p_0..p_{m+1}, reverse p_{i+1}..p_j):
             d(p_i,p_j) + d(p_{i+1},p_{j+1}) - d(p_i,p_{i+1}) - d(p_j,p_{j+1})

Tabu list:
  * relocate / swap: after u leaves route r, the attribute (u, r) is tabu, i.e.
    u may not re-enter route r for `tenure` iterations;
  * 2-opt: the two removed arcs are tabu (may not be re-added).
  The tenure is drawn uniformly from [tenure_min, tenure_max] for each move.
Aspiration: a tabu move is accepted if it yields a feasible solution better than
the best feasible solution found so far.

Written for this project with AI assistance (Claude); see Appendix B of the report.
"""
import random
import time

from .clarke_wright import clarke_wright
from .solution import route_load, total_cost


def _fit_to_k(inst, routes, lam):
    """If the initial solution has more than K routes, dissolve the routes with the
    smallest load and insert their customers at the cheapest position
    (distance + lam * extra overload) of the remaining routes. Then pad with
    empty routes up to exactly K slots."""
    d, q, Q, K = inst.dist, inst.demands, inst.capacity, inst.num_vehicles
    routes = sorted((list(r) for r in routes), key=lambda r: -route_load(inst, r))
    while len(routes) > K:
        for u in routes.pop():
            best = None
            for t, rt in enumerate(routes):
                load = route_load(inst, rt)
                extra = max(0, load + q[u] - Q) - max(0, load - Q)
                p = [0] + rt + [0]
                for j in range(len(p) - 1):
                    val = d[p[j]][u] + d[u][p[j + 1]] - d[p[j]][p[j + 1]] + lam * extra
                    if best is None or val < best[0]:
                        best = (val, t, j)
            routes[best[1]].insert(best[2], u)
    return routes + [[] for _ in range(K - len(routes))]


def tabu_search(inst, time_limit, seed, max_iters=None, tenure=(5, 15),
                lam0=10.0, lam_factor=1.2, lam_bounds=(0.1, 10000.0), init_routes=None):
    rng = random.Random(seed)
    d, q, Q, K = inst.dist, inst.demands, inst.capacity, inst.num_vehicles
    start = time.perf_counter()

    lam = lam0
    routes = _fit_to_k(inst, init_routes or clarke_wright(inst), lam)
    loads = [route_load(inst, r) for r in routes]
    cur_dist = total_cost(inst, routes)

    def over(load):
        return load - Q if load > Q else 0

    total_over = sum(over(x) for x in loads)
    tabu_cust = {}     # (customer, route) -> last iteration in which it is tabu
    tabu_arc = {}      # (a, b) with a < b   -> last iteration in which it is tabu

    def arc(a, b):
        return (a, b) if a < b else (b, a)

    best_cost, best_routes = float("inf"), None
    convergence = []
    if total_over == 0:
        best_cost, best_routes = cur_dist, [list(r) for r in routes if r]
        convergence.append((time.perf_counter() - start, best_cost))

    it = 0
    loop_start = time.perf_counter()     # end of initialisation
    while time.perf_counter() - start < time_limit and (max_iters is None or it < max_iters):
        it += 1
        P = [[0] + r + [0] for r in routes]
        best_val, move = float("inf"), None

        def consider(val, dd, dover, is_tabu, mv):
            nonlocal best_val, move
            if val >= best_val:
                return
            if is_tabu:
                # aspiration: new best feasible solution
                if not (total_over + dover == 0 and cur_dist + dd < best_cost - 1e-9):
                    return
            best_val, move = val, mv + (dd,)

        for r in range(K):
            pr = P[r]
            for i in range(1, len(pr) - 1):
                u, a, b = pr[i], pr[i - 1], pr[i + 1]
                rem = d[a][b] - d[a][u] - d[u][b]
                dover_r = over(loads[r] - q[u]) - over(loads[r])
                # relocate u: route r -> route t, inserted between pt[j], pt[j+1]
                for t in range(K):
                    if t == r:
                        continue
                    pt = P[t]
                    dover = dover_r + over(loads[t] + q[u]) - over(loads[t])
                    pen = lam * dover
                    is_tabu = tabu_cust.get((u, t), 0) >= it
                    for j in range(len(pt) - 1):
                        c, e = pt[j], pt[j + 1]
                        dd = rem + d[c][u] + d[u][e] - d[c][e]
                        consider(dd + pen, dd, dover, is_tabu, ("rel", r, i, t, j))
                # swap u (route r, pos i) with v (route t, pos j), only t > r
                for t in range(r + 1, K):
                    pt = P[t]
                    for j in range(1, len(pt) - 1):
                        v, c, e = pt[j], pt[j - 1], pt[j + 1]
                        dd = (d[a][v] + d[v][b] - d[a][u] - d[u][b]
                              + d[c][u] + d[u][e] - d[c][v] - d[v][e])
                        dover = (over(loads[r] - q[u] + q[v]) - over(loads[r])
                                 + over(loads[t] - q[v] + q[u]) - over(loads[t]))
                        is_tabu = (tabu_cust.get((u, t), 0) >= it
                                   or tabu_cust.get((v, r), 0) >= it)
                        consider(dd + lam * dover, dd, dover, is_tabu, ("swp", r, i, t, j))
            # 2-opt inside route r: reverse pr[i+1..j]
            m = len(pr) - 2
            for i in range(0, m - 1):
                for j in range(i + 2, m + 1):
                    dd = (d[pr[i]][pr[j]] + d[pr[i + 1]][pr[j + 1]]
                          - d[pr[i]][pr[i + 1]] - d[pr[j]][pr[j + 1]])
                    is_tabu = (tabu_arc.get(arc(pr[i], pr[j]), 0) >= it
                               or tabu_arc.get(arc(pr[i + 1], pr[j + 1]), 0) >= it)
                    consider(dd, dd, 0, is_tabu, ("2opt", r, i, r, j))

        if move is None:            # every move tabu and none aspirated
            continue

        kind, r, i, t, j, dd = move
        ten = rng.randint(*tenure)
        if kind == "rel":
            u = routes[r].pop(i - 1)
            routes[t].insert(j, u)
            loads[r] -= q[u]
            loads[t] += q[u]
            tabu_cust[(u, r)] = it + ten
        elif kind == "swp":
            u, v = routes[r][i - 1], routes[t][j - 1]
            routes[r][i - 1], routes[t][j - 1] = v, u
            loads[r] += q[v] - q[u]
            loads[t] += q[u] - q[v]
            tabu_cust[(u, r)] = it + ten
            tabu_cust[(v, t)] = it + ten
        else:
            pr = P[r]
            tabu_arc[arc(pr[i], pr[i + 1])] = it + ten
            tabu_arc[arc(pr[j], pr[j + 1])] = it + ten
            routes[r][i:j] = routes[r][i:j][::-1]     # = pr[i+1..j] reversed

        cur_dist += dd
        total_over = sum(over(x) for x in loads)
        lam = min(lam * lam_factor, lam_bounds[1]) if total_over > 0 \
            else max(lam / lam_factor, lam_bounds[0])
        if total_over == 0 and cur_dist < best_cost - 1e-9:
            # Possible new best: re-evaluate exactly (O(n), rare) so that floating-point
            # drift of the summed deltas cannot create a fake "improvement".
            cur_dist = total_cost(inst, routes)
            if cur_dist < best_cost - 1e-9:
                best_cost, best_routes = cur_dist, [list(x) for x in routes if x]
                convergence.append((time.perf_counter() - start, best_cost))

    # Consistency check of the O(1) delta evaluation: the incrementally tracked
    # distance must equal a full re-evaluation of the current solution.
    delta_drift = abs(cur_dist - total_cost(inst, routes))
    return {"best_cost": best_cost, "best_routes": best_routes,
            "iterations": it, "time": time.perf_counter() - start,
            "loop_time": time.perf_counter() - loop_start,
            "convergence": convergence, "delta_drift": delta_drift}
