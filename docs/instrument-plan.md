# A prospective test of learned integer search geometry

The public revision that first contains this plan, the final evaluation
drivers, the selected parameters and the pilot records supplies the
40-character seed. The same seed drives both families. No scored suite
can be generated until the revision is public. A later correction must
retain this seed, describe the affected results and preserve the original
evidence. No early stopping on scores or outcome-dependent replacement.

## Hypothesis and exposure

The hypothesis is that a measurable scale of continuous ambiguity
predicts how far to translate the initial point and how to propagate
rounding displacements. Earlier experiments used the same tree on
each problem and learned how to navigate it. A complete inspection
on the last signed study showed that on 37 tasks the tree itself
excluded every passing formula. Here the weights choose the tree.

The [final model](../model/centering.json) is fixed after training
on 816 exposed tasks. Original outcomes, order changes, continuous
pilots, witness coverage and [feedback ablations](centering.md)
informed the design. Development on the four old families cannot
substitute for the new test. The target operators are known to the
designers. A separate 24-task fixture checks implementation and
exposes examples before registration. Test inputs, certificates
and outcomes are unavailable to the fitting procedure. No pilot
task enters training. We evaluate transfer to different operators
within a common mathematical interface. These tasks cannot measure
the invention of arbitrary programs or new physical laws.

## Unfamiliar operators

A field $v$ has raw readings and $s$ additional readings $Cv$.
All errors are bounded independently. A target $t^\top v$ at
binary gain $g=2^d$ admits exactly the integer numerators

$$
x = (gt-C^\top z,z), \qquad z\in\mathbb Z^s.
$$

Equality on all clean input signals follows by matching coefficients.
The largest possible error is $\sum_i w_i |x_i|/g$. A verifier must
exhibit the real optimum $R$ by matching exact primal and dual values,
a passing integer numerator at the announced depth, and an exclusion
tree for depth $d-1$ if $d>0$. Doubling a passing formula preserves its
error, making that one exclusion sufficient. Success requires error
at most $R(1+\epsilon)$. Check the equations and both signs of
extremal noise. The calibration limits are 50,000 continuous
subproblems and depth 80. A missing certificate invalidates the
panel. No hard task may be dropped.

* **Ray.** On a square grid of side 5, 6, 7 or 8, a projection
  samples a straight line from one boundary pixel to a pixel on the
  opposite side. Use each integer position along the traversal axis
  and linearly interpolate on the other axis. Multiply the sum by
  the side length minus one to obtain integer coefficients. The target
  integrates one half-plane, or takes the signed difference across its
  boundary. Both axis orientations are available. The two coincident
  full diagonals occur only once in the channel pool.
* **Moment.** A signal has 17, 21, 26 or 32 bins. For bin $j=0,\ldots,n-1$
  use $x_j=(2j+1-n)/n$. Each multiplier is five times a Chebyshev
  polynomial $T_k(x_j)$ rounded to the nearest integer, ties to even.
  Include degree zero and choose the remaining degrees from 1 through
  15. Recover a contiguous band sum or contrast that band with its
  complement. The generator evaluates a scaled integer recurrence.
  The independent verifier expands a complex power by the binomial
  theorem.

Each family has four scales, five channel counts from 5 through 9,
and eight layouts per combination. A layout is sampled without
replacement within scale and count, excluding any corresponding
fixture layout. Both implementations resolve a repeated unordered
channel set by a circular shift of the ranked list before computing
any answers. Check the physical rows including multipliers, ignoring
row permutations, against all 816 earlier operators and the fixture.
Check for duplicate test specifications and repeated physical layouts.
There should be 320 new layouts.

Use three profiles per layout. The first has constant raw noise and
equal extra-channel noise. The second varies these errors. Both use
one percent tolerance. The shifted profile keeps the second profile's
noise, switches to a signed contrast and tightens tolerance to 0.2
percent. The [generator](../algofoundry/instruments.py) fixes all
values, offsets and tie rules. There are 480 tasks per family and
960 overall.

## What an agent can use

Release the statement and minimum bit count to each policy. Recompute
the real optimum before search. Never give the integer witness, proof of
infeasibility at the preceding depth, other policies' observations or
outcomes on earlier test instruments to an agent. No update is made
during testing. A separate reference calculation bears the cost of
calibration. Report that cost.

