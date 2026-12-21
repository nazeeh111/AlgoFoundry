# Frozen test of a learned error distribution

Use the public Git revision containing this complete protocol,
trained weights, code and fixture evidence as seed. Record that
revision before observing either substantive panel. Subsequent
repairs must preserve the original trials and document the effects.

## Prior exposure

Every earlier univariate derivative, aggregate, change and gap case
is now exposed. The [ordering study](rounding-results.md) remains
evaluated using its own earlier freeze. Its 210 cases become training
material for the new model. Only implementation fixtures through
degree two have been used in the two new signal spaces. The final
task distributions and application classes were designed by the
researcher. This is not a blind contest on unknown specifications.

The [first two pilots](adjacent-model.md) used the 192 earlier
derivatives for fitting and 60 forecast and sum cases for comparison.
The subsequent constrained 32-weight pilot on those same sets was
weak. With a mixed objective it began at 164 of 192 and 44 of 60,
and finished at 164 and 43 after 192 updates. Feasibility-only
training finished at 165 and 43. A fixed symmetric rule at scale
.75 on all pending phases reached 163 and 47. The final study retains
the mixed objective to test the effect of a larger and more diverse
experience stream. A gain over random initialization alone does not
establish superiority to the physical rules.

## The model and the training stream

Use the [eight-component law](../algofoundry/marginal.py) with
three free magnitude coefficients and one mass logit per component.
The coefficients are passed through softplus, the logits through
softmax. Predict the normalized sum of absolute errors using a
symmetric shock with these marginal probabilities. At each decision
commit the integer with smaller predicted cost. Round the difference
to six decimal places, resolving ties in favor of the nearer integer.
The final coordinate is always nearest. The conditional means used
for the integer updates are rational. Reading observations for scores
are rounded to seven decimal places.

Training fixes a minimum gain for each previously exposed problem
and [expands every path](../algofoundry/marginal_source.py).
All success labels and the best-continuation loss differences are
computed with the original signal budgets. Source families and
counts, in order, are 192 derivatives, 30 forecasts plus 30 sums,
and 105 changes plus 105 missing readings. The stages therefore
differ in both diversity and state count. In each stage partition a
seeded permutation into batches of six. Draw fresh permutations
of the batch list until 96 updates are available. Use Adam at .04
without resetting the moments between stages. The initial random
weights and schedules depend on the [training seed](../algofoundry/train_marginal.py),
not the evaluation revision. Report all seeds 101, 211, 307, 401
and 503. Deploy seed 101 at 288 updates.

The 60 fits comprise the original, random reversal of the sign
of each fixed node's feedback, repetition of the first stage,
repetition of the last stage, reversed blocks, shuffled stage
assignment within step, removal of the separate next-pivot feature,
removal of both phase inputs, uniform prefix occupancy, feasibility-only loss,
excess-only loss and evolution. Repetition reuses that stage's
batch sequence exactly. The two input ablations also mask those
inputs during inference. Removing the separate feature F retains the
next displacement inside the aggregate P. When only one coordinate
remains they are mathematically identical. This tests whether it helps
to expose F separately. The second ablation removes both P and F.
The residual and uniform scale still contain physical information.
Evolution uses 36 generations, eight
opposite-paired proposals scored on one batch in each group of
eight updates. It moves 80 percent toward the mean of the best
two. This matches batch evaluations and not necessarily the number
of distinct cases, actions or CPU seconds.

## Final cases

Use the complete product of two [signal families](prediction.md),
six degree levels, four through eight free coordinates and three
profiles. This gives 90 cases per family. Denote the zero-based
level by l and the number of free coordinates by s.

* In the cycle family take degree $k=2l+4$, phase drift degree
  $\lfloor k/3\rfloor$, period two and target time minus one.
  In the shifted profile use period three and target minus two.
