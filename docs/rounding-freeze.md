# One filter per trial

This file fixes the tests accompanying the [one-proposal plan](rounding-plan.md),
[training choices](rounding-training.md), [geometry and learning rule](rounding-math.md)
and [joint intervention](rounding-joint.md). Use the public commit that
first contains the complete study with fitted weights as the seed.
Publish it before evaluating any nontrivial new case. Retain the
original trials and disclose any subsequent corrections.

## What has already been seen

The preliminary studies cover numerical differences, next-step prediction
and sums of the next three readings. Those outcomes were used for
development. The new targets are a **change** between two exterior
values, and the **recovery** of a reading at an interior gap. Only
degree at most three in these families was allowed for solver tests.
The missing-sample theorem and the two-variable algorithm were developed
before scoring either family. Neither provides test outcomes to the
learners. The researcher knows the structural class of the final
problems. This is a test of transfer between polynomial signal
objectives and sampling patterns, within one solver interface.

## Data and the reference answer

Use all 210 cases, with 105 in each family. Cross each of the degrees
4, 7, 10, 13, 16, 20, 24 with four through eight free entries and
three profiles. For $s$ free entries set $n=k+s$, giving $n+1$
observations. In the standard profile, the change is $f(-2)-f(-1)$
on sites zero through n, and the reconstruction task predicts site
one on zero through $n+1$ after omitting that site. Absolute error
bounds are all one. The unequal profile keeps the same targets.
Site number i in **observation order**, starting at zero, receives
weight eight plus byte i modulo 13 of the SHA-512 digest of
`revision/rounding/k/s` with the three variables replaced by their
values, plain decimal k and s. In the shift profile restore unit
weights, move the gap to site two and change the first target to
$f(-1)-f(0)$. Extra dimension eight and degrees 20 and 24 exceed the
training ranges. All targets have one percent tolerance.

Use the [exact section solver](../algofoundry/round_exact.py).
Try the corner rule, then shortest range with span as tie break,
then standardized misalignment, stopping with the first complete
reference. Each attempt has caps of 4,096 sections, one million
crossing pairs, 100,000 interpolations and 80 fractional bits.
Finish an atomic slice before checking the counters at recursion
entry. Record failed attempts. Check every reference by
[separate signed inequalities](../verification/round_proof.py)
at the preceding bit depth, a matching real primal and dual and a
valid integer formula. At zero bits the preceding test is vacuous.
An unresolved reference is disclosed, receives no success credit
and blocks any positive blanket claim over the panel. Never replace
a case or supply an unverified gain.

## Matched single proposals

Give all actors the same **certified minimum depth**. This is
privileged information. The purpose is to measure construction at
a tight budget, separating it from deciding the budget. No reference
numerator, terminal cost, proof tree or successful coordinate vector
is an input to an actor. Construct the real optimum and its local
geometry before resolving the reference. The primary model receives
only the conditional frame at the supplied gain. It proposes one
integer vector with s rounding steps and checks the complete signal
once. No outside search, extra measurement, model update or selection
of the best seed at test time is allowed. The exact chart guarantees
the moments. Success requires meeting the weighted bound too.

The [140 policies](../algofoundry/round_trial.py) are as follows.

* Eighty neural actors comprise four checkpoints plus 12 alternative
  fits per seed, at five seeds. The [training protocol](rounding-training.md)
  fixes all modes. Use seed 101 at step 288 as the deployed model.
* Ten deterministic rules on the conditional frame use first coordinate,
  least or greatest variance, least or greatest standardized displacement,
  a pairwise vote, total or maximum pairwise disadvantage, and maximum or
  total two-step discrepancy. Four other quadratic controls use the
  pilot slack-weighted covariance with smallest variance, first index,
  most exposed coordinate, or a damped shift. The last direct rule
  independently rounds the real interpolant. The [code](../algofoundry/round_controls.py)
  uses the inverse map from the free samples. This avoids a numerical
  normal-equation solve. Near ties can differ from early exploratory runs.
* Three more variants of the smallest-variance quadratic rule remove
  the dual tilt, remove the slack weighting, or remove both. In the
  notation of the pilot set d to zero only in the numerator of the
  mean shift, only inside the weight W, or in both expressions.
  The primary learner uses the endpoints on the incident lines.
  It has no signed dual vector input. These controls isolate the use
  of the signed dual in the quadratic competitor.
* For a representation control, repeat smallest variance, pairwise
  vote and seed-101 initial and final learning in the ordinary monomial
  coefficients of the free quotient, omitting coefficient p for a
  missing sample. Apply the same integer change of basis to the mean
  and covariance. This uses the same real signals with a different
  assignment order and different candidate integers. Include the
  transformation in method time.
* Three short programs use the deterministic weight vectors learned
  after one, two or three stages of finite program search. A memory
  comparator uses five nearest action descriptions from the same source
  graphs. Its target is the action's excess expected loss under a uniform
  random continuation. Quantize squared distances to seven decimal places
  and break ties by source order. Count every distance and report any
  match below $10^{-12}$ in unrounded squared distance.
* Thirty further neural policies test the [joint cue](rounding-joint.md).
  Use four joint checkpoints and two final controls per seed. Four fixed
  interventions defer coordinates whose provisional rounding changes
  when fixed last. Use first index, least variance, pairwise vote and
  the primary seed-101 policy as the respective secondary priorities.
  These are distinct algorithms with an extra inverse and conditional
  calculations. Their successes never count toward the plain actor.

