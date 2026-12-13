"""Genetic Algorithm with giant-tour representation and Split decoding.

Design follows the ideas of Prins (2004): chromosome = giant
tour (permutation of the customers), decoded optimally by Split, steady-state
replacement, and no two individuals with the same cost (diversity control).

Operators:
  * selection   : binary tournament
  * crossover   : Order Crossover (OX), applied with probability pc
  * mutation    : inversion of a random segment, applied with probability pm
  * replacement : steady state - the child replaces a random individual of the
                  worse half of the population; the best half (and therefore the
                  best individual, elitism) is never replaced
  * diversity   : a child whose cost already exists in the population is rejected

Fleet size K: Split returns a split with <= K routes whenever this giant tour
admits one. Otherwise the child is infeasible and gets the penalised fitness
cost + PEN * (routes - K), where PEN = sum_i 2 d(0, i). PEN is the cost of the
solution with one route per customer, an upper bound on the cost of any solution
(for metric d), so any feasible chromosome is better than any infeasible one.
Only feasible solutions are reported.

Written for this project with AI assistance (Claude); see Appendix B of the report.
"""
import random
import time

from .clarke_wright import clarke_wright
from .split import split


def order_crossover(p1, p2, rng):
    """OX: copy p1[i..j], fill the other positions with the missing genes in the
    order they appear in p2, starting after position j (cyclically)."""
    n = len(p1)
    i, j = sorted(rng.sample(range(n), 2))
    child = [None] * n
    child[i:j + 1] = p1[i:j + 1]
    used = set(p1[i:j + 1])
    pos = (j + 1) % n
    for k in range(n):
        g = p2[(j + 1 + k) % n]
        if g not in used:
            child[pos] = g
            pos = (pos + 1) % n
    return child


def inversion_mutation(tour, rng):
    i, j = sorted(rng.sample(range(len(tour)), 2))
    tour[i:j + 1] = tour[i:j + 1][::-1]


def genetic_algorithm(inst, time_limit, seed, pop_size=30, pc=0.9, pm=0.2,
                      max_iters=None, max_init_tries=1000, seed_with_cw=True):
    """Return a dict with best_cost, best_routes, iterations, time, convergence.

    One iteration = one child. A "generation" = pop_size iterations.
    """
    rng = random.Random(seed)
    K, d, n = inst.num_vehicles, inst.dist, inst.n
    PEN = sum(2 * d[0][i] for i in range(1, n + 1))
    start = time.perf_counter()

    def evaluate(tour):
        cost, routes, feasible = split(inst, tour)
        fit = cost if feasible else cost + PEN * (len(routes) - K)
        return fit, routes, feasible

    best = {"cost": float("inf"), "routes": None}
    convergence = []

    def record(fit, routes, feasible):
        if feasible and fit < best["cost"] - 1e-9:
            best["cost"], best["routes"] = fit, [list(r) for r in routes]
            convergence.append((time.perf_counter() - start, fit))

    # initial population: Clarke-Wright giant tour + random permutations
    population, seen = [], set()           # population entries: (fitness, tour)
    cw_tour = [c for r in clarke_wright(inst) for c in r]
    candidates = [cw_tour] if seed_with_cw else []
    tries = 0
    while len(population) < pop_size and tries < max_init_tries:
        tries += 1
        tour = candidates.pop() if candidates else rng.sample(range(1, n + 1), n)
        fit, routes, feasible = evaluate(tour)
        key = round(fit, 6)
        if key in seen:
            continue
        seen.add(key)
        population.append((fit, tour))
        record(fit, routes, feasible)

    def tournament():
        a, b = rng.sample(population, 2)
        return a if a[0] <= b[0] else b

    it = 0
    loop_start = time.perf_counter()     # end of initialisation
    while time.perf_counter() - start < time_limit and (max_iters is None or it < max_iters):
        it += 1
        p1, p2 = tournament()[1], tournament()[1]
        child = order_crossover(p1, p2, rng) if rng.random() < pc else list(p1)
        if rng.random() < pm:
            inversion_mutation(child, rng)
        fit, routes, feasible = evaluate(child)
        key = round(fit, 6)
        if key in seen:                     # duplicate cost -> reject (diversity)
            continue
        record(fit, routes, feasible)
        population.sort(key=lambda x: x[0])
        victim = rng.randrange(len(population) // 2, len(population))
        seen.discard(round(population[victim][0], 6))
        population[victim] = (fit, child)
        seen.add(key)

    return {"best_cost": best["cost"], "best_routes": best["routes"],
            "iterations": it, "time": time.perf_counter() - start,
            "loop_time": time.perf_counter() - loop_start,
            "convergence": convergence}
