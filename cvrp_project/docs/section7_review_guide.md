# Section 7 compliance and code-review guide (team-internal)

## 1. What Section 7 says, and where we stand

| Rule | Status / action |
|---|---|
| No VRP / metaheuristic solver libraries (OR-Tools, VROOM, HGS-CVRP, PyVRP, jMetal) | ✔ only the Python standard library and matplotlib (plots) |
| ILP solver only for tiny ground truth | ✔ no ILP solver; tiny optima come from our own DP (`src/exact.py`) |
| Published pseudocode allowed as a starting point, own implementation required | ⚠ the code was written **with AI assistance**. This must be declared in Appendix B, and every module must be reviewed and understood by the team (Section 2 below) |
| AI tools allowed for explaining, debugging and writing; Appendix B with tools, parts, 2–3 example prompts | ✏ draft below. Fill in the real prompts you used |
| Every member must be able to explain any part of the code and report | ✏ review plan below; untested understanding = lost credit |
| Cite all sources | ✏ references at the end; also in `docs/theory.md` |
| Mark own vs. adapted code | ✔ every `src/*.py` header names the published source of the method and the AI assistance |
| Use our own team instance | ✅ MediDrone seed 16300 (4 members) |

> Important: the course allows AI for *explaining, debugging and improving writing*.
> Generating the implementation is a grey zone. The honest and safe route is: (a) declare it
> precisely in Appendix B, (b) every member re-derives and can modify the code of every
> module, and (c) optionally the team re-implements parts itself (Section 3). Ask the
> instructor if unsure. Do **not** describe AI-written code as written without help.

## 2. Review plan (4 members)

Each member is the *owner* of one block and presents it to the others; everyone must be able to
answer the questions for **all** blocks (questions go to individual members).

| Block | Files | Suggested owner |
|---|---|---|
| A. Theory, data, checker, exact DP | `docs/theory.md`, `src/instance.py`, `src/generator.py`, `src/checker.py`, `src/exact.py` | member 1 |
| B. Clarke–Wright, Split, GA | `src/clarke_wright.py`, `src/split.py`, `src/ga.py` | member 2 |
| C. Tabu Search | `src/tabu.py`, `src/solution.py` | member 3 |
| D. Experiments, complexity, MediDrone analysis | `run_experiments.py`, `complexity.py`, `param_study.py`, `summarize.py`, `make_plots.py` | member 4 |

How to review a file:
1. Read the docstring, then the code line by line. Write down every line you cannot explain.
2. Run the matching tests (`python -m unittest tests.test_phase2 -v`). Then deliberately break
   one line (e.g. change `>` to `>=` in a capacity check) and see which test fails. Undo it.
3. Hand-simulate on a 4–5 customer example (paper and pencil).
4. Answer the questions below without looking at the code.

### Oral-defense question bank

**Theory / data**
* Why is the certificate of CVRP-DEC polynomial, and what does the verifier check, in which time?
* In HC ≤ₚ TSP, why weights 1 and 2 instead of 1 and ∞? (metric, needed for the CVRP definition)
* In TSP ≤ₚ CVRP, why does `q_i = 1, Q = n, K = 1` make the capacity irrelevant?
* Why is "can we serve everyone with K vehicles" NP-complete? Which reduction?
* Prove the Bosphorus penalty keeps the triangle inequality. Why do we NOT round MediDrone distances?
* Why must benchmark distances be rounded to integers (gaps vs BKS)?
* How does `exact.py` work, and why is it only usable for n ≤ ~12? (`O(2ⁿn²)` and `O(K·3ⁿ)`)
* Why does the checker recompute distances from coordinates instead of using `inst.dist`?

**Clarke–Wright / Split / GA**
* Saving formula and its meaning; why can routes be reversed? Complexity `O(n² log n)`, which part dominates?
* Why can CW return more than K routes, and what do we do then? (A-n45-k6: 7 > 6)
* Split: describe nodes, arcs and arc costs of the DAG; write the recurrence.
* Why is the inner loop `O(L)` and not `O(n)`? How is `cost(i, j)` updated in `O(1)`?
* Why is the unlimited split optimum also optimal for "≤ K" when it uses ≤ K routes?
* Why does our GA child cost grow like n² in the measurements, not n·L?
* OX: do an example by hand. Why does it always produce a permutation?
* What is the penalty `PEN`, and why does it make every feasible chromosome better than every infeasible one?
* Elitism and diversity: how exactly are they implemented?
* Why is our GA weaker than TS? (feasibility on tight instances, no local search)

