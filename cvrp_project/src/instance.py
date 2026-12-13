"""CVRP instance: data container, distance matrix, CVRPLIB/TSPLIB parser and writer.

Written for this project with AI assistance (Claude); see Appendix B of the report.
File format reference: TSPLIB / CVRPLIB
format description (Reinelt, TSPLIB95).

Index convention used everywhere in this project:
    0        = depot
    1 .. n   = customers
"""
import math
import re

BOSPHORUS_X = 500.0   # x < 500: European side, x >= 500: Asian side
BOSPHORUS_PENALTY = 150.0


def side(x):
    """0 = European side, 1 = Asian side."""
    return 0 if x < BOSPHORUS_X else 1


def euc_2d_rounded(a, b):
    """CVRPLIB EUC_2D distance: Euclidean distance rounded to the nearest integer."""
    return int(math.hypot(a[0] - b[0], a[1] - b[1]) + 0.5)


def medidrone_distance(a, b):
    """MediDrone distance: exact Euclidean distance + P if the two points are on
    different sides of the Bosphorus. NOT rounded (see docs/theory.md, Section 4)."""
    d = math.hypot(a[0] - b[0], a[1] - b[1])
    if side(a[0]) != side(b[0]):
        d += BOSPHORUS_PENALTY
    return d


DISTANCE_FUNCTIONS = {
    "EUC_2D": euc_2d_rounded,
    "MEDIDRONE": medidrone_distance,
}


class Instance:
    def __init__(self, name, coords, demands, capacity, num_vehicles,
                 edge_type="EUC_2D", bks=None):
        assert len(coords) == len(demands) and demands[0] == 0
        self.name = name
        self.coords = coords            # list of (x, y), coords[0] = depot
        self.demands = demands          # demands[0] = 0
        self.capacity = capacity        # Q
        self.num_vehicles = num_vehicles  # K
        self.edge_type = edge_type
        self.bks = bks                  # best-known solution value (None if unknown)
        self.n = len(coords) - 1        # number of customers
        f = DISTANCE_FUNCTIONS[edge_type]
        # Full (n+1) x (n+1) distance matrix, computed once: O(n^2) time and memory.
        self.dist = [[f(a, b) for b in coords] for a in coords]

    def __repr__(self):
        return (f"Instance({self.name}: n={self.n}, Q={self.capacity}, "
                f"K={self.num_vehicles}, total demand={sum(self.demands)}, BKS={self.bks})")


def read_instance(path):
    """Parse a CVRPLIB (TSPLIB-style) .vrp file.

    Supported keys: NAME, COMMENT, DIMENSION, CAPACITY, VEHICLES, EDGE_WEIGHT_TYPE,
    sections NODE_COORD_SECTION, DEMAND_SECTION, DEPOT_SECTION.
    The depot is moved to index 0; customers keep their file order.
    """
    header = {}
    coords, demands, depots = {}, {}, []
    section = None
    with open(path) as fh:
        for raw in fh:
            line = raw.strip()
            if not line or line == "EOF":
                continue
            if line.endswith("SECTION"):
                section = line
                continue
            if ":" in line and section is None:
                key, value = line.split(":", 1)
                header[key.strip().upper()] = value.strip()
                continue
            parts = line.split()
            if section == "NODE_COORD_SECTION":
                coords[int(parts[0])] = (float(parts[1]), float(parts[2]))
            elif section == "DEMAND_SECTION":
                demands[int(parts[0])] = int(parts[1])
            elif section == "DEPOT_SECTION":
                if int(parts[0]) != -1:
                    depots.append(int(parts[0]))

    if len(depots) != 1:
        raise ValueError(f"{path}: expected exactly one depot, found {depots}")
    dim = int(header["DIMENSION"])
    if len(coords) != dim or len(demands) != dim:
        raise ValueError(f"{path}: DIMENSION={dim} but found {len(coords)} coords, "
                         f"{len(demands)} demands")

    depot = depots[0]
    order = [depot] + [i for i in sorted(coords) if i != depot]
    name = header.get("NAME", path)
    comment = header.get("COMMENT", "")

    # Number of vehicles K: VEHICLES key, otherwise "-k<K>" in the name,
    # otherwise "trucks: K" in the comment.
    if "VEHICLES" in header:
        k = int(header["VEHICLES"])
    else:
        m = re.search(r"-k(\d+)", name) or re.search(r"trucks:\s*(\d+)", comment)
        if m is None:
            raise ValueError(f"{path}: number of vehicles not found")
        k = int(m.group(1))

    # Best-known / optimal value, if written in the comment (Augerat files do this).
    m = re.search(r"(?:Optimal|Best)\s+value:\s*([\d.]+)", comment)
    bks = float(m.group(1)) if m else None

    return Instance(
        name=name,
        coords=[coords[i] for i in order],
        demands=[0] + [demands[i] for i in order[1:]],
        capacity=int(header["CAPACITY"]),
        num_vehicles=k,
        edge_type=header.get("EDGE_WEIGHT_TYPE", "EUC_2D"),
        bks=bks,
    )


def write_instance(inst, path, comment=""):
    """Write an instance in the same CVRPLIB format (depot = node 1 in the file)."""
    with open(path, "w") as fh:
        fh.write(f"NAME : {inst.name}\n")
        fh.write(f"COMMENT : {comment}\n")
        fh.write("TYPE : CVRP\n")
        fh.write(f"DIMENSION : {inst.n + 1}\n")
        fh.write(f"EDGE_WEIGHT_TYPE : {inst.edge_type}\n")
        fh.write(f"CAPACITY : {inst.capacity}\n")
        fh.write(f"VEHICLES : {inst.num_vehicles}\n")
        fh.write("NODE_COORD_SECTION\n")
        for i, (x, y) in enumerate(inst.coords):
            fh.write(f"{i + 1} {x:.2f} {y:.2f}\n")
        fh.write("DEMAND_SECTION\n")
        for i, q in enumerate(inst.demands):
            fh.write(f"{i + 1} {q}\n")
        fh.write("DEPOT_SECTION\n1\n-1\nEOF\n")