Each policy submits at most two full integer filters per task, stopping
on first success. Repeated submissions are charged. At most $2h-1$
distinct prefixes may be expanded, with $h=s-1$. Expanding a prefix
allows both children and a provisional fractional forecast. Each of
the geometry policies uses exactly two survivors and the same forecast
fraction $3/4$. Charge setup specific to a method, arithmetic,
proposals and expansions separately. Caps on tree and trial counts do
not equalize CPU time, mathematical operations, storage or training
data. No unused budget transfers to another problem.

The primary program receives its parameters alone at deployment.
With $U=32768$ it checks the largest floored coordinate spread in
millionths. At or below 709674 choose the dual metric and tick
59274. Otherwise choose the incident metric and tick 17870.
This is the fourth-stage minimizer with the published tie rule.
No target-specific choice of cutoff or substitute winner is allowed.

## Fixed comparison panel

The [driver](../bench/instrument_panel.py) produces 54 local runs
per case. Specific control groups may overlap.

* Compare with the same policy class at the first three checkpoints,
  with 216, 432 and 624 cumulative examples.
* Fit the best constant action, and refit with just one of the two
  geometries available. Flip the labels during training, or permute
  descriptors across training examples, and deploy with true stopping
  and real descriptors. Another competitor optimizes the containment
  of one earlier integer witness per training example. That control
  can see the calibration answer but does no new outcome queries.
* Swap the final branches, use only either branch or use one of
  five fixed rules. The latter comprise the incident metric at zero,
  half, one and two times the centroid displacement, and the dual
  metric at one.
* A memory agent sees the exact same chronological label history
  as the primary. Retrieve the seven training rows with smallest
  squared Euclidean distance in the four integer descriptors,
  breaking ties by training order. Fit one constant action on them,
  counting an unknown proposal as a failure.
* Compare against the earlier 96-weight ranker and its initial
  state, 18 fixed forecast beams and 15 prior strategies. The
  latter include branch and retry policies, a five-neighbor lookup,
  discrepancy and PUCT search under uniform, ridge, evolved and
  learned neural priors, a fixed portfolio and a random pair.
  Equal checkpoints or equal outcomes do not supply independent
  replications.

There is also a resource-limited frozen-language comparison.
Use layout zero at every scale and count, all profiles, before any
scores are known. This gives 60 tasks per family, 120 total. The same
[Qwen3-0.6B Q4_K_M controller](../bench/qwen_policy.py) uses two
orientations of the numerical prompt, with the pinned weight digest
in [the driver dependencies](../bench/frozen_qwen.py). No extra
submissions, tools, label store or task identifier are available.
Reconstruct the prompts, both digit scores' use, choices and bills
from the logs. Recomputing the logits requires the separately
distributed model. Report this comparison only on those paired
120 tasks. A partial frozen comparison cannot satisfy the combined
criterion. It also cannot invalidate a completed local experiment.
This is a small frozen specialist interface. The experiment does
not compare against unconstrained modern coding agents.

## Decision rules

One task costs zero on an immediate success, one on a successful retry,
two after two failures. Also report first successes, successes within
two, number of submissions, distinct formulas and expanded prefixes.

For each opponent subtract the primary loss from its loss. Sum
differences across the three profiles of the same physical instrument.
On the shifted subset use its one difference only. For the resulting
group differences $d_i$, compute

$$
p=2^{-m}\#\{\sigma\in\{-1,1\}^m:
 \sum_i \sigma_i d_i\ge\sum_i d_i\}.
$$

Zero groups can be dropped. Use exact arithmetic. Require positive
total savings and $p<1/20$ in **each family separately** for every
required comparison. The inference assumes independent exchangeable
group signs under the null. The generators may produce structured
correlations. The exact finite totals require no sampling assumption.
A pooled average cannot repair a failed family comparison.

1. **Transfer, the primary decision.** Beat the incident centroid,
   best fitted constant, earlier next forecast beam 09 and damped
   beam 14. Each contrast and both families must pass. This is an
   intersection test, with no choice of favorable opponent.
2. **Cumulative transfer.** Also beat all earlier checkpoints
   separately, including the immediate predecessor.
3. **Shift.** Pass the primary controls on the shifted tasks alone.
4. **Controls.** Beat the retrieval, label permutation and reversal,
   witness, both single-geometry fits, both isolated branches,
   swapped branches and four other hand settings besides the centroid.
5. **Search.** Beat the primary controls, all fixed forecast beams,
   both earlier rankers and all 15 prior strategies.
6. **Local superiority.** Beat every other local policy.
7. **Language.** Beat the frozen language policy on the designated
   subset in each family. **Combined superiority** requires both
   local superiority and language.

