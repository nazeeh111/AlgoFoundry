# An algorithm learned from experiments that returned zero

The learner receives one bit per experiment. It sets two adjacent
entries of an otherwise empty integer field, one positive and one
negative, and asks whether the final response cancels. It proposes
its next experiment using its current weights. When a prediction
fails it searches that location for a cancelling pair and refits.

The result is an executable recurrence with **four nonzero weights**.
The second stage finds it. A third stage does not change the selected
program. It eliminates alternative quadratic explanations of the
earlier observations. A separate active strategy uses 36 experiments
for this stronger identification task. An independent verifier
recreates every chosen experiment from the surviving programs.

[Model card](../model/cancellation.md) · [Parameters](../model/cancellation.json) ·
[All updates](../results/cancellation/training.json) ·
[Active histories](../results/cancellation/active.json) ·
[Reproduction script](../tools/check-cancellation.sh)

## What counts as an observation?

A context $(n,i,p,q)$ has $n+1$ sites, an adjacent pair
$i,i+1$ and two positive settings $p,q$. In one laboratory a
one-dimensional field contracts for $n$ steps. Each replacement
is $p$ times the left neighbor plus $q$ times the right. In the
other laboratory enumerate all length-$n$ words from $p$ low letters
and $q$ high letters. A word with $i$ high letters pays the field
at site $i$. A query asks whether the final value or the total
payment is exactly zero. The predictor receives no magnitude,
direction, gradient or coefficient label.

The two laboratories are deliberately equivalent after aggregation.
They are two implementations of one training mechanism. An investigator
who knows both can write the classical answer immediately. The
learning question is what observations identify that answer when
the predictor receives only the settings and bits. These are synthetic
experiments and the design was informed by the intended mathematics.

## How the weights change

The algorithm hypothesizes a positive ratio between adjacent
response coefficients. The numerator $P$ and denominator $Q$ are
polynomials in the four context variables. The code considers total
degrees from zero through three. It receives the idea of a local rational
transition, integer pulses and a field indexed in order. No factorials,
binomial coefficients or closed-form responses enter fitting.

If $a$ at $i$ and $-b$ at $i+1$ cancel, the new equation is
$bP-aQ=0$ at the current context. It is linear in the parameters.
The learner updates exact integer row bases, one per degree. It
tries the lowest viable degree. Among the kernel basis vectors and
their primitive sum it prefers fewer nonzero coefficients, smaller
total absolute coefficient and then lexicographic order. If none
of those has nonzero denominators on the observed contexts, it tries
a polynomial curve through the basis. It does not minimize sparsity
over all rational functions.

At a new site the learner asks first for its own predicted cancelling
pair, reduced to positive integers when defined. On failure it
enumerates coprime pairs by total amplitude and then by positive arm
up to $2n\max(p,q)$, skipping an already paid query. The upper limit
suffices in these two laboratories. A failed ratio is replaced by a
measured cancelling one before the learner leaves that site.

| Training block | Contexts | Bits | Weight changes | Quadratic rank after block |
|---|---:|---:|---:|---:|
| Field, settings (2,1) and (1,2) | 28 | 70 | 7 | 16 |
| Words, settings (3,1) and (2,3) | 18 | 36 | 3 | 24 |
| Words, settings (1,4), (3,2) and (4,3) | 27 | 27 | 0 | 29 |

The first stage uses lengths $n=2,\ldots,5$, and the others use
$n=2,3,4$. Every position is visited. All emitted versions and
their actual purchase sequences are in the [training record](../results/cancellation/training.json).
The first stage learns $(n-i)(3-p)/(p(i+1))$. This works on both
first-stage settings because $p+q=3$. It predicts the wrong
answer for the signal $(2,-1,0)$ at $p=q=1$.

After the next stage the weights implement

$$
 \frac{c_{i+1}}{c_i}=\frac{q(n-i)}{p(i+1)}.
$$

Here $c_i$ is the coefficient of the signal at $i$. This is the
ordinary adjacent binomial ratio. Multiplying from $c_0=p^n$ yields
$c_i=\binom ni p^{n-i}q^i$. This is exactly the payment multiplicity
by choosing the high-letter positions. It also gives the coefficient
of the original site in the field by choosing which reduction steps
read the right neighbor. A common scale is irrelevant to cancellation.

### Are earlier experiences necessary?

| Schedule | Contexts | Experiments | Quadratic rank | Same final weights |
|---|---:|---:|---:|---|
| Growing | 73 | 133 | 29 | Yes |
| Same order without predicted pulses | 73 | 1,346 | 29 | Yes |
| Reversed block order | 73 | 282 | 29 | Yes |
| Both word blocks alone | 45 | 220 | 27 | Yes |
| Last word block alone | 27 | 236 | 21 | Yes |

The last block alone selects the same formula by the end of its
own run. The evidence for accumulation is about cost and the number
of alternatives eliminated. It cannot support a claim that the
program is unreachable from a single block. In the combined run
the best weights appear at context 31. At that point the data alone
do not force them. The [independent replay](../verification/cancellation.py)
uses literal subsets of the short fields and rational elimination.

