# Four learned inequalities match an eighteen-rule screen on the source

A search policy produced 2,160 different trials at five checkpoints.
Each trial has [twelve partial measurements](convex.md) and an
integer acceptance limit. Can a small learned set of inequalities
replace a much larger test? How much of its performance follows from
the observations supplied to the model?

The [released model](../model/screen.json) has **four linear rules**.
It decides 2,157 of the source trials. The complete envelope decides
the same 2,157. In the model below no bank with three rules can
match this coverage, even allowing arbitrary real coefficients.
This is a minimum for the source. On a [subsequent test](line-results.md)
the model lost to an earlier checkpoint by one query.

## What is learned?

The first system learns [which filters to propose and how to recover
from a failure](correction.md). Its actual discoveries, successful or
otherwise, form the training experience for a second system. The
second learns which **proofs** to attempt before asking for the price
of a completed filter. These two learning problems have different inputs.

Here a rule takes an observation vector $u$ and supplies an affine
lower bound $L(u)$ or upper bound $U(u)$ on the unknown price. It
must be valid for **every real convex function** compatible with that
measurement vector. Only the final price on a deployment problem
is required to be integral. The allowed tests are $L(u)>K$ for
a guaranteed failure and $U(u)<K+1$ for a guaranteed pass. Stop
on the first proof. If no rule applies, pay for an exact evaluation.
Any additional computation outside this class, including a test
restricted to physically realizable cost functions, could change
the minimum width.

1. The [compiler](../algofoundry/convex.py) derives all six lower
   and twelve upper facets from convexity, without examples.
2. The [sparse trainer](../algofoundry/screen.py) selects up to
   three of each kind. At each width it maximizes the number of
   decisions on the accumulated source observations. It breaks ties
   by total normalized one-sided slack, number of nonzero entries
   and lexicographic order. Individual slacks are divided by the
   true price or one, whichever is larger, then rounded to millionths.
   Order the chosen inequalities by the number of new examples
   resolved, recomputing after each choice.
3. A second [learner](../algofoundry/blend.py) can invent new
   coefficients by mixing inequalities on each side. It solves
   the strict classification problem for one pair exactly. The
   [deployed pair](../model/blend.json) combines two lower
   bounds in the ratio 11 to 21 and uses a single upper facet.

The scalar observation menu and the shape assumption came from
analysis of exposed experiments. The programs generate the inequality
coefficients and optimize their coverage. The results do not show
that a learner independently discovered convexity.

## Why continuous weights reduce to mixtures

Consider any affine lower bound valid for every convex input. Its
constant is nonpositive by the zero function. Scaling the input by
an arbitrarily large positive constant shows that the homogeneous
part alone is valid. The analogous upper bound has a nonnegative
constant. Removing either constant can only improve coverage.

For a homogeneous lower bound $B(u)$ the inequality $z-B(u)\ge0$
is valid on the projected cone of measurements and target $z$.
By the [facet characterization](convex.md) it is a nonnegative
combination of $z-L_i(u)$, $U_j(u)-z$ and the ten consistency
inequalities $C_k(u)\ge0$. Call the respective weights
$\lambda_i,\mu_j,\nu_k$. Comparing coefficients of $z$ gives
$s=\sum_i\lambda_i=1+\sum_j\mu_j$. Define
$L_*=\sum_i\lambda_i L_i/s$. Then

$$
 L_*(u)-B(u)=
 \sum_j\mu_j\big(U_j(u)-L_*(u)\big)+\sum_k\nu_k C_k(u)\ge0 .
$$

Thus a convex combination of the six lower facets dominates this
bound at every feasible measurement. The upper side follows by
reversing signs. Limiting the search for a strongest pair to these
two simplices loses nothing, even if the original rules used
irrational coefficients.

## Falsifying a proposed pair