Only the transfer decision is primary. Secondary rules are diagnostics
with nominal thresholds. No selection among them gives a new
familywise error guarantee. Publish all losses, including unchanged,
inverted and adverse effects. An empirical improvement over one
baseline cannot substitute for the cumulative decision.

## A separate test of the second attempt

No second submission rescued a failure of the final centering policy
on the 816 exposed tasks. After the local panel closes, keep the first
choices of the primary, fitted constant and incident centroid. On a
first failure try one coordinate sweep in input order. At each step,
holding the other free coefficients fixed, the absolute error numerator
has the form $\sum_i w_i|b_i+a_i z|$. Its continuous minimizer interval
is the weighted median interval of $-b_i/a_i$ with weights
$w_i|a_i|$ over nonzero slopes. Project the current coordinate onto that
interval and round to nearest, ties to even. If the sweep changes no
coordinate, use the originally scheduled second submission. No
intermediate integer price or backup outcome may guide the sweep.

Check both interval endpoints by subgradient inequalities and charge
the additional scalar optimizations. This is a separate arithmetic
allowance. The [intervention](../bench/physical_retry.py) does not
change the comparison panel or its decisions. It tests a human-supplied
repair rule. Target inspections beyond the nominal controls, the
coordinate intervention and the prespecified tie diagnostic below
are exploratory.

## Rejection and reporting

Reject a missing, invalid or exposed task, digest disagreement, incorrect
verdict or reconstructed policy mismatch. Report the cause and retain
the declared roster. Verify the primary actor, candidate equations,
integer prices and both adversarial error signs independently.
Check the archive against the recorded model registry before scoring.
Report timings as observations and include the source training and
calibration costs. Candidate generation, evidence collection, audits
and methodological exploration are distinct expenses.

## Source ties as a prespecified sensitivity analysis

[The four-stage fit](https://github.com/nazeeh111/AlgoFoundry/commit/088b1e21648b50b43197d123fa92c3382796f8d1)
is already public. A further source computation inspected every
available price, separate from training. It found 12 split positions
and 10,650,736 optimal final gate and action combinations when every
gap is represented at its midpoint. Allowing every integer placement
in each gap gives 25,171,238,116 distinct parameter encodings. Distinct
encodings need not give distinct behavior. All give the same loss on
the four source families together.

Keep the trained checkpoint fixed in every decision above. Separately,
compute the attainable minimum and maximum number of failed submissions
over all fully observed empirical minimizers of each of the four
training prefixes. Include every integer threshold within every optimal
gap, not only its midpoint. Include all optimal constants for the
final training set as an extra reference range. An optimum picks a
single program for an entire target group. Report the two complete
families separately, their shifted subsets and the pooled tasks.
There is a uniform advantage over a competitor set on a group precisely
when the final maximum is strictly smaller than that set's minimum.
Test the earlier checkpoints together and the final constants separately.
A positive difference between two canonical models is insufficient.

The list of [source optima](../results/centering/optima.json) precedes
test generation. Within a source gap, split the threshold only where
a target descriptor changes side. At a fixed split the two sides choose
actions independently, so summing each side's attainable extrema is
exact. The [calculation](../bench/instrument_ties.py) will run after
the individual search panel closes. Independent replay must confirm
the terminal intervals and both attained costs. Access to the extra
target outcomes is charged only to this audit and cannot improve any
deployed model. The range calculation concerns the given finite
targets and carries no probability claim.

## Pilot and limits

The [pilot](../results/instrument-fixture/confirmed.json) used one
layout at each of four sizes per family with 4, 6, 8 and 9 extra
readings respectively. It exercised the 54 local methods, with
1,367 proposals and 11,998 expanded prefixes. The primary, learned
constant, centroid and both strong fixed beams all succeeded on
all 24 tasks on the first attempt. None of the six local criteria
passed. The retry control therefore saw no first failure on the
pilot. The fixture is useful for detecting software errors and weak
for estimating statistical power. The full test keeps the operators,
including configurations where the identity block is very useful.
A null result may reflect a ceiling. The language subset is reserved
for the full test. No scored task may be chosen because it defeats a
particular controller.

The fixture tie audit examined 100 distinct formulas. All final
empirical optimizers and all optimal constant choices give zero
fixture failures. First-stage ties range from zero to four failures.
This analysis preceded the full trial and gives no estimate of
transfer on the actual test.

The [12-bin worked example](../examples/light-band.json) was made
after fitting the model as an additional application check. Its
size does not occur in this panel. It is excluded from all counts.
