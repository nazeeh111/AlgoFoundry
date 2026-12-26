# Which measurement should a verifier read next?

On 2,160 previously seen proposals, the best fixed order needs 5,479
scalar reads. A learned program needs **4,666**. The strongest simple
control here needs 4,674. These are training comparisons. All three
ask for the same three terminal prices. The program has a sharp
limitation. It can save reads only after the existing filter model has
already computed the forecasts. Its complexity can make a direct
calculation cheaper.

[Weights](../model/read-order.json) · [History](../results/read-order) ·
[Independent minima](../results/read-order-check.json) ·
[Locked transfer test](read-plan.md)

## A physical source of training data without final answers

For one candidate let $F(t)$ be the sum of weighted absolute filter
coefficients at a displacement $t$ in the last rounding direction.
The final integer formula has price $F(1)$. Let $\mu$ be the real
lower bound at this denominator and $B>0$ the allowed excess. Define
$f(t)=(F(t)-\mu)/B$, $K=\lfloor \mu+B\rfloor$ and
$A(u,r)=(f(u-r)+f(u+r))/2$. The following values already occur in
the final [split](../algofoundry/two_attempts.py).

| Stored index | Value |
|---|---|
| 0, 1, 2, 3 | $f(0), f(-1/2), f(1/2), f(3/4)$ |
| 4 through 9 | $A(0,r)-f(0)$ at $r=1/4,3/4,1,5/4,3/2,2$ |
| 10, 11 | $A(1/4,0.66), A(3/4,0.66)$ |

The increment at radius one includes the target in a symmetric
average. It need not reveal the price separately. This is a strong
observation interface. The experiment would mean something different
if a verifier had to purchase an original function evaluation to
obtain each value.

Let $u$ be the exact vector above, $X$ its integer readings and
$Q=10^7$. Require $|Qu_i-X_i|\le 10$ on all twelve coordinates.
An [independent check](../verification/dispatch.py) recomputes the
rational signal before rounding on all 3,975 distinct source paths.
The maximum discrepancy is one half tick. The ten-tick condition
is a contract, with verification on measured cases. It is not
a general error theorem for floating-point evaluation.

## Compile a verifiable decision from a few values

The [compiler](../algofoundry/readout.py) produces inequalities of
the form $a^\top u+c f(1)\ge0$ with $c\ne0$. A check fires when

$$
 a^\top X+10\|a\|_1+c Q\frac{K+[c<0]-\mu}{B}<0 .
$$

If $c>0$, even price $K$ is too small and the candidate fails.
If $c<0$, price $K+1$ is already too large and the candidate passes.
The strict comparison is crucial for the latter case. These are
integer tests after preprocessing the thresholds. Proofs that
disagree would violate the observation contract.

### How to find all useful linear tests on at most three values

Normalize $c$ to one of the two signs. On the finite set of sites
in these measurements, any convex function is affine plus a
nonnegative combination of the internal hinges $(t-z)_+$. Indeed
the coefficient at a site is the change in adjacent secant slopes.
Thus each test must annihilate the constant and linear functions
and be nonnegative on each hinge. The affine conditions have rank
two on any feasible sensor subset. Increments vanish on affine
inputs. If all other selected coordinates have the same center,
they cannot determine evaluation at the distinct center one on
all affine inputs.

For two selected coordinates the affine equations therefore fix
a point. Three give a line, clipped to an interval by the hinge
constraints. On a given observation the left side of the strict
test is piecewise affine along this interval. A minimum can be
sought at a finite endpoint or a coefficient zero, the latter
already covered by the smaller subsets. To see why an unbounded
ray needs no extra candidate, evaluate the same inequality on
one compatible true vector. Its target is fixed. The robust left
side is bounded below by $c Q((K+[c<0]-\mu)/B-f(1))$ regardless of
the coefficients. It cannot decrease indefinitely. There is no line
on which the observation functionals are all unchanged by a
nonzero relation. The outermost unique sample sites eliminate the
six increments and the two displaced averages, leaving four
independent point evaluations.

The resulting list contains ten two-value tests and 82 more with
three values. Nine of the ten prove failure. The only two-value
upper bound is $f(1)\le 2A(3/4,0.66)-f(1/2)$. For example, apply
convexity on $[0.09,1.41]$ at the two interior points $1/2$ and $1$
whose sum equals the sum of the endpoints. Adding the transformed
[full envelope](two-prices.md) and removing duplicates gives
[108 tests](../results/read-store/inequalities.json). The second
compiler obtains the sparse coefficients by signed determinants
on absolute-value bends. Both lists agree. There may be better
tests involving four or more noisy values. No optimality over
that larger family is claimed.

## What the program learns

At every step, read one previously unseen scalar and run the proofs
that just became available. Stop on the first proof. If all
twelve values fail, use the direct price. One optional instruction
compares any previously read scalar with a threshold and chooses
one of two remaining full orders. Fixed orders are included.
Only the cost of acquisition is fitted. The model cannot change
the definition of a correct answer.