## Finding one rule and proving uniqueness have different costs

At degree two there are 15 monomials, hence 30 coefficients in the
two polynomials. Each cancelling pulse supplies one homogeneous
linear equation. The final 29 independent equalities leave just
one line, accounting for common scale. A success in the experiment
is a cancellation even if the observed numerical answer was zero.

This is also a lower bound on the number of positive answers for
identifying this particular rule up to scale among **all rational
coefficient vectors of degree at most two** with positive defined
ratios on the finite laboratory. With fewer independent equalities
the solution space has dimension at least two. The true vector can
be perturbed slightly along another rational direction while preserving
all the equalities, the finitely many strict inequalities and all the
negative answers. The new vector is not proportional. The true
numerator $q(n-i)$ and denominator $p(i+1)$ are relatively prime as
polynomials and have full degree two. Any pair of degree at most two
defining the same rational function must therefore be proportional.
The ambiguity concerns a genuinely different function.

This argument uses the restricted two-site experiment and an
unbounded class of rational coefficients. It does not give a
29-query lower bound for selecting one member of a small finite
library, for cubic transitions, or for unrestricted experiments.

### Three active selectors

For a post-study test we formed a proposal set from the quadratic
model class. Enumerate all integer coefficient vectors of total
absolute weight at most four. Require a positive defined ratio at
all 73 laboratory sites. Divide out the common divisor and choose
one sign. This yields 37,429 candidate programs. The limit of four
was set after inspecting the learned expression. The rank certificate
continues to use the full quadratic class.

At each step discard programs inconsistent with the new bit. The
current deployed choice is a surviving program with minimum weight
sum, then minimum nonzero count, then fixed coefficient order. The
selectors consider pulses proposed by at least one survivor, skipping
a pulse if its equality is already implied by the observed rows.
The **gain** rule chooses the highest vote count for cancellation.
Each success raises rank by exactly one. The **split** rule instead
chooses the most even division of the remaining candidates. The
**ordered** rule stays at the earliest available context and uses the
largest vote count there. All stop at rank 29.

| Rule | First single candidate | Certificate | Misses | Selection CPU seconds |
|---|---:|---:|---:|---:|
| Gain | 30 | 36 | 7 | 4.53 |
| Split | 14 | 38 | 9 | 2.73 |
| Ordered | 26 | 44 | 15 | 0.074 |

Timing is a single local process measurement per policy after common
prior construction (0.34 CPU seconds). The first implementation of
the active trainer used a total of 7.42 user CPU seconds. The host
was heavily loaded. Its elapsed time was about 400 seconds. Fewer
observations can require more local work. The cheaper query count
alone is insufficient to recommend this policy for a cheap evaluator.

### Exhaustive attempt to reverse the result

For each of the 37,429 possible teachers we also asked how many
unsuccessful experiments each rule incurs. Collapse duplicate answer
tables for an alternative weighting. There are 34,933 distinct tables.
All comparisons are exact, without sampling.

A test that divides the current candidates is automatically independent
of the observed equalities. A candidate on the rejecting side satisfies
all the old equalities but violates the proposed one. A unanimous
positive adds no misses, leaves the prior unchanged and cannot make
a future distinguishing test dependent. One can omit these confirmations
when counting misses and distinguishing decisions. For every teacher
the complete audit cost is its own lab rank plus the miss count, if
one stops after spanning every true laboratory equality. The rank
can differ by teacher, but is shared by all policies for that teacher.
The following totals exclude unanimous confirmations.

| Weighting | Rule | Distinguishing tests | Misses |
|---|---|---:|---:|
| Programs | Gain | 782,545 | 539,266 |
| Programs | Split | 755,745 | 552,496 |
| Programs | Ordered | 823,822 | 628,932 |
| Distinct tables | Gain | 746,538 | 523,338 |
| Distinct tables | Split | 725,176 | 535,665 |
| Distinct tables | Ordered | 784,548 | 607,594 |

With uniform program weights, split uses 26,800 fewer distinguishing
tests than gain. Counting the failures paid on top of the shared
rank reverses the ordering. Gain saves 13,230 queries, winning on
15,524 programs, tying on 14,185 and losing on 7,720. The direction
persists under equal weighting of distinct prediction tables.
Neither rule dominates pointwise and neither is proved optimal.

The [native traversal](../bench/cancellation_tree.cpp) and
[separate Python traversal](../verification/cancellation_tree.py)
reconstruct the complete trees. The [compact record](../results/cancellation/trees.txt)
reports counts, both maximum depths, miss histograms and paired outcomes.

## Verify

```sh
sh tools/check-cancellation.sh
```

Python 3.12 and a C++17 compiler suffice. The script recreates the
weights, experiments and all six tree populations, and checks the
existing files without changing them. The first four checks can be
run separately with the commands in the [model card](../model/cancellation.md).

The mechanism is related to [query by committee](https://doi.org/10.1145/130385.130417).
Here the score counts votes for a one-bit physical cancellation
and the stopping rule can ask for more than a single surviving
program. The fitted identity is a rediscovery. Its use in selecting
different experiments requires an independent transfer test.