**Tabu Search / experiments**
* Write the delta formula of relocate and swap. Why are they O(1)? What would full re-evaluation cost?
* What exactly is stored in the tabu list? How long? What is the aspiration criterion?
* Why do we allow capacity violations with λ? How is λ adapted? Why can K never be violated?
* Why do moves inside one route need 2-opt, given that relocate only moves between routes?
* What does the test `delta_drift < 1e-6` prove?
* How are budgets made fair? Why 10 seeds? Why are infeasible CW results not given a gap?
* What does a log–log slope of 2 mean? Why is the measured "O(1)" delta slope not exactly 0?

## 3. Optional: replacing modules with the team's own implementation

The tests are written against the *interfaces*, not the implementation, so a member can
re-implement a module from the pseudocode in `docs/algorithms.md` and check it:

| Module | Interface to keep | Tests that must pass |
|---|---|---|
| `src/clarke_wright.py` | `clarke_wright(inst) -> list of routes` | `TestClarkeWright` |
| `src/split.py` | `split(inst, tour) -> (cost, routes, feasible)` | `TestSplit` (vs. brute force) |
| `src/ga.py` | `genetic_algorithm(inst, time_limit, seed, ...) -> dict` | `TestGA`, `TestTinyOptimum` |
| `src/tabu.py` | `tabu_search(inst, time_limit, seed, ...) -> dict` | `TestTabu`, `TestTinyOptimum` |

Suggested workflow: copy the file to `*_ours.py`, write your version, temporarily import it in
the test, and run `python -m unittest discover -s tests -v`. If the team switches to its own version,
rerun all experiments (results must come from the submitted code).

## 4. Appendix B – draft (fill in the brackets, keep it truthful)

> **AI-tool usage statement.** We used Claude (Anthropic) via Claude Code during the
> project. It was used to (i) explain concepts (Split DP, delta evaluation, reductions),
> (ii) generate a first version of the Python code of [list modules], which every team
> member then reviewed, tested and [modified: …], (iii) debug [example: the 0/10 optimum
> comparison caused by rounding the optimum to 4 decimals in a CSV file], and (iv) improve the
> English of [sections]. All proofs were checked by [names]; all experimental numbers come
> from our own runs of the submitted code (raw CSV files included). Example prompts:
> 1. "[Explain why the Split procedure is a shortest path in a DAG and derive its complexity.]"
> 2. "[Why does our GA find almost no feasible solutions on A-n45-k6?]"
> 3. "[Check our proof that the Bosphorus penalty preserves the triangle inequality.]"

## 5. Sources to cite

* Clarke, G. & Wright, J. W. (1964). Scheduling of vehicles from a central depot to a number of delivery points. *Operations Research* 12(4).
* Prins, C. (2004). A simple and effective evolutionary algorithm for the vehicle routing problem. *Computers & Operations Research* 31(12).
* Glover, F. & Laguna, M. (1997). *Tabu Search*. Kluwer.
* Gendreau, M., Hertz, A. & Laporte, G. (1994). A tabu search heuristic for the vehicle routing problem. *Management Science* 40(10). (penalised capacity, adaptive λ)
* Held, M. & Karp, R. M. (1962). A dynamic programming approach to sequencing problems. *J. SIAM* 10(1).
* Karp, R. M. (1972). Reducibility among combinatorial problems.
* Garey, M. R. & Johnson, D. S. (1979). *Computers and Intractability*. Freeman.
* Toth, P. & Vigo, D. (eds.) (2014). *Vehicle Routing*, 2nd ed. SIAM.
* Augerat, P. et al. (1995), set A instances, obtained from CVRPLIB.
* Davis, L. (1985). Applying adaptive algorithms to epistatic domains. *IJCAI* (Order Crossover).
