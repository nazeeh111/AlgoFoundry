# What can twelve partial costs tell us about the last step?

The [minimum of 1,272 observations](minimum-log.md) treats every
unreported outcome as a free bit. This makes it possible to ask exactly
which experiments identify a fit. It leaves out something important
about numerical synthesis. A partial calculation may tell us whether
an experiment will succeed.

Here we give the observer twelve **exact** real summaries of each
candidate it examines. Their definitions come from the earlier
[filter policy](../algofoundry/two_attempts.py). The unrounded
summaries carry more information than the rounded contrasts the policy
uses to make a decision. Their production, precision and cost matter.
This is an additional observation model.

## The unknown scalar

After the binary choices there is one free coordinate. Move a fraction
$t$ of the way from its conditional mean to the nearest integer, with
ties to even. The response and its cost have the form

$$
 x(t)=z+t d,\qquad F(t)=\sum_j w_j |z_j+t d_j|.
$$

The weights $w_j$ are positive integers. The response $x(1)$ is
integral. The goal is to decide whether $F(1)\le K$, where $K$ is
the floor of the allowed noise at the specified gain. All responses
on the line obey the linear measurement constraints. The price at
any real $t$ is at least the optimal real price $R$ at this gain.

A scalar reading with center $a$ and radius $b$ returns

$$
 A(a,b)=\tfrac12(F(a-b)+F(a+b))
 =\sum_j w_j\max(|z_j+a d_j|, b|d_j|).
$$

The equality follows by splitting into the two possible orders of the
absolute values in the maximum. A folded reading at $(0,1)$ includes
the **average of the target and its reflection**. It can be evaluated
from magnitudes without evaluating either signed endpoint. Hiding
the average would change this problem substantially.

| Type | Center | Radius | Count |
|---|---:|---|---:|
| Direct fractional cost | $0,-1/2,1/2,3/4$ | 0 | 4 |
| Symmetric fold | 0 | $1/4,3/4,1,5/4,3/2,2$ | 6 |
| Displaced fold | $1/4,3/4$ | $33/50$ | 2 |

At the last split the forecast direction, the sum of the remaining
directions and the damped sum all reduce to $d$. The fractional
projections and the two floors in `project` therefore have the
forms above. The columns in [`options`](../algofoundry/adjacent_signals.py)
for first-coordinate magnitudes are the nonnegative corrections to
the unshifted residual. Adding the residual recovers the symmetric
folds. The dual contribution is constant on the line. Dividing
$F-R$ by the excess budget changes all readings by the same increasing
affine map. All the bound coefficients below preserve such maps.

The [measurement code](../algofoundry/screen.py) evaluates the raw
readings with integers and a common denominator, without using any
observed path prices. This requires additional work compared with
the original floating point code. When the conditional mean is
already integral, the displacement is zero and even $F(0)$ is the
target price.

## A five-reading example

Write $H_r=A(0,r)$. Suppose we know $F(-1/2)$, $F(1/2)$,
$F(3/4)$, $H_{3/4}$ and $H_1$. Convexity gives

$$
 2F(3/4)-F(1/2)\le F(1)
 \le 2H_1-4H_{3/4}+2F(3/4)+F(-1/2).
$$

Indeed, $F(-3/4)=2H_{3/4}-F(3/4)$ and the secant on the
negative side bounds $F(-1)$ from below. Subtract from $2H_1$.
Both endpoints are attainable for arbitrary real convex functions
consistent with the observations. For any proposed target between
them, set the reflected value by subtraction. The two endpoint
secants and all the interior secants have nondecreasing slopes.
Linear interpolation works. The width is the second difference
$2(H_1-2H_{3/4}+H_{1/2})$. It is zero if none of the absolute
terms changes slope in the interiors of the two outer half intervals.
A slope change at $3/4$ or $-3/4$ counts.

## Deriving the full set of rules

The twelve probes involve 19 distinct locations including the
target. Let $v$ be the heights of an arbitrary convex function on
these locations. Write $P v$ for the twelve readings followed by
the target. The rows of $P$ are independent. Let $D v$ be the
17 consecutive increases in secant slope, each multiplied by a
positive constant to give relatively prime integer coefficients.

