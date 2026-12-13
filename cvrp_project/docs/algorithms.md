# Algorithms (Tasks 3–5): design notes and pseudocode

Draft for the "Methodology" section of the report. Code: `src/clarke_wright.py`,
`src/split.py`, `src/ga.py`, `src/tabu.py`.

## How the fleet limit K is handled

| Component | Respects `K`? | Mechanism |
|---|---|---|
| Clarke–Wright | **not guaranteed** | greedy merging stops when no capacity-feasible merge is left; the result may have more than `K` routes. The checker reports this. |
| Split (GA decoder) | yes, if possible | if the unlimited-fleet optimum already uses `≤ K` routes it is returned; otherwise a fleet-indexed DP finds the best split with `≤ K` routes |
| GA | yes (reported solutions) | a giant tour that cannot be split into `≤ K` routes gets fitness `cost + PEN·(routes − K)`; only feasible individuals can become "best" |
| Tabu Search | yes, always | the solution has exactly `K` route slots (empty slots allowed); if CW returns more than `K` routes, the smallest routes are dissolved first (customers are inserted cheaply, possibly overloading routes) and the capacity penalty restores feasibility |

## 1. Clarke–Wright savings — O(n² log n)

```
routes ← { (i) : i = 1..n }                       # 0 → i → 0
S ← [ (d(0,i) + d(0,j) − d(i,j), i, j) : 1 ≤ i < j ≤ n ]
sort S by decreasing saving
for (s, i, j) in S:
    if s ≤ 0: stop
    R_i, R_j ← routes containing i, j
    if R_i = R_j or load(R_i) + load(R_j) > Q: continue
    if i is not an end of R_i or j is not an end of R_j: continue
    orient R_i so that it ends with i, R_j so that it starts with j
    replace R_i, R_j by R_i ⊕ R_j
return routes
```
`O(n²)` savings, sorting `O(n² log n)`, at most `n−1` merges with `O(n)` relabelling each: `O(n²)`.

## 2. Split (giant tour → routes)

DAG with nodes `0..n`; arc `(i, j)` (`i < j`) if `Σ_{k=i+1..j} q_{t_k} ≤ Q`, with cost
`d(0,t_{i+1}) + Σ_{k=i+1}^{j−1} d(t_k,t_{k+1}) + d(t_j,0)`. A path `0 → n` is a split; the shortest
path is the optimal split for this giant tour.

```
V[0] ← 0; V[j] ← ∞ for j ≥ 1
for i = 0..n−1:
    load ← 0; cost ← 0
    for j = i+1..n:
        load ← load + q[t_j];  if load > Q: break
        cost ← (j = i+1) ? d(0,t_j) + d(t_j,0)
                         : cost − d(t_{j−1},0) + d(t_{j−1},t_j) + d(t_j,0)
        if V[i] + cost < V[j]: V[j] ← V[i] + cost; pred[j] ← i
```
Fleet-limited version: `V_k[j] = min_i V_{k−1}[i] + cost(i, j)`, `k = 1..K`; answer `min_{k≤K} V_k[n]`.

Complexity: at most `n(n+1)/2` arcs, each updated in `O(1)` → `O(n²)`. If a route holds at most
`L` customers (e.g. `L ≤ ⌊Q / min q_i⌋`), the inner loop stops after `L` steps → `O(nL)`;
the limited version costs `O(K·n·L)`.

## 3. Genetic Algorithm (steady state)

```
P ← { CW giant tour } ∪ random permutations      # distinct costs only
while time left:
    p1, p2 ← binary tournament, binary tournament
    c ← OX(p1, p2) with prob. pc, else copy of p1
    with prob. pm: invert a random segment of c
    (cost, routes) ← Split(c)
    if cost of c already in P: reject c            # diversity
    else replace a random member of the worse half of P by c   # elitism
    update best feasible solution
```
Parameters (defaults, to be tuned in Phase 3): population 30, `pc = 0.9`, `pm = 0.2`.

## 4. Tabu Search

```
s ← CW solution fitted to K slots;  λ ← λ0
while time left:
    evaluate ALL relocate, swap and 2-opt moves with O(1) deltas
    choose the move with the smallest Δdist + λ·Δoverload that is
        not tabu, or tabu but leads to a new best feasible solution (aspiration)
    apply it; make its attributes tabu for a tenure drawn from [5, 15]
    λ ← λ·1.2 if s is infeasible else λ / 1.2      (bounded to [0.1, 10⁴])
    if s feasible and better than best: best ← s
```
Delta for relocate of `u` (between `a`, `b`) into route `t` between `c` and `e`:
`Δ = [d(a,b) − d(a,u) − d(u,b)] + [d(c,u) + d(u,e) − d(c,e)]` — four lookups, `O(1)`;
a full re-evaluation would cost `O(n)`. The new loads are `load_r − q_u`, `load_t + q_u`, also
`O(1)` because route loads are stored. Correctness is tested: after hundreds of moves the
incrementally maintained cost equals a full re-evaluation (`delta_drift < 1e-6`).

Tabu attributes: `(u, r)` = "customer `u` may not re-enter route `r`" (relocate/swap); for 2-opt
the two removed arcs may not be re-added.