* On the surface take $k=l+3$ and predict $(-1,-1)$ or, in the
  shifted profile, $(-2,-1)$. Extend the triangular grid one site
  at a time. Sort the admissible boundary lexicographically. At
  step i select position i's byte of the SHA-512 digest of
  `revision/array/l/s` modulo the boundary length. Index from zero.
  Use the same sites for all three profiles.
* Standard and shifted observation bounds are one. The unequal
  profile keeps the standard target and uses one error bound per
  reading in observation order, eight plus the corresponding byte
  of SHA-512 of `revision/kind/l/s/errors` modulo 13. Here kind
  is `cycle` or `surface`. Use ASCII and plain decimal parameters.
  All budgets permit one percent excess over the real optimum.

Before computing the reference depth obtain the optimum and the
initial conditional frame. Fix the exact minimum via the signed
half-line solver, capped at 4,096 continuous child problems in all
and 80 fractional bits. Require independent verification for every
successful reference. Unresolved cases remain in the denominator
with zero successes for all actors and block a positive overall claim.
No replacement, resampling or numerical infeasibility certificates
are allowed.

## One terminal observation

Give each method the true depth and one terminal numerator with one
exact test. Count success only if both the moment constraints and
the exact weighted noise inequality hold. There are 120 actors.

* Seventy-five distribution actors use four checkpoints of the
  primary fit and the eleven final controls for each of five seeds.
* Twenty-eight fixed rules include the fractional residual, its
  coordinate interval lower bound, seven fixed multipliers of each
  of the three measures of uncertainty, the distance to the current
  integer, summed squares, current square plus largest pending square,
  sum of magnitudes and largest magnitude. See the exact
  [observations](../algofoundry/adjacent_signals.py). The later
  marginal displacements in these last rules are standardized by
  the ratio of current to pending conditional standard deviation.
  The features clamp at eight. Duplicate monotone scores are omitted.
  The interval floor sums $(|y_i|-d_i)_+(1-\gamma_i\operatorname{sign}y_i)$
  over readings, with $d_i=\sum_j|B_{ij}|$ over pending innovations
  except that the last contributes only half its absolute magnitude.
* Four ridge-penalized linear rules use the 30 pilot features at
  penalties .01, .1, 1 and 10, with 15 Newton steps each. A memory
  actor compares the difference of those 30 features to all previous
  binary decisions after per-feature root mean square scaling,
  floored at $10^{-6}$. Sum the signs of the five nearest training
  preferences using squared distance rounded to seven decimals and
  source order for ties. Count comparisons and queries with at least
  one squared distance below $10^{-12}$. Include the 128-weight
  derivative-only phase pilot after 192 updates.
* Eleven older ordering actors use first, smallest, tournament,
  total penalty, worst penalty, four checkpoints of the 414-weight
  seed-101 model, the joint variant and the learned sparse rule.
  They do not use the new distribution, and round only to the
  nearest integer. Smallest variance reproduces the nearest-only
  reference. The code retains both labels for the two interfaces.

The pilot contrast is the nearer observation vector minus the other.
Its first two entries are residual and interval floor. Next are
**21 hinge increments**, excluding the residual, in the order U, P,
F crossed with multipliers .25, .5, .75, 1, 1.25, 1.5 and 2. The
standalone hinge rules add the residual. The other seven features
are the displacement, summed squares, log of one plus summed squares
divided by current variance, current square plus the largest pending
square, summed magnitudes, maximum magnitude and its square.
Displacements divided by relative scale are clipped at eight and
rounded to seven decimal places before those sums. At the end round
each feature of each branch to seven decimals before differencing.
For a standalone physical rule, round the five individual reading
inputs to seven decimals before summation instead. A positive
difference in predicted costs after rounding to six decimals selects
the other branch. A tie selects the nearer integer. For retrieval use
the near-minus-other contrast standardized without centering. Equal
distances are ordered first by stage and then by filename, tree depth
and binary path with nearer before other.

