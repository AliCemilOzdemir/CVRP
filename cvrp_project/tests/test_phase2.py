"""Phase 2 correctness tests.  Run:  python -m unittest discover -s tests -v

Written for this project with AI assistance (Claude); see AI_USAGE_AND_SECTION7.md.
"""
import itertools
import random
import unittest

from src.checker import check_solution
from src.clarke_wright import clarke_wright
from src.exact import solve_exact
from src.ga import genetic_algorithm, order_crossover
from src.generator import generate_medidrone, generate_tiny
from src.instance import Instance
from src.solution import route_load, total_cost
from src.split import split
from src.tabu import tabu_search


def split_brute_force(inst, tour, max_routes):
    """Try every way to cut the tour: 2^(n-1) possibilities."""
    n, best = len(tour), float("inf")
    for cuts in range(1 << (n - 1)):
        routes, cur = [], [tour[0]]
        for i in range(1, n):
            if cuts >> (i - 1) & 1:
                routes.append(cur)
                cur = []
            cur.append(tour[i])
        routes.append(cur)
        if len(routes) <= max_routes and all(route_load(inst, r) <= inst.capacity for r in routes):
            best = min(best, total_cost(inst, routes))
    return best


def tight_instance(n, seed):
    """Small instance whose capacity / fleet are tight (exercises the K logic)."""
    inst = generate_tiny(n, seed)
    inst.capacity = max(inst.demands) + 10
    inst.num_vehicles = -(-sum(inst.demands) // inst.capacity) + 1
    return inst


class TestClarkeWright(unittest.TestCase):
    def test_feasible_capacity_and_coverage(self):
        for seed in range(5):
            inst = generate_medidrone(seed, n=60)
            routes = clarke_wright(inst)
            inst_unlimited_k = len(routes)        # CW does not promise <= K
            ok, _, errors = check_solution(inst, routes)
            errors = [e for e in errors if "vehicles" not in e]
            self.assertEqual(errors, [], errors)
            self.assertGreaterEqual(inst_unlimited_k, 1)

    def test_simple_case(self):
        # two customers far apart on opposite sides -> no saving, two routes
        inst = Instance("t", [(0, 0), (10, 0), (-10, 0)], [0, 1, 1], 10, 2)
        self.assertEqual(sorted(map(sorted, clarke_wright(inst))), [[1], [2]])
        # two customers next to each other -> merged into one route
        inst = Instance("t", [(0, 0), (10, 0), (10, 1)], [0, 1, 1], 10, 2)
        self.assertEqual(len(clarke_wright(inst)), 1)


class TestSplit(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(1)
        for trial in range(30):
            inst = tight_instance(rng.randint(5, 9), seed=trial)
            tour = rng.sample(range(1, inst.n + 1), inst.n)
            for K in (inst.num_vehicles, inst.num_vehicles - 1, inst.n):
                inst.num_vehicles = K
                cost, routes, feasible = split(inst, tour)
                bf = split_brute_force(inst, tour, K)
                if bf == float("inf"):
                    self.assertFalse(feasible)
                else:
                    self.assertTrue(feasible)
                    self.assertAlmostEqual(cost, bf, places=6)
                    self.assertLessEqual(len(routes), K)
                    self.assertEqual([c for r in routes for c in r], tour)
                    self.assertTrue(check_solution(inst, routes, reported_cost=cost)[0])


class TestGA(unittest.TestCase):
    def test_ox_is_permutation(self):
        rng = random.Random(0)
        for _ in range(200):
            p1 = rng.sample(range(1, 21), 20)
            p2 = rng.sample(range(1, 21), 20)
            self.assertEqual(sorted(order_crossover(p1, p2, rng)), list(range(1, 21)))

    def test_ga_feasible(self):
        inst = generate_medidrone(3, n=40)
        res = genetic_algorithm(inst, time_limit=60, seed=1, max_iters=300)
        ok, cost, errors = check_solution(inst, res["best_routes"], res["best_cost"])
        self.assertTrue(ok, errors)


class TestTabu(unittest.TestCase):
    def test_delta_evaluation_and_feasibility(self):
        for seed in range(3):
            inst = generate_medidrone(seed, n=40)
            res = tabu_search(inst, time_limit=60, seed=seed, max_iters=200)
            self.assertLess(res["delta_drift"], 1e-6)
            ok, _, errors = check_solution(inst, res["best_routes"], res["best_cost"])
            self.assertTrue(ok, errors)

    def test_no_fake_improvements(self):
        """Regression test: with float distances, rounding drift of the summed deltas
        must not be recorded as an improvement (seen on tiny-n9: same optimum
        recorded twice, 1e-9 apart)."""
        inst = generate_tiny(9, 9)
        opt, _ = solve_exact(inst)
        # the drift appeared after about 150,000 iterations (seed 0) -> run 200,000
        res = tabu_search(inst, time_limit=600, seed=0, max_iters=200000)
        self.assertLess(res["delta_drift"], 1e-6)
        costs = [c for _, c in res["convergence"]]
        self.assertTrue(all(b < a - 1e-9 for a, b in zip(costs, costs[1:])))
        self.assertTrue(all(c >= opt - 1e-6 for c in costs))
        self.assertEqual(costs[-1], res["best_cost"])

    def test_tight_fleet(self):
        """CW may need more than K routes; TS must still return <= K routes."""
        for seed in range(5):
            inst = tight_instance(9, seed)
            inst.num_vehicles -= 1                 # = ceil(sum q / Q): very tight
            res = tabu_search(inst, time_limit=60, seed=seed, max_iters=300)
            opt, _ = solve_exact(inst)
            if opt == float("inf"):
                self.assertIsNone(res["best_routes"])
            elif res["best_routes"] is not None:
                ok, _, errors = check_solution(inst, res["best_routes"], res["best_cost"])
                self.assertTrue(ok, errors)
                self.assertGreaterEqual(res["best_cost"], opt - 1e-6)


class TestTinyOptimum(unittest.TestCase):
    def test_reach_optimum(self):
        for n in (7, 8, 9):
            inst = generate_tiny(n, n)
            opt, _ = solve_exact(inst)
            for algo in (genetic_algorithm, tabu_search):
                res = algo(inst, time_limit=60, seed=0, max_iters=500)
                self.assertTrue(check_solution(inst, res["best_routes"], res["best_cost"])[0])
                self.assertAlmostEqual(res["best_cost"], opt, places=4,
                                       msg=f"{algo.__name__} on n={n}")


if __name__ == "__main__":
    unittest.main()
