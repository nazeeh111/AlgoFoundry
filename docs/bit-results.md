# Fractional bits for a noise-limited difference formula

The [test](bit-plan.md) asks how many binary fractional places are
necessary and sufficient to get within one percent of the real optimum.
All 20 grids have exact answers. At order eight, using 16 samples, the
least denominator is $2^{13}$ among powers of two. The following row
achieves it.

$$
 \frac1{8192}(164,-661,754,2,-44,-593,2,374,380,9,-618,-26,12,733,-650,162).
$$

It differentiates through degree eight exactly at unit spacing.
The absolute sum is $5184/8192=81/128$, compared with the real
minimum $22/35$. The relative excess is $19/2816$, about 0.675%.
Every binary formula with at most 12 fractional places fails at
least one condition. By comparison, the optimal row with one
fractional bit on this same grid has absolute sum 61. The
[complete fixed-gain search](../results/guard-panel/stencil-08-15-2.json)
attains numerator norm 122 at gain two.

This example can be checked with a short dual polynomial. Put
$t=(i-7)(i-8)$. Then
$$
  g(i)=1+\frac{t(t-30)(t-56)(11t-262)}{705600}.
$$
On the first eight nodes its values are $1,-1,1,4/7,-184/245,-1,
-1/35,1$. Reflection gives the other eight. The absolute maximum is
one. Its leading coefficient certifies the stated real minimum since
$8!\,11/705600=22/35$ and interpolation on nodes
$0,1,2,5,7,10,13,14,15$ attains it. The integer numerator factors as
$(1-z)^8 Q(z)$ with coefficients of Q in ascending order
$164,651,1370,1918,1916,1365,646,162$. They sum to 8192.

The spacing factor $h^{-k}$ cancels in these comparisons. A common
power-of-two denominator can be useful for an integer implementation.
The bit count excludes integer bits, accumulation, final rounding and
step-size scaling. We optimize the maximum error due to bounded input
errors subject to polynomial exactness. A formula with a small value
can have undesirable bias or frequency response on other signals.
No hardware speedup is claimed.

## Complete table

Width n means nodes 0 through n. The numerator column is the absolute
sum of a witness before division by $2^a$. The last column is the number
of integer coordinate tuples tested **at one bit less** by the separate
rectangular verifier. Zero means one coordinate interval is already empty.

| Order | Width | Least a | Numerator | Excess | Tuples at a−1 |
|---:|---:|---:|---:|---:|---:|
| 5 | 9 | 10 | 1,092 | 0.7754% | 0 |
| 5 | 10 | 10 | 662 | 0.5642% | 7,392 |
| 5 | 11 | 12 | 1,588 | 0.7523% | 36,450 |
| 5 | 12 | 12 | 1,034 | 0.9766% | 1,987,200 |
| 8 | 12 | 11 | 8,344 | 0.5604% | 36 |
| 8 | 13 | 11 | 4,218 | 0.7399% | 1,440 |
| 8 | 14 | 12 | 4,524 | 0.5291% | 0 |
| 8 | 15 | 13 | 5,184 | 0.6747% | 267,690,192 |
| 11 | 15 | 8 | 5,632 | 0.3587% | 24 |
| 11 | 16 | 12 | 33,898 | 0.7498% | 120 |
| 11 | 17 | 14 | 65,862 | 0.9280% | 0 |
| 11 | 18 | 12 | 8,496 | 0.6687% | 49,504 |
| 14 | 18 | 11 | 219,792 | 0.9468% | 315 |
| 14 | 19 | 10 | 45,982 | 0.5737% | 192 |
| 14 | 20 | 14 | 275,984 | 0.9679% | 15,288 |
| 14 | 21 | 14 | 132,602 | 0.7475% | 5,549,544 |
| 17 | 21 | 12 | 2,450,612 | 0.4014% | 0 |
| 17 | 22 | 12 | 908,888 | 0.9232% | 3,960 |
| 17 | 23 | 12 | 371,556 | 0.9855% | 0 |
| 17 | 24 | 15 | 1,124,494 | 0.9094% | 1,028,160 |

[All witnesses](../results/bits/) · [Solver](../algofoundry/bit_budget.py) ·
[Real-valued certificates](../results/real-stencils.json) ·
[Brute-force checks](../results/bit-brute.json) ·
[Scaling theorem](bit-law.md)

## From a discrete minimax problem to one small polytope

Use normalized weights x, on $0,\ldots,n$, with
$\sum_i x_i\binom ij=(-1)^k\mathbf1_{j=k}$ for $0\le j\le k$.
The optimal real norm R has two rational witnesses. Interpolation on
a set B of k+1 nodes gives
$$
  x_i=\frac{(-1)^k k!}{\prod_{j\in B,\ j\ne i}(i-j)}\quad(i\in B).
$$
A dual polynomial g of degree at most k satisfies $|g(i)|\le1$
and $g(i)=\operatorname{sign}x_i$ on B. Then the sum against g is
the same for every admissible formula, equals R on this one and
is at most the norm on any other. The [rational checks](../verification/stencil.py)
verify the moment equations, vanishing higher differences of g
and equality of primal and dual objectives.