**Claim.** The set of feasible pairs of readings and target has
28 facets. Ten restrict the readings alone. The target ranges
from the largest of six lower linear forms to the smallest of twelve
upper ones. These bounds are sharp for arbitrary convex functions.
A separate integer restriction can further reduce the range.

**Proof.** Consecutive slopes are nondecreasing exactly when
$Dv\ge0$. Piecewise linear interpolation proves sufficiency.
For a basis matrix $N$ of $\ker P$, consider the cone

$$
 \{\lambda\ge0\mid \lambda^\top D N=0\}.
$$

Each member gives a unique valid inequality $a^\top Pv\ge0$ by
$a^\top P=\lambda^\top D$. Conversely every valid homogeneous
inequality has this representation by the linear inequality theorem
of Farkas. The map between the two cones is one-to-one since $D$
has full row rank. The image of $Dv\ge0$ under $P$ is full dimensional
because $P$ is onto and strictly convex samples exist.

An extreme ray of the displayed cone has minimal nonempty positive
support. If a proper positive dependence existed, one could subtract
a small multiple while staying in the cone. If the restricted
nullspace had dimension above one, a signed perturbation would
preserve nonnegativity in both directions on a positive vector.
Conversely a single positive dependence of nullity one is extreme.
Since $N$ has six columns, supports have size at most seven.

The [compiler](../algofoundry/convex.py) first substitutes the linear
measurement equations. At each remaining hidden coordinate it keeps
zero rows and pairs positive and negative rows to cancel the
coordinate. For completeness, decompose any nonnegative combination
that cancels the coordinate into its zero rows and pairs by matching
the positive and negative contributions. This is a finite transport
problem with equal totals. Only minimal supports need survive.
The intermediate ray counts are 17, 16, 15, 15, 15, 18 and 28.

A [second implementation](../verification/convex.py) constructs $N$
using the components of the graph of averaged pairs. A vector with
zero measurements alternates in sign along each edge. Components
with a loop or an odd cycle vanish. Enumerating the supports up to
size seven gives the same 28 inequalities after exact elimination.
It also constructs an example for each facet. Set the curvature to
zero on that support and one elsewhere. Starting at two zero heights,
integrate these differences along the grid. The chosen inequality
is tight and every other one is strict. A small step across this
facet proves irredundancy. For a bound with nonzero target
coefficient the step can change just the target. The signs of these
coefficients give the counts in the claim.

The full envelope can be computed once and applied to many vectors
of readings. This use of projection is classical. The discovery
calculation can be exponential for other menus. The counts above
concern this particular observation system.

## Reading a rule

Each [stored row](../results/screen/program.json) has integers
$(a_1,\ldots,a_{12},c)$ and represents $a^\top u+cF(1)\ge0$
at readings $u$. A positive $c$ supplies a lower bound. A negative
$c$ supplies an upper bound. When $c>0$ and $a^\top u+cK<0$,
the price cannot pass. When $c<0$ and $a^\top u+c(K+1)<0$,
it must pass. Equality in these tests does not allow an inference.
This convention handles ties in the integer threshold.

With all the inequalities, round the maximum lower bound up and
the minimum upper bound down. Every integer in this interval is
attainable under the convex interpolation model. The additional
assumptions that a physical cost has a specified number of terms,
has a fixed measurement geometry or is produced by a particular
implementation can rule out some of these values.

## Relation to previous work

Polyhedral projection, the double description method and the
elimination of redundant inequalities are established tools.
[Jing, Moreno Maza and Talaashrafi](https://www.bpaslib.org/media/ComplexityFourierMotzkinElimination.pdf)
give a discussion of projection, including prior results of Balas,
Fukuda and Prodon. [Taylor, Hendrickx and Glineur](https://arxiv.org/abs/1502.05666)
use finite interpolation conditions in performance estimation.
[Bonito and collaborators](https://arxiv.org/abs/2606.04190) study
convex reconstruction from point samples. [Fercoq, Gramfort and
Salmon](https://proceedings.mlr.press/v37/fercoq15.html) and
[Mialon, Mairal and d'Aspremont](https://proceedings.mlr.press/v108/mialon20a.html)
obtain safe screening rules for different optimization problems.
Our specific question is how far a search log can be replaced by
inequalities on its partially computed candidates, including every
tie and deletion. The forecast locations come from earlier experiments.
No priority claim is made for the underlying convex geometry.
