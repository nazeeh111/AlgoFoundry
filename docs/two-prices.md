# A certificate of all 640 fits with two disclosed prices

How much of the [1,272-outcome log](minimum-log.md) still has to be
queried if we can reason from a candidate's numerical forecasts?

Give the observer the [twelve exact summaries](convex.md) on the
same path identifiers. It can recover every optimum, all the ties,
and the omitted outcomes using **two** exact integer price queries.
Both are necessary for the **observed replies** under the interface below.\nIf a parity bit is
also available on each ambiguous price, the minimum is **one**.

| Information available | Additional direct prices required |
|---|---:|
| Path outcomes are arbitrary bits, no numerical implications | 1,272 |
| Twelve unrounded measurements on each of 1,272 paths | 2 |
| Same measurements and the parity of the two disputed prices | 1 |

These are three different questions. In the first row a single
observed pass or failure bit suffices as a disclosure. The next two
rows use 15,264 exact scalars. A formulation in which all numerical
operations are charged would have very different costs. We do not
claim lower storage or faster execution from this table.

## Information available to a checker

The branch and reversal decision functions, gains, task keys,
thresholds and path identifiers are fixed as in the combined
[two-direction experiment](five.md). A label is indexed by task and
path. Every occurrence of that label uses the same price. Only a
first failure incurs a retry. The first candidate and the hypothetical
retry depend on the weight pair and the fixed observations alone.

In this model a label has its own unobserved convex function on
$[-2,2]$. It must agree with every supplied average for that label.
The price at 1 is an integer and, when given, obeys a parity condition.
We may require the known lower bound from the real optimum throughout
this interval. A direct query returns the price at 1. Unobserved
portions of different curves can vary independently. The required
answer must hold for **every** family of curves compatible with the\nmeasurements **and the actual disclosed replies**. The minimum\nis the size of a certificate for these data. The size of a decision\ntree that handles other price replies is a separate question. The rule
for choosing which labels to disclose supplies no additional advice.

For physical inputs the actual curve is a weighted sum of absolute
values of affine functions. Our upper bound holds for the larger
convex class. Our lower witnesses are themselves positive sums of
absolute values of affine functions above the same real lower bound.
They need not come from the same sensor equations or even have the
same number of terms. We do not require shared latent coefficients
between different paths, or require alternative curves to preserve
additional observations absent from this interface.

We provide the [geometry and path identifiers](../results/measurement-model/batch.json)
so a reader can reproduce the observations. The geometry is used
to generate the fixed decision functions, summaries and oracle replies.
A checker that is allowed to use the actual physical equations
to calculate an undisclosed price is solving a different problem.
Indeed those equations determine the whole experiment. An
information-theoretic lower bound on the number of such unrestricted
calculations would not follow from the construction here.

## Sufficiency for the observed replies

The [independent reader](../verification/measurement_model.py)
computes all 12 averages without substituting the final integer
into the response. The last displacement is zero on nine paths,
so the fractional state itself already gives the integral result
there. Check all [projected inequalities](../results/screen/program.json).
The lower and upper bounds rounded inward to integers agree on
1,191 exact prices. Another 79 intervals lie entirely on one side
of their thresholds. The 1,270 inferred outcomes consist of 603
successes and 667 failures.

| Task | Path | Integer range from convexity | Largest passing price | Actual price | Alternative |
|---|---|---:|---:|---:|---:|
| `block-05-10-unequal` | `0111` | 14,528–14,537 | 14,533 | 14,528 | 14,534 |
| `cycle-06-05-unequal` | `0000` | 10,006–10,007 | 10,006 | 10,006 | 10,007 |

Querying the two prices gives two more successes. At every optimistic
optimum, all actual trajectories including the omitted one are
settled. The [independent calculation](../results/measurement-model/checked.json)
gets full loss 215 at 23,439 weight pairs. Exactly 367,511 pairs win
some fit. It considers all $2^{32}$ pairs in the fixed section by
partitioning weights at every relevant trajectory change. Arbitrarily
completing the remaining outcomes cannot lower any other cost or
disturb the winner trajectories.

In the parity variant, either a direct query or the side measurement
provides the information needed on the cyclic example. The price has
to be even. The only even integer in the interval is 10,006. The
observer can take the parity bit from the signed weighted sum, since
$|x|\equiv x\pmod 2$ for each integer $x$. Projecting the weights
onto the response basis first suffices to calculate this scalar.
Both prices proposed in the first row are even.