Let $L=101R/100$. The set of real formulas of norm at most L is a
bounded s-dimensional polytope, $s=n-k$, independent of the number of
bits. For $s>0$ a point in the interior of the norm ball is never a
vertex. A vertex on the boundary has at most k+2 nonzeros. Otherwise
the moment equations and fixed signed sum allow a nonzero
two-sided perturbation on its support. A vertex cannot have fewer
than k+1 nonzeros since a monic degree-k polynomial can vanish on any
k nodes. It therefore belongs to a line on a k+2 element support.

## Find all lines without scanning every basis

On k+2 nodes U the unique one-dimensional family is
$$
 x_i(t)=\frac{(-1)^k k!(i-t)}{\prod_{j\in U,\ j\ne i}(i-j)}.
$$
Apply leading-coefficient interpolation to $(z-t)f(z)$ for any
polynomial f of degree at most k. The norm is a positive weighted
sum of $|i-t|$. If its sublevel interval is nonempty, it contains a
node i, because a weighted median can be chosen at a node. At that
crossing it is the interpolation row on $U\setminus\{i\}$. Hence
we only need k+1 node sets within budget and their one-node additions.

These qualifying interpolation sets are connected by single exchanges.
Split x into positive and negative variables and minimize their total
sum under the k+1 linear constraints. Every feasible basic solution
uses exactly k+1 columns, with distinct nodes. Opposite signs of a
node are dependent. Fewer distinct nodes cannot represent the
functional. Every such solution is nondegenerate. If its dual
interpolant violates a bound, one signed column has negative reduced
cost. Increasing that variable until a basic variable first vanishes
strictly decreases the norm. Boundedness of the sublevel and
nondegeneracy give a finite positive step and one leaving variable.
Thus every qualifying basis reaches an optimum by single exchanges
within budget. Optimal vertices are connected along the optimal
face, where adjacent bases also differ by single exchanges. The
two signs of a single node cannot yield distinct feasible rows on
the same set. A breadth-first search from the certified real
optimum therefore suffices.

The solver visited 2,397 supports in total, kept 39, considered 187
lines and stored 374 endpoints. Each recorded point consists of a
positive denominator, s integral chart entries and the unnormalized
signal. The verifier enumerates **all 999,882** k+1 node sets and
checks the sublevel sets independently. It also checks feasibility
and strictly positive outward derivatives at both recorded endpoints
of each qualifying line. The endpoint counts here are specific to
these grids. Coincident endpoints are possible in general.

## Exact slicing at many bit depths

An integer numerator vector with gain C has a unique representation
$$
  P(z)=(1-z)^k\left(C+(1-z)\sum_{j=0}^{s-1}v_j(1+z)^j\right),
  \qquad v_j\in\mathbb Z.
$$
Polynomial division by the unit-leading factors and translation by
one preserve integrality. Consequently at bit depth a we need a
point with all normalized chart coordinates on $2^{-a}\mathbb Z$.
The smallest and largest entries at the current vertices bound each
coordinate. Intersect the shortest nonempty range of integers with
the polytope and recurse. If any interval contains no integer, the
branch is impossible. On the final axis any integer inside the
projected interval is attainable by convexity.

To justify the section update, minimize unnecessary pairings without
depending on a numerical hull library. With j chart coordinates fixed,
any new vertex in a slice is an old vertex or lies on a crossing edge.
Indeed the minimal containing face has at most one direction once its
intersection with the slicing plane is a point. In dimension at least
two, each edge lies in a boundary face of the absolute-sum ball.
Its endpoints have compatible signs. At an interior point of the edge
with q nonzeros, the k+1 moment constraints, j fixed coordinates and
one signed sum permit at least $q-k-j-2$ perturbation dimensions.
An interior point of an edge permits only one. Thus both supports
together have size at most $k+j+3$. This proves the filter in the
[solver](../algofoundry/bit_budget.py). Including additional compatible
pairs is harmless because the new points are convex combinations
and the list contains all vertices.

There is a subtle exception to the boundary argument. A section may
already have affine dimension one even though several chart entries
are free. If it meets the strict interior of the norm ball its
dimension equals the number of free entries because the chart is
invertible. With more than one free entry and dimension one, the
entire section must lie on the boundary, so the filter still holds.
When one free entry remains we use the projection directly.

Across the 20 instances, the solver formed 747 nonterminal sections,
tested 70,423 pairs and interpolated 8,368 of them. It assembled 20
complete successful numerators. The [solver clocks](../results/bit-cost/)
sum to 0.256 CPU seconds on this host. The independent [checker](../verification/bits.py)
and [native rectangle census](../verification/bit_brute.cpp) deliberately
avoid these sections. They tested 276,369,817 integer tuples at one bit
below the respective thresholds, finding zero valid rows. Checking this
and the full real-support collection used about 3.49 CPU seconds
[including child processes](../results/bit-brute-cost.json). These
are different workloads. Monotonicity rules out every smaller
denominator since any witness could be doubled.

The domain is finite and important for cost. The support census can
involve $\binom{n+1}{k+1}$ sets. The slice update can inspect quadratically
many vertex pairs at each node. No claim of polynomial worst-case
complexity follows. This is a researcher-developed solver in response
to an unsuccessful learned transfer experiment.
