"""Settings of the Phase 3 experiments (Task 7). Change parameters ONLY here.

Written for this project with AI assistance (Claude); see Appendix B of the report.
"""
import team_config

SEEDS = list(range(10))            # 10 recorded random seeds per instance and algorithm


def budget_seconds(n):
    """Equal wall-clock budget for GA and TS (project text: e.g. 30 s for n <= 50,
    60 s for larger n). Tiny instances get 5 s."""
    if n <= 12:
        return 5
    return 30 if n <= 50 else 60


# Algorithm parameters used in the main experiments.
# GA: chosen by the tuning study on A-n32-k5 (python param_study.py ga, 10 s x 5 seeds,
# 18 configurations) with the pre-defined rule "lowest mean gap": population 50,
# mutation 0.6, random initial population (CW seeding converged prematurely).
GA_PARAMS = {"pop_size": 50, "pc": 0.9, "pm": 0.6, "seed_with_cw": False}
# TS: fixed a priori (not tuned); the tenure study is a sensitivity analysis.
TS_PARAMS = {"tenure": (5, 15), "lam0": 10.0, "lam_factor": 1.2}

# Parallel worker processes. Every run is single-threaded; keep JOBS below the
# number of CPU cores so that runs do not compete for a core (fair budgets).
JOBS = 3


def instance_files(include_medidrone=True):
    files = [f"data/tiny_n{n}.vrp" for n, _ in team_config.TINY_INSTANCES]
    files += [f"data/{b}.vrp" for b in team_config.BENCHMARKS]
    if include_medidrone:
        files.append("data/medidrone.vrp")
    return files