For each source path $j$, the thresholds and its vector specify
the supports of all proofs that fire. Write $U(S)$ for the set
of paths unresolved after the sensors in $S$ have been seen.
There are $2^{12}$ such sets. The [trainer](../algofoundry/query_order.py)
computes them by propagation from subsets to supersets. If $F(S)$
is the cost of arriving at $S$ in the cheapest common order, then

$$
 F(\varnothing)=0,\qquad
 F(S)=\min_{i\in S} \big(F(S\setminus\{i\})+|U(S\setminus\{i\})|\big).
$$

The last read is paid only on paths unresolved without it. The set
of those paths depends only on the preceding set. For a group
$T$ and a purchased prefix $S$, the suffix cost to completion is

$$
 G(S,T)=|U(S)\cap T|+\min_{i\notin S}G(S\cup\{i\},T)
$$

with $G$ zero at the full set. Choose a test of variable $j\in S$,
partitioning examples into $T_0,T_1$. Its optimal cost at $S$ is
$F(S)+G(S,T_0)+G(S,T_1)$. Minimizing this over prefixes, tested
variables and gaps between distinct values covers every allowed
program. Unconditional order handles the empty-side cases. Ties
prefer a fixed order, then a shorter and lexicographically earlier
prefix, smaller variable index, earlier gap and lexicographically
earlier suffixes. A threshold uses the integer midpoint of the gap.

Sorting each tested column gives all side counts by one cumulative
sum per subset. For $n$ examples and $d$ sensors, evaluating all
orders takes $O(dn\log(n+1)+n d^2 2^d)$ operations and $O(n2^d)$
additional cells once the proof supports are given, plus time to
read those supports. We assume constant-time arithmetic on the
counts, comparisons and subset masks. The exponential term limits
the method to small menus.

## An independently checkable optimum

A preliminary experiment allowed exits only after 2, 3 and 12
readings. It took 4,874 reads versus 5,710 fixed. Removing this
restriction saves another 208 reads. Both fits choose a split on
the half-step. The final unrestricted order within the one-test
class first buys index 2, compares with 9,841,811 and continues
with these priorities, stopping as soon as possible.

| Outcome | Remaining priorities |
|---|---|
| At or below | 11, 3, 0, 10, 1, 5, 6, 4, 7, 8, 9 |
| Above | 3, 6, 1, 10, 0, 5, 4, 7, 8, 9, 11 |

The [second optimizer](../verification/query_order.py) has a shorter
proof on this instance. On every path, grant an oracle the cheapest
successful support, or pay twelve if none exists. This costs 4,469.
If the first sensor is fixed, include it in each possible support
before minimizing. Starting with index 2 costs at least 4,495.
Starting with **any other sensor** costs at least 5,405.
If the first two sensors are fixed, every path costs two and each
one not settled by that pair costs at least one more. The best
pair settles 1,139 paths, giving a lower bound of 5,341. Thus any
winning program in the specified class must branch after a single
read of index 2. A suffix calculation over missing sensors in
both sort orders gives a unique optimal threshold gap, 9,840,324
through 9,843,298 inclusive. Many cutoffs are empirically tied.

| Program | Reads on historical 2,160 | Reads on balanced 2,160 |
|---|---:|---:|
| Listed order | 9,846 | 6,712 |
| Fixed final | 5,479 | 4,816 |
| Reversed branches | 7,038 | 6,667 |
| Fixed physical threshold and first pair in each branch | 4,683 | 4,460 |
| Final order with cutoff reset to one unit | 4,674 | 4,444 |
| Stage one | 4,694 | 4,452 |
| Stage three | 4,674 | 4,446 |
| Stage five | 4,666 | 4,444 |
| Balanced fit | 4,673 | 4,441 |

Training used five cumulative schedules derived from a historical
search in which prices influenced path choice. The balanced control
uses a digest to choose three or four paths per task, independently
of those outcomes. The two samples overlap on 345 paths. Neither
is a new problem family. Both are available before the
[transfer protocol](read-plan.md). All programs request one price
on the balanced schedule. Most source savings come from allowing
a conditional at all. The small differences between sensible
cutoffs make a claim about experience especially vulnerable.

## Reproduction

Use a Python environment with [the verification requirements](../requirements-verify.txt).
The [script](../tools/check-read-order.sh) first prepares an isolated
directory with geometry, identifiers and the two schedules. It fits
without access to price histories, checks the trained bytes and then
runs both independent optimizers.

```sh
sh tools/check-read-order.sh
```

The original [store timings](../results/read-store-time.json) include
geometry, compiler, observation collection and the preliminary fits.
The [order timings](../results/read-order-time.json) include building
the training table and fitting six programs. Training the final
program alone took about 1.31 CPU seconds after preparation. Elapsed
times on a shared host were much longer.
