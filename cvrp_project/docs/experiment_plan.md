# Phase 3 – Experiment plan (Tasks 6 and 7)

Status: tuning, tenure and complexity studies DONE (final settings); main experiments
on tiny + CVRPLIB instances run with the settings below. MediDrone waits for the team seed.
Everything in `results/quick/` and `figures/quick/` comes from shortened test runs and
must NOT be reported.

## 1. Main experiment protocol (`run_experiments.py`)

| Item | Setting |
|---|---|
| Instances | tiny n=7, 8, 9 · A-n32-k5 · A-n45-k6 · A-n60-k9 · A-n80-k10 · MediDrone (once the seed exists) |
| Algorithms | CW (deterministic, 1 run) · GA · TS |
| Seeds | 0, 1, …, 9 for every stochastic run (stored in `runs.csv`) |
| Equal budget | GA = TS wall-clock: 5 s (tiny), 30 s (n ≤ 50), 60 s (n > 50) |
| Parameters | `experiment_config.py` (single source; copied into every CSV row) |
| Validation | every reported solution passes `src/checker.py` (column `checker_ok`) |
| Reference | exact DP optimum (tiny) · CVRPLIB BKS (A instances) · none (MediDrone) |
| Hardware | written to `results/hardware.txt` |
| Parallelism | 3 worker processes on a 4-core machine; each run is single-threaded |

**Clarke–Wright:** a CW solution with more than `K` routes is infeasible. It is stored with
`feasible=False` and no gap, and the tables print it as "infeasible (r routes > K)". It is
never ranked against feasible GA/TS results. (Observed: A-n45-k6, 7 routes > K = 6.)

**Estimated run time:** about 5,100 CPU-seconds, i.e. about 30 min with 3 workers. Parameter
studies add about 4 min and the complexity study about 1 min.

## 2. Outputs → project requirements

| Requirement (Task 7) | Produced by | File |
|---|---|---|
| best, mean, std, runtime, gap per instance and algorithm | `summarize.py` | `results/summary.md`, `summary.csv` |
| tiny instances: optimum reached x/10 | `summarize.py` | column `optimum_hits` |
| raw results of all runs (CSV) | `run_experiments.py` | `results/runs.csv` |
| convergence GA vs TS on a medium instance | `make_plots.py` | `figures/convergence_A-n45-k6.png` |
| MediDrone routes, colour per route, Bosphorus line | `make_plots.py` | `figures/routes_MediDrone_{GA,TS}.png` |
| number of routes crossing the strait | `summarize.py` | `note` column of the MediDrone rows |
| parameter study with plot | `param_study.py` | `figures/param_tenure.png`, `figures/param_ga.png` |
| log–log time vs n, slope (Task 6) | `complexity.py` | `figures/complexity_loglog.png`, `results/complexity.csv` |

## 3. Complexity predictions (Task 6) and preliminary measurement

Notation: `n` customers, `K` vehicles, `L` = max customers per route, `P` = population size.

| Operation | Prediction | Measured slope (final run) |
|---|---|---|
| Split, unlimited fleet | `O(nL)` → slope ≈ 1 (L is constant here: Q = 100, q ∈ [1,30]) | 1.09 |
| Split, fleet limit K | `O(K n L)`, and `K ≈ Σq/Q ∝ n` → slope ≈ 2 | 2.02 |
| GA child (OX `O(n)` + mutation `O(n)` + Split + sort `O(P log P)`) | dominated by Split → slope ≈ 2 | 1.97 |
| GA generation (= P children) | `O(P · (K n L + P log P))` | – |
| TS iteration: relocate `n(n+K)`, swap `O(n²)`, 2-opt `O(nL)`, each `O(1)` | `O(n²)` → slope ≈ 2 | 2.11 |
| one move, delta evaluation | `O(1)` → slope 0 | 0.44 |
| one move, full re-evaluation | `O(n)` → slope 1 | 0.96 |

Explanations to verify in the final run:
* Random giant tours of these instances almost always need more than `K` routes in the
  unlimited split (measured share of random tours: 22 % at n = 25, 98 % at n = 50, 100 % for n ≥ 100), so the fleet-limited DP runs
  and the GA's cost per child is quadratic, not linear.
