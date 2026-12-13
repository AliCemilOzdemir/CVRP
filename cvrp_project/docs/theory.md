# Theoretical Foundations (Task 1)

Draft text for the report (Section "Complexity"). The team must be able to explain
every step orally.

**Notation.** `V = {0, 1, …, n}`, depot `0`, customers `1..n`, distance `d`,
demands `q_i ∈ ℤ⁺` with `q_i ≤ Q`, capacity `Q`, fleet size `K`, cost bound `B`.

**CVRP-DEC.** Given `(G, d, q, Q, K, B)`: is there a feasible solution (at most `K`
routes, each starting and ending at 0, every customer visited exactly once,
load of every route `≤ Q`) with total distance `≤ B`?

---

## 1. CVRP-DEC is in NP

**Certificate.** A list of at most `K` routes, each a sequence of customer
indices (the depot at both ends is implicit). Size `O(n + K)` numbers. We can
assume `K ≤ n` (more than `n` routes are never needed, so a larger `K` can be replaced by `n`),
so the certificate has size `O(n)`, which is polynomial in the input size.

**Verifier** (implemented in `src/checker.py`):

1. Check that the number of routes is `≤ K`.  `O(1)`
2. Use a boolean array `seen[1..n]`; scan all routes, reject an invalid index or an
   index already seen; at the end, reject if some customer was not seen.  `O(n)`
3. For each route, add up the demands and compare with `Q`.  `O(n)` in total.
4. Add up `d(0, first) + Σ d(consecutive) + d(last, 0)` over all routes and compare
   with `B`.  `O(n + K) = O(n)` additions.

Total: **`O(n)` time** (each arithmetic operation is on numbers of the input, i.e.
polynomial in their bit length). The verifier accepts exactly when the certificate
is a feasible solution of cost `≤ B`, so CVRP-DEC ∈ NP.

---

## 2. Reduction chain: Hamiltonian Cycle ≤ₚ TSP ≤ₚ CVRP

### Step A: HAM-CYCLE ≤ₚ TSP-DEC

*HAM-CYCLE:* given an undirected graph `H = (U, F)` with `m = |U| ≥ 3` vertices, does
`H` contain a cycle that visits every vertex exactly once?
*TSP-DEC:* given a complete graph with weights `w` and a bound `B`, is there a tour
through all vertices of total weight `≤ B`?

**Construction.** Complete graph on `U` with

```
w(u, v) = 1   if {u, v} ∈ F
w(u, v) = 2   otherwise,          B = m.
```

It has `m(m−1)/2` edges, each computed in `O(1)` (adjacency-matrix lookup), so the construction
takes `O(m²)` time: polynomial.
These weights also satisfy the triangle inequality (`w(u,v) ≤ 2 ≤ w(u,x) + w(x,v)`),
so the TSP instance is **metric**, as the CVRP definition requires later.

**(⇒)** If `H` has a Hamiltonian cycle, the same cycle is a tour that uses `m` edges of
`F`, each of weight 1: total weight `m = B`. YES.

**(⇐)** If there is a tour of weight `≤ m`: a tour has exactly `m` edges and each
weight is `≥ 1`, so every edge must have weight exactly 1, i.e. belong to `F`.
Hence the tour is a Hamiltonian cycle of `H`. YES.

### Step B: TSP-DEC ≤ₚ CVRP-DEC

Given a metric TSP instance on cities `c₀, c₁, …, cₙ` with weights `w` and bound `B`:

```
depot      = c₀,      customers = c₁, …, cₙ,      d = w
q_i = 1  for every customer,      Q = n,      K = 1,      same bound B.
```

Copying the matrix takes `O(n²)` time: polynomial. The conditions `q_i ≤ Q` and
"`d` metric" hold.

**(⇒)** A TSP tour of weight `≤ B` can be rotated to start at `c₀`:
`c₀ → c_{π(1)} → … → c_{π(n)} → c₀`. This is one route that visits every customer
exactly once with load `n ≤ Q`, and uses `1 ≤ K` vehicle. Same cost `≤ B`. YES.

**(⇐)** With `K = 1`, a feasible CVRP solution is a single route that starts at the depot,
visits every customer exactly once and returns; this is a Hamiltonian tour of all
cities with the same cost `≤ B`. YES.

The intuition: with unit demands, `Q = n` and one vehicle, the capacity constraint
can never bind, so the CVRP "is really" a TSP.

### Composition of reductions