For r remaining coordinates the learned scores process r action rows
and $r(r-1)$ oriented pair estimates. At the last coordinate simply
round. A complete neural proposal therefore costs $s(s+1)/2-1$
score rows, $s(s+1)(s-1)/3$ pair estimates and one signal test.
Other rules can do less work. Timing and memory activity are secondary
outcomes. Do not interpret an equal number of proposals as equal
CPU cost.

## Decisions fixed before testing

For each family compare the number of successful proposals across
all 105 grids. Require strict superiority for a win. Do not use
quality among failed formulas to break ties. Report paired
improvements and regressions. Show results by profile, degree,
surplus, and on the subset with either a new degree or new
dimension. These are dependent deterministic comparisons. Do not
treat seeds or the same grid under multiple profiles as independent
samples of a population.

* **Transfer** requires the 288-update primary policy to beat
  initialization and 96 updates at every seed in each family.
  **Feedback specificity** adds strict superiority to scrambled
  edges at every seed in each family.
* **Accumulation** additionally requires beating repetition,
  last-stage-only, reordered batches and reversed stage blocks
  at every seed in both families. **Monotone progress** separately
  requires each successive checkpoint to beat its predecessor
  in both families at every seed. These are stringent conjunctions.
  The repeated and last-only controls match updates, with different
  case diversity and numbers of scored actions. A positive result here
  alone would not establish independence from training work. Shuffling
  and reversing preserve action counts and measure stream order.
* **Superior construction** requires beating all eighteen fixed
  single-proposal rules, the four raw-coordinate comparisons, the four fixed deferrals, all three short
  programs and memory plus the corresponding evolutionary and linear
  fits at every seed on both families. Evaluate this independently
  of the earlier checkpoint comparison.
* **Added value of the joint input** requires that refit to beat
  the original, blank and shuffled-input fits at every seed on both
  families. The fixed deferrals are additional competitors. Do not
  promote this refit to the primary model if the primary criterion
  fails.

## Eight attempts and complete solves

Use [the budgeted agents](../bench/round_agents.py) on the same grids.
Give each eight complete proposals and report cumulative successes at
1, 2, 4 and 8. Count repeats of a final signal. Random search draws
distinct orders without replacement. A fixed portfolio uses eight
predefined rules. Six tree agents use the same exploration formula
with uniform, initial, middle, final, short-program or vote priors.
At an order prefix, choose the first maximum of mean reward plus
$1.4p_j\sqrt{1+N}/(1+N_j)$, with zero empirical reward before a visit.
N is total visits to the prefix. Exclude a child once every suffix
has been tried. The reward at normalized excess r is $1/(1+r)$.
Neural priors use softmax at temperature two. Short-program and vote
priors mix half the preferred action with half uniform. No hidden full
proposal is free. Store every order, numerator coordinates and cost.
Credit an advantage at eight only if the final prior wins against
every other agent in both families. These are specialist search
agents. There is no general-purpose frontier agent in this panel.

Time three interleaved fresh complete solves with the known depth
**withheld** on every standard-profile grid with seven free entries.
Construct a fresh request before each timed solve to prevent cached
geometry or columns carrying over between methods. Load models
outside the timed loop. Include construction of the
optimum and the exact polytope. At each dyadic gain with nonempty
integer coordinate ranges, a hybrid may make one attempt before
falling back to exact corner slicing at that gain. Record each attempt. The complete solver rechecks the exact
moments and noise of each proposed vector before trusting it. The
hybrid clock includes this second check of the same vector. The
single-proposal panel executes just the initial check.
Test the seed-101 primary, initialization, short program, vote,
slack-weighted quadratic, joint refit and fixed deferral with vote.
Pure slicing uses corner, shortest range then span, or the frozen
338-weight section model. Verify successful formulas against the
independent proofs outside the clock. Compare completion counts first
and sums of per-grid median full CPU times on common completions.
Record elapsed time too. Claim a speed advantage only if the primary
hybrid completes every timed case and beats all three pure solvers
and the fastest fixed hybrid on each family. The fixed hybrids
are the vote, quadratic and vote with deferral. Time spent producing
independent lower proofs is outside these solve times.

Separately try [HiGHS](../bench/round_milp.py) with one numerical
thread and 2,048 nodes per gain with a nonempty projection box.
Check returned integer numerators exactly. A numerical infeasibility
status cannot prove the threshold. Report discrepancies, time and
calls. This comparison is outside the matched proposal budget.

## Independent analytic prediction

After freezing the policies and protocol, also test the
[missing-sample theorem](missing-law.md) on the two-free-entry
family at every integer width 4 through 2,051, continuing $N=2^r+4$
to r=13 and $N=3\cdot2^r+4$ to r=12. Widths 4 through 6 are the
previously exposed fixtures. This is a separate mathematical test.
It never enters a neural score. Record all finite discrepancies
with the eventual equalities. The limiting distribution is a
prediction for growing bands. Do not treat any finite transition as
a proof of onset. Compare cumulative acceptance fractions at the
actual dyadic gains, normalized by the lower band endpoint raised
to power 5/2. Use the [rank algorithm](missing-algorithm.md)
and recheck every answer by direct sorting and subgradients. Compare
three interleaved solves at the powers of two shifted by four for
r=4 through 13. Through r=10 also use sorting at every real-profile
median while keeping the same outer search. The timing comparison
isolates that implementation change.