* The delta evaluation is constant in the RAM model. It still grows slightly in practice because
  the `(n+1)²` distance matrix stops fitting in the CPU caches and Python list lookups get slower
  (memory effects, not more operations).
* With delta evaluation one TS iteration costs `O(n²)`; with full re-evaluation of every
  neighbour it would be `O(n³)`. Measured per-move ratio full/delta (final run): 13× at n = 25,
  41× at n = 100, 57× at n = 200, 53× at n = 400.

## 4. GA parameters – review and tuning (final)

**Diagnosis (debugging).** In the first tuning run all 9 configurations stopped at almost the
same cost (827–829 on A-n32-k5, gap ≈ 5.7 %), only slightly better than the CW giant tour
(Split cost 842). Comparison runs (10 s, seeds 0–2) with a purely random initial population
reached 784 (optimum), 784 and 871. Cause: the CW individual is much better than the random
individuals, tournament selection copies it into the whole population within a few
generations, and the population loses its diversity (premature convergence). This is a design
issue, not a coding error.

**Tuning study** (`python param_study.py ga`; A-n32-k5, 10 s, seeds 0–4, 18 configurations:
population {20, 50, 100} × mutation {0.1, 0.3, 0.6} × start {CW-seeded, random}):
CW-seeded configurations have a mean gap of 5.59–5.94 %; random-start configurations have
2.22–5.41 %. Selection rule fixed before the study: lowest mean gap → **population 50,
pc 0.9, pm 0.6, random start** (mean gap 2.22 %). Tuning used A-n32-k5 only; report this.
Raw data: `results/param_ga.csv`, figure: `figures/param_ga.png`.

Other observations:
1. **Feasibility is the bottleneck on A-n45-k6** (slack only 7 demand units): only 1 of
   2,000 random giant tours can be split into ≤ K = 6 routes (A-n32-k5: 2000/2000,
   A-n60-k9: 812/2000, A-n80-k10: 527/2000). This is the Bin Packing effect of Task 1.3 in real data.
2. **No local search** (memetic GA = optional bonus, not implemented): a pure GA is expected
   to stay behind TS.

**Tabu tenure sensitivity** (`python param_study.py tenure`; A-n80-k10, 10 s, seeds 0–4;
TS parameters were fixed a priori, this is a sensitivity analysis, not tuning):
tenure 0 (no tabu list) 4.08 %, 1–3: 4.08 %, 5–15: 0.99 %, 15–30: 0.65 %, 30–60: 0.93 % mean gap.
Raw data: `results/param_tenure.csv`, figure: `figures/param_tenure.png`.

**Complexity study (final run, `results/complexity.csv`)** – slopes: GA child 1.97,
Split with K 2.02, Split unlimited 1.09, TS iteration 2.11, delta move 0.44, full move 0.96.

## 5. Order of execution (Phase 3)

```
python -m unittest discover -s tests          # correctness first
python param_study.py ga                      # then fix GA_PARAMS
python param_study.py tenure
python complexity.py
python run_experiments.py                     # ~30 min
python summarize.py && python make_plots.py
```

## 6. Status after the main run

* 168 rows in `results/runs.csv`; `verify_results.py` re-validated all 167 feasible
  solutions; the only infeasible row is CW on A-n45-k6 (7 routes > K = 6), excluded.
* **Bug found afterwards (fixed in `src/tabu.py`, regression test `test_no_fake_improvements`):**
  with float distances (tiny, MediDrone) the summed deltas drift by ~1e-9 after ~150,000
  iterations, and TS recorded an equal-cost solution as a new "improvement". Reported costs
  were NOT affected (they were recomputed exactly and checked), but TS time-to-best and
  convergence curves on the tiny and MediDrone instances were. Integer-distance benchmarks
  have zero drift. Resolution: only the 40 affected TS runs (tiny, MediDrone) were rerun with the fixed
  code `3480422803f20397`; see `results/CODE_VERSIONS.md` for the scope proof and the archive.
* **GA tuning did not transfer:** the setting chosen on A-n32-k5 (random start) is worse than
  Clarke–Wright on A-n60-k9, A-n80-k10 and MediDrone. Report this honestly (tuning on the
  smallest instance only); a CW-seeded GA contains the CW giant tour, whose Split cost is at most the CW
  cost whenever CW uses ≤ K routes, so its result cannot be worse than CW on those instances.
