"""Generators for the team-specific MediDrone instance and the tiny instances.

Rules follow Task 2(b) of the project description.
Coordinates are rounded to 2 decimals so that the written .vrp file reproduces
the generated instance exactly.

Written for this project with AI assistance (Claude); see Appendix B of the report.
"""
import math
import random

from .instance import Instance

SQUARE = 1000.0
DEPOT = (500.0, 500.0)
CAPACITY = 100


def _clip(v):
    return min(max(v, 0.0), SQUARE)


def _fleet_size(demands):
    return math.ceil(sum(demands) / CAPACITY) + 1   # K = ceil(sum q / Q) + 1


def generate_medidrone(seed, n=100, cluster_sigma=60.0, random_share=0.2):
    """n customers: about 80% in 4-6 Gaussian clusters, 20% uniformly random.

    Cluster centres alternate between the European (x in [100, 400]) and the
    Asian side (x in [600, 900]), so both sides always get clusters.
    """
    rng = random.Random(seed)
    num_clusters = rng.randint(4, 6)
    n_random = round(random_share * n)
    n_clustered = n - n_random

    centres = []
    for c in range(num_clusters):
        x = rng.uniform(100, 400) if c % 2 == 0 else rng.uniform(600, 900)
        centres.append((x, rng.uniform(100, 900)))

    customers = []
    for i in range(n_clustered):
        cx, cy = centres[i % num_clusters]
        customers.append((_clip(rng.gauss(cx, cluster_sigma)),
                          _clip(rng.gauss(cy, cluster_sigma))))
    for _ in range(n_random):
        customers.append((rng.uniform(0, SQUARE), rng.uniform(0, SQUARE)))

    coords = [DEPOT] + [(round(x, 2), round(y, 2)) for x, y in customers]
    demands = [0] + [rng.randint(1, 30) for _ in range(n)]
    inst = Instance(f"MediDrone-n{n + 1}-seed{seed}", coords, demands, CAPACITY,
                    _fleet_size(demands), edge_type="MEDIDRONE")
    inst.cluster_centres = centres
    return inst


def generate_uniform(n, seed, edge_type="EUC_2D", name=None):
    """Uniform random customers in the square, depot in the centre, same demand
    rules. Used for the synthetic scaling instances of the complexity study
    (these are NOT the team-specific MediDrone instance)."""
    rng = random.Random(seed)
    coords = [DEPOT] + [(round(rng.uniform(0, SQUARE), 2), round(rng.uniform(0, SQUARE), 2))
                        for _ in range(n)]
    demands = [0] + [rng.randint(1, 30) for _ in range(n)]
    return Instance(name or f"scale-n{n}-seed{seed}", coords, demands, CAPACITY,
                    _fleet_size(demands), edge_type=edge_type)


def generate_tiny(n, seed):
    """Tiny instance (n = 7, 8, 9): uniform customers, MediDrone distance."""
    return generate_uniform(n, seed, edge_type="MEDIDRONE", name=f"tiny-n{n}-seed{seed}")