## Necessity

For each disputed label the [witness file](../results/measurement-model/proof.json)
gives an alternative curve

$$
 G(t)=\sum_j m_j |100t-a_j|,\qquad m_j>0.
$$

All weights are exact fractions. The reader checks the lower bound at
every knot, hence on the whole real line, and checks all twelve
averages, the integer price and the change in outcome. The block
witness is also in the [parity file](../results/measurement-model/parity.json).
These two checks of necessity can use the actual response curves
on all other labels, even ones outside the supplied batch.

* With `0-031` omitted, the pair $(1055,39700)$ wins and reaches
  the block path.
* With `1-035` omitted, the pair $(99,11542)$ wins and reaches the
  cyclic path.

On either indicated fit the disputed label belongs to an included
task. Substituting only its alternative curve raises the loss at this
winner. This changes the minimum or removes the pair from the set of
minimizers. Thus a log missing that price fails. The first construction
preserves parity, so the lower bound of one survives even in the
stronger model.

## Reproduce

Run from the repository root after installing the verification
dependencies. Each check starts separately and consults only its
own evidence file. The parity file contains just one price.

```sh
python3 -I verification/convex.py results/screen/program.json
python3 -I verification/measurement_model.py
python3 -I verification/measurement_model.py --parity
```

The [witness builder](../bench/measurement_model.py) takes the
redacted batch, recomputes measurements and constructs the alternative
curves. The batch itself was selected in a previous retrospective
experiment that evaluated 4,211 paths. Finding a sufficient collection
of path identifiers and checking its disclosures are separate costs.
The [projection compiler](../algofoundry/convex.py) was written after
seeing these problems. A learned row selection can use fewer
inequalities at inference. The minimum-price proof uses the entire
analytic envelope and does not depend on the fitted model.

## What if either reply had been different?

The distinction between certifying an instance and designing a
strategy for all replies matters here. A [bounded independent
review](../reviews/convex-review.md) identified a counterexample
to the second interpretation. We reproduced the issue, then
searched for additional measurement vectors that work on every
branch. Test the four pass/failure pairs because prices enter
the decision function only through these bits.

| Block outcome | Cycle outcome | Unsettled deletions with 1,272 vectors | Unsettled with 1,288 |
|---|---|---:|---:|
| Pass | Pass | 0 | 0 |
| Pass | Fail | 153 | 0 |
| Fail | Pass | 0 | 0 |
| Fail | Fail | 148 | 0 |

For example, set the cyclic price to 10,007 and leave the block
price unchanged. Upon omitting `0-001`, the pair $(10967,0)$ attains
the optimistic minimum 216, with only 286 of 639 trajectories
settled. For each as yet unmeasured label choose a constant curve
at the largest passing integer. Each such integer is at least the
corresponding real optimum. Thus this optimistic completion is
admissible. Changing one reached unmeasured label on an included
task to a constant failing price raises this winner's cost.
Both supplied prices and every supplied measurement stay fixed.
So the fixed 1,272-vector batch leaves a genuine ambiguity on this
branch.

The [branching algorithm](../bench/reply_batch.py) takes the same
path identifiers and runs the optimistic optimizer for each possible
response. When a new path matters, it obtains the twelve measurements
for just that path. A conclusive inequality settles the outcome.
If a new price were needed, the algorithm would fork again. It shares
measurements between branches. Here it found [16 additional vectors](../results/replies/additional.json)
and requested **no further prices**. A separate [checker](../verification/replies.py)
reconstructs all the averages and explicitly scans all 640 fits for
each response before and after the extension.

The extended batch works for both possible answers to both queries.
Two price queries are still necessary on the observed branch since
the alternative curves leave all other paths untouched. In the
parity variant the cyclic failure is excluded. Even the smaller
batch settles either block reply using one price query. The upper
bound of 16 concerns the number of new measurement vectors and
does not establish that all 16 are necessary.

```sh
python3 -I verification/replies.py --more results/replies/additional.json
```

[All response checks](../results/replies/checked.json) ·
[Adaptive discovery log](../results/replies/decisions.json) ·
[Review resolution](../reviews/convex-disposition.md)
