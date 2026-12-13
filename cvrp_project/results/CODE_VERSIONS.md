# Code versions of the reported results

A code version is the first 16 hex digits of the SHA-256 of all files `src/*.py` plus
`experiment_config.py` (function `code_version()` in `run_experiments.py`). Every row of
`results/runs.csv` carries it in the column `code_version`.

| Version | What changed | Rows in `results/runs.csv` produced by it |
|---|---|---|
| `ac2f5cfbd192c9f7` | first experiment version | CW (all instances); GA (all instances); TS on A-n32-k5, A-n45-k6, A-n60-k9, A-n80-k10 |
| `3480422803f20397` | Tabu Search fix: a possible new best is re-evaluated exactly before it is recorded (see diff) | TS on tiny-n7, tiny-n8, tiny-n9; all MediDrone rows (CW, GA, TS; seed 16300, see below) |

## The fix and why only these rows were rerun

* Bug: with **float** distances, the incrementally summed deltas drifted by about 1e-9 after about
  150,000 iterations. The old TS then recorded an equal-cost solution as a new "improvement".
  Final costs were always correct: they were recomputed exactly and validated by the checker.
  Only `time_to_best_s` and the convergence files were wrong. Example: tiny-n9, TS, mean
  time-to-best 3.2 s instead of 0.0 s.
* Diff: `archive/tabu_fix_ac2f5cfb_to_34804228.diff`. The old file is
  `archive/code_ac2f5cfbd192c9f7/tabu.py`; together with the current other files it reproduces
  hash `ac2f5cfbd192c9f7` exactly.
* Scope argument: CVRPLIB (EUC_2D) distances are Python integers, so every delta and the
  tracked cost are exact. The re-evaluation therefore changes nothing and the search
  trajectory is identical. GA and CW do not use the changed code.
* Empirical check (`python check_tabu_fix_scope.py` → `archive/tabu_fix_scope_check.csv`):
  old and new TS with the same seed and the same fixed number of iterations give **identical**
  improvement sequences and best routes on all four benchmarks (2 seeds each). On tiny-n9 they
  differ (old: 2–3 recorded "improvements", new: 1).
* Therefore only the 40 TS runs on float-distance instances (tiny ×3, MediDrone) were rerun
  with `3480422803f20397`. For MediDrone the rerun gives the same final cost for every seed
  as before; time-to-best changed by +0.1 to +2.6 s per run.

## Archive (old results, not used in the tables)

* `archive/runs_ac2f5cfbd192c9f7.csv`: the complete original `runs.csv` (168 rows)
* `archive/summary_ac2f5cfbd192c9f7.md`, `archive/hardware_ac2f5cfbd192c9f7.txt`
* `archive/convergence_ac2f5cfbd192c9f7/`: the 40 replaced convergence files

## Other result files

* `param_tenure.csv`, `complexity.csv`: produced with `ac2f5cfbd192c9f7` before the fix.
  Both are unaffected: the tenure study ran on A-n80-k10 and the complexity study on
  synthetic EUC_2D instances, both with integer distances.
* `param_ga.csv`: produced with the same `src/` code. Only `GA_PARAMS` in `experiment_config.py`
  still had its pre-tuning value; the study does not use it, because it passes every configuration
  explicitly. GA is not affected by the fix.
* `phase2_validation.csv`, `phase2_benchmark_check.csv`: Phase 2 validation runs, made with
  earlier development versions. They are not final results.
* Smoke-test results (`results/quick/`, `figures/quick/`) are NOT part of the submission.

## Team seed change (fourth member)

The team originally had three members (seed 5774 + 5090 + 4419 = 15283). After Barış Sevinç
(…1017) joined, the seed became 5774 + 5090 + 4419 + 1017 = **16300**. The MediDrone instance was
regenerated with seed 16300 and all 21 MediDrone runs (CW + 10 GA + 10 TS, same protocol and
budget) were run with code version `3480422803f20397`. Benchmark and tiny instances do not depend
on the team seed and were not rerun.

The seed-15283 instance, its 21 runs, convergence files, figures and summary are archived in
`archive/medidrone_seed15283/` and are not used in the report.