Let `f` (A → B) run in time `p(|x|)` and `g` (B → C) in time `r(|y|)`, with
polynomials `p, r`. A machine that runs in time `p(|x|)` can write at most `p(|x|)`
symbols, so `|f(x)| ≤ p(|x|)` and computing `g(f(x))` takes
`p(|x|) + r(p(|x|))` time, again a polynomial. Correctness follows from
`x ∈ A ⇔ f(x) ∈ B ⇔ g(f(x)) ∈ C`.
Hence HAM-CYCLE ≤ₚ CVRP-DEC. Since HAM-CYCLE is NP-complete (Karp, 1972), CVRP-DEC is
NP-hard; together with Section 1 it is **NP-complete**. Because Step A already produces
metric weights, this holds even for metric CVRP.

---

## 3. The hidden NP-complete subproblem: fleet feasibility

*FLEET-FEAS:* given demands `q₁..qₙ`, capacity `Q` and `K`, can all customers be served
with at most `K` routes of load `≤ Q` (distances ignored)?

*In NP:* the certificate is the assignment of customers to routes; check loads in `O(n)`.

*BIN-PACKING (decision):* items of sizes `s₁..sₙ ∈ ℤ⁺`, bin capacity `C`, number `k`: can
the items be packed into at most `k` bins? It is NP-complete (Garey & Johnson, 1979,
problem SR1).

**Reduction.** If some `s_i > C`, output a fixed NO instance (for example two customers with
`q₁ = q₂ = 1`, `Q = 1`, `K = 1`). Otherwise create one customer per item with `q_i = s_i`,
`Q = C`, `K = k`, and any metric distance (e.g. all points at distance 1). `O(n)` time.

**(⇒)** Every non-empty bin becomes one route (visit its items in any order). The number of routes is
`≤ k = K`, and each load equals the bin content, which is `≤ C = Q`.
**(⇐)** Every route becomes one bin with the same content; at most `K = k` bins, each with
content `≤ Q = C`.

So FLEET-FEAS is NP-complete. (With PARTITION one gets the same with `K = 2` and
`Q = Σs_i / 2`, so the problem is hard already for two vehicles.)

**Meaning for our metaheuristics.** Even *finding one feasible solution* with at most
`K` vehicles is NP-complete in general, so no polynomial algorithm is guaranteed to find one
(unless P = NP). A
metaheuristic that only moves between feasible solutions may therefore fail to find a
starting point, or may get stuck when capacity is tight (`Σq_i` close to `K·Q`).
This is why practical methods either (i) allow more routes / capacity violations with a
penalty and push the search back to feasibility, or (ii) rely on instances with some
slack. Our MediDrone instance uses `K = ⌈Σq_i/Q⌉ + 1`, which leaves at least one
vehicle of slack; the Augerat instances are tighter, so for those our methods must handle
the vehicle limit `K` explicitly.

---

## 4. The Bosphorus penalty keeps the distance metric

Let `e(i, j)` be the Euclidean distance and `s(i) ∈ {E, A}` the side of point `i`
(`E` if `x_i < 500`, `A` otherwise). Define

```
d(i, j) = e(i, j) + P · [s(i) ≠ s(j)],     P = 150.
```

*Non-negativity and symmetry:* `e` is non-negative and symmetric, the indicator is symmetric,
`P > 0`; `d(i, i) = 0`.

*Triangle inequality:* `d(i, k) ≤ d(i, j) + d(j, k)` for all `i, j, k`.
The Euclidean part satisfies `e(i, k) ≤ e(i, j) + e(j, k)`. For the penalty part we show

```
[s(i) ≠ s(k)]  ≤  [s(i) ≠ s(j)] + [s(j) ≠ s(k)].
```

If the left side is 0 this is trivial. If it is 1, then `i` and `k` are on different sides;
`j` lies on one of the two sides, so it differs from at least one of `i`, `k`, and the right
side is `≥ 1`. Multiplying by `P ≥ 0` and adding the two inequalities gives the claim. ∎

(The same argument works for any `P ≥ 0`; a *negative* penalty would break it.)

**Remark on rounding (important for our implementation).** CVRPLIB rounds the
Euclidean distance to the nearest integer. Rounded distances are *not* always metric:
for `a = (0,0)`, `b = (1,1)`, `c = (2,2)`: `nint(1.414) + nint(1.414) = 2 < 3 = nint(2.828)`.
(One can show the violation is at most 1.) Therefore:

* benchmark instances (Augerat A): rounded `EUC_2D` distances, exactly as CVRPLIB,
  so that our gaps to the BKS are correct;
* MediDrone and tiny instances: **unrounded** Euclidean distance + penalty, so the
  proof above applies exactly.

---

## References

* Karp, R. M. (1972). Reducibility among combinatorial problems.
* Garey, M. R. & Johnson, D. S. (1979). *Computers and Intractability*. Freeman.
* Toth, P. & Vigo, D. (eds.) (2014). *Vehicle Routing*, 2nd ed., SIAM.
* Held, M. & Karp, R. M. (1962). A dynamic programming approach to sequencing problems.
  (used for the exact solver of the tiny instances)
