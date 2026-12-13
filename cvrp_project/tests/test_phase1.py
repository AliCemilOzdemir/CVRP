"""Phase 1 tests.  Run:  python -m unittest discover -s tests -v

Written for this project with AI assistance (Claude); see AI_USAGE_AND_SECTION7.md.
"""
import itertools
import os
import random
import tempfile
import unittest

from src.checker import check_solution
from src.exact import solve_exact
from src.generator import generate_medidrone, generate_tiny
from src.instance import Instance, euc_2d_rounded, read_instance, write_instance
from src.solution import total_cost


def brute_force(inst):
    """Independent exact method: every permutation x every way to cut it."""
    n, best = inst.n, (float("inf"), None)
    for perm in itertools.permutations(range(1, n + 1)):
        for cuts in range(1 << (n - 1)):          # bit i set = cut after position i
            routes, cur = [], [perm[0]]
            for i in range(1, n):
                if cuts >> (i - 1) & 1:
                    routes.append(cur)
                    cur = []
                cur.append(perm[i])
            routes.append(cur)
            if len(routes) > inst.num_vehicles:
                continue
            if any(sum(inst.demands[c] for c in r) > inst.capacity for r in routes):
                continue
            c = total_cost(inst, routes)
            if c < best[0]:
                best = (c, routes)
    return best


class TestPhase1(unittest.TestCase):
    def test_rounding(self):
        self.assertEqual(euc_2d_rounded((0, 0), (3, 4)), 5)
        self.assertEqual(euc_2d_rounded((0, 0), (1, 1)), 1)      # 1.414 -> 1
        self.assertEqual(euc_2d_rounded((0, 0), (1, 2)), 2)      # 2.236 -> 2
        self.assertEqual(euc_2d_rounded((0, 0), (0.5, 0)), 1)    # 0.5 rounds up

    def test_write_read_roundtrip(self):
        inst = generate_medidrone(seed=123)
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "x.vrp")
            write_instance(inst, path)
            back = read_instance(path)
        self.assertEqual(back.coords, inst.coords)
        self.assertEqual(back.demands, inst.demands)
        self.assertEqual((back.capacity, back.num_vehicles, back.edge_type),
                         (inst.capacity, inst.num_vehicles, inst.edge_type))

    def test_medidrone_rules(self):
        inst = generate_medidrone(seed=123)
        self.assertEqual(inst.n, 100)
        self.assertEqual(inst.coords[0], (500.0, 500.0))
        self.assertTrue(all(1 <= q <= 30 for q in inst.demands[1:]))
        self.assertEqual(inst.num_vehicles, -(-sum(inst.demands) // 100) + 1)
        self.assertTrue(4 <= len(inst.cluster_centres) <= 6)
        sides = {x >= 500 for x, _ in inst.coords[1:]}
        self.assertEqual(sides, {True, False})

    def test_penalised_distance_is_metric(self):
        """Empirical support for the proof in docs/theory.md, Section 4."""
        inst = generate_medidrone(seed=7, n=40)
        d, m = inst.dist, inst.n + 1
        for i, j, k in itertools.product(range(m), repeat=3):
            self.assertLessEqual(d[i][k], d[i][j] + d[j][k] + 1e-9)
        for i, j in itertools.product(range(m), repeat=2):
            self.assertEqual(d[i][j], d[j][i])

    def test_checker_detects_errors(self):
        inst = generate_tiny(6, seed=1)
        good = [[1, 2, 3], [4, 5, 6]]
        inst.num_vehicles = 3
        inst.capacity = 10 ** 6
        ok, cost, _ = check_solution(inst, good, reported_cost=total_cost(inst, good))
        self.assertTrue(ok)
        self.assertFalse(check_solution(inst, [[1, 2, 3], [4, 5]])[0])           # missing 6
        self.assertFalse(check_solution(inst, [[1, 2, 3], [3, 4, 5, 6]])[0])     # 3 twice
        self.assertFalse(check_solution(inst, [[1], [2], [3], [4, 5, 6]])[0])   # > K routes
        self.assertFalse(check_solution(inst, good, reported_cost=cost - 1)[0])  # wrong cost
        self.assertFalse(check_solution(inst, [[0, 1, 2, 3], [4, 5, 6]])[0])     # depot inside
        inst.capacity = 1
        self.assertFalse(check_solution(inst, good)[0])                          # overload

    def test_exact_matches_brute_force(self):
        rng = random.Random(0)
        for trial in range(4):
            inst = generate_tiny(6, seed=100 + trial)
            # small capacity -> several routes, exercising the partition DP
            inst.capacity = max(inst.demands) + rng.randint(0, 30)
            inst.num_vehicles = 6
            opt, routes = solve_exact(inst)
            bf, _ = brute_force(inst)
            self.assertAlmostEqual(opt, bf, places=6)
            self.assertTrue(check_solution(inst, routes, reported_cost=opt)[0])

    def test_exact_respects_K(self):
        coords = [(0, 0), (10, 0), (-10, 0), (0, 10)]
        inst = Instance("k-test", coords, [0, 5, 5, 5], capacity=10, num_vehicles=2)
        opt, routes = solve_exact(inst)
        self.assertEqual(len(routes), 2)
        inst.num_vehicles = 1                      # total demand 15 > Q -> infeasible
        self.assertEqual(solve_exact(inst)[1], None)


if __name__ == "__main__":
    unittest.main()