New actors evaluate two continuous moves at each of $s-1$ positions,
then round the last position. For a physical rule each move computes
one partial reading vector and the sensitivities to remaining phases.
A fractional move can happen to have an integral continuation at its
center. The penultimate choice can encode information about both final
phases. Count the continuous computations openly. No hidden full
terminal test or complete tree from the test problem is available.
The [trial](../algofoundry/marginal_trial.py) records setup, per-method
costs, each terminal vector in chart coordinates and its exact price.
Only training and the retrospective reachability audit may expand
all alternatives.

## Eight terminal observations

Give each of ten agents eight tested numerators at the same minimum
depth. Keep repeats and report successes by 1, 2, 4 and 8. One draws
distinct binary paths uniformly without replacement. A portfolio
uses the fractional residual, phase .75, first pending 1.25, uniform
.5, squared cost, current square plus largest pending square,
peak and nearest. Eight agents search the binary
tree. Use uniform probabilities, residual, phase .75, squared cost,
initial, 192 and 288 updates, or ridge .01 as priors. Each estimated
pair of nonnegative costs gives a logit of 16 times the difference
of their log-one-plus values. The ridge actor uses the raw linear
contrast. Clip nonzero logit magnitudes to $[10^{-5},14]$,
preserving the single-proposal preference and assigning a half
probability on a tie. The uniform tree always uses a half.

At each prefix choose the nonexhausted child maximizing its average
reward plus $1.4p_j\sqrt{1+N}/(1+N_j)$, using zero average before
a visit. Round to 12 decimals and choose the nearest child on a tie.
Use reward $1/(1+r)$ for normalized excess r. Evaluate priors only
on the first visit to a prefix within that agent and case. A child
is exhausted once all possible suffixes have been tried. For four
free coordinates these agents exhaust the available eight paths.
The portfolio can repeat terminal filters. The other agents cannot.

Count decision visits, distinct proper prefixes, prior constructions,
scored comparisons, terminal calls and distinct terminal choices
separately. A tree creates a distribution once per distinct prefix.
Uniform distributions involve no model comparison. The portfolio
scores at each visit. Random paths make no score or prior calls. The
cost ledger distinguishes real geometry, the minimum solver,
independent proof verification, the response map and policy calls.
In the exact solver, `fixed_children` counts child minimizations
with no coordinates free, while `integer_witnesses` counts returned
integer formulas. An integral optimizer can be found before exhausting
all free coordinates. Proof verification is timed separately.

## Evaluation rules

Count successes separately on both families. Show all checkpoints,
profiles, degree levels, dimensions, paired wins and losses, CPU and
elapsed time, exact lower proof and search work, duplicates and
memory overlap. Distinguish calibration at the supplied gain from
the cost of discovering the gain. The equal resource is the number
of terminal tests. The costs of a physical rule, a learned score,
retrieval, analytic arithmetic and exact certification differ.

* Transfer requires beating both initialization and 96 updates
  at all five seeds in each family. Feedback adds the scrambled
  counterfactual comparison everywhere. Accumulation additionally
  requires winning over first-only repetition, last-only repetition,
  reversed blocks and shuffled stages. Monotonicity separately
  requires a strict improvement at each checkpoint at every seed
  on both families.
* Superiority requires all five final primary actors to beat
  every fixed single rule, memory, all four ridge rules, the phase
  pilot, all earlier actors and the corresponding evolutionary
  fit on both families. The joint feature test requires
  beating both physical input ablations everywhere. Report simpler
  positive subcomparisons without changing these criteria.
* A search advantage requires the final prior to win strictly at
  eight proposals over every other agent in both families. Report
  paired differences at the earlier budgets too. No CPU speed claim
  follows automatically. Count the single-shot and multishot
  comparisons separately.

No policy selection or new weight updates are permitted after the
evaluation starts. Any later algorithm on the exposed data must be
identified as exploratory. These are specialist agents, with no
general-purpose external model in the matched panel. The grids are
related deterministic cases. No independence assumption about cases,
profiles or seeds is used.
