# CMP3005 Term Project: Capacitated Routing with GA and Tabu Search

Team: Arif Yalçınkaya, Arda Serim, Ali Cemil Özdemir, Barış Sevinç. MediDrone seed 16300 = 5774 + 5090 + 4419 + 1017.

Python 3 (tested with 3.13). Only extra dependency: matplotlib (plots).

```
pip install -r requirements.txt
```

## Reproduce everything (order matters)

| Step | Command | Time* | Output |
|---|---|---|---|
| 1. Tests | `python -m unittest discover -s tests -v` | ~10 s | 16 tests |
| 2. Instances, tiny optima | `python make_data.py` | ~2 s | `data/medidrone.vrp`, `data/tiny_n*.vrp`, `results/tiny_optima.csv`, `results/instances_summary.csv`, `figures/medidrone_instance.png` |
| 3. GA tuning (A-n32-k5) | `python param_study.py ga` | ~5 min | `results/param_ga.csv`, `figures/param_ga.png` |
| 4. Tabu tenure sensitivity (A-n80-k10) | `python param_study.py tenure` | ~1.5 min | `results/param_tenure.csv`, `figures/param_tenure.png` |
| 5. Complexity (Task 6) | `python complexity.py` | ~40 s | `results/complexity.csv`, `figures/complexity_loglog.png` |
| 6. Main experiments | `python run_experiments.py` | ~50 min | `results/runs.csv`, `results/convergence/`, `results/hardware.txt` |
| 7. Tables | `python summarize.py` | s | `results/summary.md`, `results/summary.csv` |
| 8. Figures | `python make_plots.py` | s | `figures/convergence_A-n45-k6.png`, `figures/gap_boxplot.png`, `figures/routes_*.png` |
| 9. Final re-validation | `python verify_results.py` | ~2 s | re-checks every stored solution |

*Time measured on 4 cores (Intel Xeon 2.30 GHz) with 3 worker processes.

`data/A-n32-k5.vrp`, `A-n45-k6.vrp`, `A-n60-k9.vrp` and `A-n80-k10.vrp` come from CVRPLIB
(Augerat set A); their BKS values (784, 944, 1354, 1763) are read from the files.

Protocol: 10 seeds (0–9) per instance and algorithm; GA and TS get the same wall-clock budget
(5 s tiny, 30 s for n ≤ 50, 60 s otherwise); all settings are in `experiment_config.py`.
`run_experiments.py` skips runs that are already in `results/runs.csv`; delete that file to
rerun everything.

**Code versions:** every row of `results/runs.csv` records the code version that produced it.
Two versions occur; see `results/CODE_VERSIONS.md`, which explains which runs were repeated
after a Tabu Search fix and why only those.

## Layout

| Path | Content |
|---|---|
| `src/instance.py` | instance class, CVRPLIB parser/writer, distances (EUC_2D rounded; MediDrone = Euclidean + 150 Bosphorus penalty) |
| `src/generator.py` | MediDrone, tiny and synthetic scaling instance generators |
| `src/solution.py` | solution representation and cost evaluation |
| `src/checker.py` | independent feasibility checker (recomputes distances from coordinates) |
| `src/exact.py` | exact DP (Held–Karp + set partitioning) for tiny instances |
| `src/clarke_wright.py` | Clarke–Wright savings |
| `src/split.py` | Split DP (unlimited and fleet-limited) |
| `src/ga.py` | Genetic Algorithm (giant tour + Split, OX, inversion, steady state) |
| `src/tabu.py` | Tabu Search (relocate, swap, 2-opt, O(1) deltas, adaptive capacity penalty) |
| `src/plotting.py` | all plots |
| `team_config.py`, `experiment_config.py` | team seed; experiment settings |
| `make_data.py` … `verify_results.py` | scripts (table above) |
| `validate_phase2.py` | development validation (Phase 2), not part of the final results |
| `check_tabu_fix_scope.py` | proves which runs were affected by the TS fix |
| `tests/` | unit tests |
| `docs/theory.md` | Task 1: NP membership, reductions, Bin Packing, metric proof |
| `docs/algorithms.md` | pseudocode, Split DP, delta formulas, handling of K |
| `docs/experiment_plan.md` | protocol, complexity predictions, tuning and observations |
| `docs/section7_review_guide.md` | review plan, oral-defense questions, Appendix B draft, sources |
| `results/`, `figures/` | final results and figures (`results/archive/`: superseded results, kept for traceability) |