For each example $i$ and lower facet $j$ let $g_{ij}=L_j(u_i)-K_i$.
For the upper side use $g_{ij}=K_i+1-U_j(u_i)$. Multiply each
example's gains by a positive constant to get relatively prime
integer entries. If all gains are nonpositive, even the best mixture
on this side cannot decide the example. Otherwise we seek a
nonnegative vector $w$ of unit sum such that $g_i^\top w>0$
on as many examples as possible. On physically consistent inputs,
a trial can be resolved on at most one side.

Solve a finite zero-sum game on a growing list of violated tests.
A strictly positive minimum margin certifies success for that list.
If there is no such mixture, the dual strategy gives a nonempty
collection of positive multipliers with

$$
   \sum_i p_i g_{ij}\le0\quad\text{for every }j .
$$

No rule can resolve every member of that support. Add a constraint
requiring the missed set to intersect it, choose a minimum hitting
set and refit outside that set. Each new conflict is disjoint from
the previously proposed missed set. The loop terminates on the
finite source. At termination a feasible rule and the conflict
constraints prove matching bounds. A simpler rational rule may
replace the optimizer only after checking that no resolved
training example is lost. The combinatorial search need not scale
polynomially.

## Measured width

The columns count source observations needing an exact price.

| Cumulative trials | One facet per side | One arbitrary affine bound per side | Two facets per side | All 18 |
|---:|---:|---:|---:|---:|
| 514 | 1 | 0 | 0 | 0 |
| 695 | 3 | 2 | 0 | 0 |
| 1,415 | 8 | 5 | 1 | 1 |
| 1,802 | 11 | 8 | 3 | 3 |
| 2,160 | 12 | 8 | 3 | 3 |

On the final source, the full envelope leaves one failed and two
successful trials unresolved. The best lower bound leaves at least
one **additional** failure unresolved. The best upper bound leaves
at least four **additional** successes unresolved. The
[conflict certificates](../results/blend/stage-5.json) contain
one and twelve conflicts respectively. Their minimum hitting numbers
are one and four. The [independent verifier](../verification/blend.py)
checks the integer inequalities and computes hitting numbers by dynamic
programming over conflict masks. It reconstructs every price from the
original geometry and checks all finite-subset choices independently.

Any three rules contain at most one rule on at least one side.
They must therefore miss at least one trial settled by the envelope.
Two rules per side suffice. The [five-stage verification](../results/blend-verified.json)
establishes the stated minimum of four for a collection of fixed
affine lower and upper bounds.

## Run the discovery again with no prices in memory

Fix the original two policy directions. Start with an empty log
and solve all [640 fits](minimum-log.md). At every proposed path
use the assigned proof rule before asking for an integer price.
All methods visit the same 1,693 paths, expand 5,105 distinct
prefixes and recover identical minimizers. They differ in how
many of those outcomes they can infer.

| Screen | Exact prices | Inequalities evaluated | CPU for solve, seconds |
|---|---:|---:|---:|
| Direct | 1,693 | 0 | 7.89 |
| Secants | 18 | 2,445 | 8.86 |
| Two selected facets | 10 | 2,444 | 9.13 |
| Four selected facets | 3 | 2,460 | 9.54 |
| Six selected facets | 3 | 2,472 | 9.19 |
| Complete envelope | 3 | 8,402 | 9.00 |

All screened versions evaluate the same twelve measurements per
candidate, even for the secants. The full screen and the learned
four-rule model require the prices for `2-050/001111`,
`block-05-10-unequal/0111` and `cycle-06-05-unequal/0000`.
The [retrospective certificate](two-prices.md) uses a different
collection of paths and omits the first of those three.

The [measurements](../results/screen-time.json) exclude the real
geometry setup and include the cost of producing the extra summaries.
The scores above are individual executions on a shared host. Direct
evaluation is faster on these examples. The price savings concern
an interface where measurements are already available or where an
external price is an independently charged resource. Training on
the same cases makes this a historical study. The [real-data
experiment](line-results.md) tested the weights separately.

[Every trial and fit](../results/screen/trials.json) ·
[Charged requests](../results/screen/billing.json) ·
[All sparse checkpoints](../results/screen/fits) ·
[Mixture history](../results/blend)
