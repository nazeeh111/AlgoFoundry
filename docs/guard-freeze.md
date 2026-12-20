# Transfer of a learned inequality to two exact searches

This implements the [prior plan](guard-plan.md). The full public commit
containing this file, the trained weights and all panel code is the
freeze. Its hash seeds timing order. The two target panels must first
run after that commit is on the remote. No use of hidden outcomes or
surveyed subsets is permitted. Corrections must retain the original
freeze and failing record. No tuning on the target cases.

## Development exposed to the researcher

Development used the [earlier graph search](scan-optimum.md), including
all its successes and failures. We examined analytic upper bounds on
branch counts when choosing the target sizes. We did not use measured
test behavior. The graph source has 4,302 internal nodes with complete
descendants but no accepted extension. We remove zero feature rows,
leaving 4,163 examples. Of these, 3,673 have six known moments. This is
a heavily concentrated sample. We train on source histories alone,
with no target labels in any checkpoint. The synthetic controls below replace training
values for two comparisons.

The smallest stage uses orders 2–9, with nonzero training inputs
concentrated in the last six of these. Stages two and three add 10–12
and 13–14. In each stage sample with replacement with weights
$\min(8,\sqrt{L})$ for $L$ terminal descendants. In stages two and
three mix 70% current examples with 30% pooled earlier ones.
In a source pilot with seed 101, 256 updates per stage left 36,869
of 54,653 candidate evaluations. With 512 updates per stage the
corresponding count was 36,271. Reflecting odd coordinates at random
gave 36,498. We chose the longer schedule without reflection. A bug
in the first pilot ignored reflection in gradient training. The values
above are from corrected comparisons. These development counts used a
floating margin with a small tolerance. The panel uses integer tests.

## What is trained

Write y for a prefix of length d padded with zeros to length six.
The network returns the first d coordinates of

$$
  y A + [\tanh(yB) \odot (1+\tanh(E_d))] D .
$$

The four arrays have 468 parameters altogether. $A$ is six by six,
$B$ and $E$ are six by 24, and $D$ is 24 by six. The form makes the
output odd under a global sign change. The network gets no width,
order, family, gain, candidate count or database at inference. Normalize
its largest output magnitude to 255 using a denominator floor of
$10^{-15}$ and round each entry to nearest, ties to even. Zero stays
zero. Feed the resulting vector to the [integer test](guard-plan.md).

For each training example the unsmoothed loss of a direction z is

$$
  \frac12\|z\|_2^2-z^\top y+\max_i|z^\top G_i|,
$$

where $G_i$ is a signed Chebyshev column of the normalized size-r
grid. The optimum is the projection residual. In fact for the point p
nearest y in the symmetric convex hull, $y-p$ is normal at p. The
maximum at $z=y-p$ is attained by p, and replacing the maximum by
$z^\top p$ gives a lower bound minimized at this z.
In training the maximum is replaced by temperature times the logarithm
of the mean exponential of the signed projections divided by temperature.
The grids are padded with zero columns to 21 before adding both signs.
The smooth surrogate is distinct from the integer rejection condition.

The [trainer](../algofoundry/train_guard.py) uses Adam and a batch
of 64. Save steps 0, 16, 64, 512, 1024 and 1536 at seeds 101, 211,
307, 401 and 503. Release the final weights for 101 irrespective of
target performance. Each final policy costs 98,304 training predictions.
Use the same budget on these controls at each seed.

* Repeated stage one, only orders 13–14, and all the same sampled
  examples shuffled across stages isolate the benefit of accumulation
  as a scheduling policy. A further control permutes the three intact
  minibatches at each common position in the cycles, preserving all
  examples, batch membership, temperatures and learning rates for a
  narrower test of order. Keep the three learning-rate cycles.
* Permute the linear rewards within each batch while leaving the support
  calculation intact. A separate linear policy trains just the first
  matrix, with the hidden path zeroed.
* Synthetic inputs draw d uniformly from 3–6, r uniformly from 6–20,
  and coordinates uniformly from the unit box. This policy knows the
  geometry but has no recorded failures. A second control keeps actual
  depths, widths and patterns of nonzero entries while replacing each
  nonzero coordinate with a uniform draw between minus one and one.
  Neither comparison isolates the effect of a success filter alone.
* An evolutionary optimizer scores 16 policies per generation on
  a common batch. Preserve the parent as one contestant, perturb
  the weights for 15 more and average the best four. Use the count
  of positive rounded margins followed by a continuous margin score.
  This matches forward evaluations. It does less backpropagation and
  sees fewer distinct examples. Record actual training time.

## The exact panel

Enumerate every parameter combination below. Stencil development
checks use a singleton at order two and an exhaustive reference at
order three with width seven, gain two and budget six. Both are
outside the panel. No stopping after the first optimum. Use every
case even if no pruning is possible.

* **Graphs.** Orders 15 through 20, widths k through k+6. At each
  order use the best ceiling over those seven widths from all sorted
  partitions b of the width into k positive steps, multiplying the
  factors $1-z^{b_i}$ and normalizing for wiring and padding. This
  includes unit steps. Keep the [same integer chart](scan-optimum.md)
  and sign convention as the source, with no latent coefficient bound.
* **Fixed-gain differentiation.** Orders 5, 8, 11, 14 and 17. Gain
  $C=2^a$ for $a=1,2,3$. Use width $r=k+s$ for $s=4,5,6,7$ and
  the absolute sum M of the coefficients of $(1-z)^k(1+z)^a$
  as ceiling. Keep a case exactly when the product of the upper
  bounds on the s interval lengths below is at most 2,500,000.
  This omits just three width-seven extensions, at orders 14 and 17.
  No sign identification, divisibility constraint or degree padding.

The second panel asks for integer coefficients with
$P(z)=C(1-z)^k+O((1-z)^{k+1})$ minimizing absolute sum. Every such
polynomial is uniquely the fixed first term plus integer combinations
of $(-1)^j(1-z)^{k+1}(1+z)^j$ for $0\le j<s$. The change of variable
to $1+z$ is invertible over the integers. Alternating moments vanish
below j on column j, with diagonal

$$
  b_j=2^{k+1+\max(0,2j-1)}j! .
$$

This follows by differentiating at minus one. The leading coefficient
of $r^j T_j(2i/r-1)$ as a polynomial in i is $2^{2j-1}$ for positive
j and one at zero. The interval for the next variable has at most
$1+\lfloor 2 M r^j/b_j\rfloor$ integers. Its center depends on the
earlier choices. An interval center need not be integral.
The baseline is itself an admissible stencil, so completeness below
the ceiling certifies the global minimum for each fixed grid and gain.

## Competing procedures

Each model sees a prefix only if d is at least two, the assignment is
incomplete and all earlier tests permitted descent. It makes one
proposal and one exact support test. Compare with the plain solver,
the initial and intermediate checkpoints, all trained controls and
the following [frozen procedures](../algofoundry/guard_controls.py).

* Radial, Chebyshev orthogonality scaling, inverse empirical Gram,
  and sign or smooth interpolation on the d Chebyshev extrema. Each
  has one exact support test and no additional support optimization.
* Nearest-neighbor memory keyed by d and moments rounded to a millionth.
  Give it 64 Frank–Wolfe rounds on each nonzero training row to construct
  a dictionary. Use both global signs, first index on ties, radial
  fallback at unseen depths. Record distances and rounded matches.
* Frank–Wolfe projection from zero for up to 1, 4, 16 or 64 rounds,
  stopping on a numerically separating rounded proposal. Count extra
  grid maximizations. Only the last submitted direction can actually
  prune, using the same exact test.
* A separate convex endpoint solver operates on the last variable. On
  the stencil panel use the absolute sum. On graphs use twice the
  maximum of the absolute sums weighted by i and by r minus i, with
  budget rM. This is exactly the padded budget. At an infeasible endpoint
  skip inward by the rounded-up ratio of violation to negative inward
  slope. A nonnegative slope rules out the interval. Convexity proves
  every skip. Charge all endpoint evaluations in addition to materialized
  survivors. Compare this method alone and after the released network.
  It has access to the full terminal affine vector, outside the earlier
  interface.

## Decisions and accounting

The primary unit is a complete candidate evaluated before testing
feasibility. Count every such evaluation, including those failing exact
multiplicity. Each task has the same intervals and exact terminal
checks for all single-direction procedures. Cache the entire plain
traversal once for counting. Each policy visits only prefixes surviving
its own earlier decisions. Save rejection bits in encounter order and
require every accepted vector to survive. Replay counts measure
counterfactual search work. They do not establish elapsed speed.

Report raw totals separately by family and seed, paired case wins and
losses, results by order and the mean fraction saved across cases with
nonzero base cost. Use five-seed medians and ranges. These cases share
structure. No independence assumption or population p-value is intended.
Call the checkpoint effect robust only if the final policy strictly
improves total counts over initialization and the first full stage in
both families for all seeds. Call the staged experience beneficial only
if it also beats repeated, shuffled, intact-batch and recent-only training
by that same criterion. Compare separately with the best frozen procedures,
synthetic training, memory and extra search. A shared feature space
limits what can be inferred about invention in unfamiliar domains.

Measure full fresh solves on all six width-k+6 graph cases and all five
width-k+6 gain-two stencils. Interleave three rounds in hash order seeded
by the freeze, with one numerical library thread, and retain all CPU
and elapsed times. The 12 methods are plain, initial and final seed
101, synthetic 101, radial, Gram, smooth, 4, 16 and 64 projection
rounds, convex endpoints, and joint. Time from chart construction to
the accepted list, including checks and decision encoding, excluding
loading weights, preparing fixed task inputs and comparison to the
archived answer. Demand identical complete lists and counts to the
cached run. Claim a practical gain over plain only for smaller sums of
per-task median CPU times in both panels. Report training, dictionary
and panel costs separately. Set and query the single-thread policy on
Accelerate, or inspect reported BLAS pools with threadpoolctl. Bind the
full sequence of measurements to the task, input manifest and output
record. This is a shared host. Wall time is noisy.
No comparison to unrestricted language-model agents is implied.
