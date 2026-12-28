# Frozen transfer check for a learned signed reduction

This is a prospective test on a new draw, after observing the exact
training result. The mathematical connection between the proposed
test families and the learned formula was deliberately chosen.
The test checks algorithmic reuse, failure modes and attribution.
It is not independent evidence that the model found the mapping
between domains.

The [program](../model/cancellation.json), all [earlier versions](../results/cancellation/training.json)
and the [active histories](../results/cancellation/active.json)
were public before the protocol. No training sees an array or a
curve task in this panel. The designers know the generators,
the formula and the result predicted by mathematics. Two pilot
geometries with four and five binary axes and a public development
set have been used for software checks. No claims of global novelty
or broad model superiority follow from these tasks.

## Freeze and input selection

Use the first existing main-branch commit adding this file as the full
40-character lowercase seed. Check that its remote tip and local revision
agree before recording the seed. The [manifest](../results/reduction/inputs.txt)
and every path it names must be present there and preserved byte for
byte. Run the panel only after the seed is recorded. Keep the first
draw and every failure. A correction must be disclosed separately
without replacing the experimental history.

The [generator and evaluation](../bench/reduction_panel.py) and
[independent verifier](../verification/reduction_panel.py) are frozen.
The development key is `public-development-v1` and uses indices
0, 1, 62, 63 per family. Its ordered input digest is
`ed30692ecbea3ca9fb85a8c001be9b1520da19dab9ccf4d6bfd68408a38dcff0`.
Reject any overlap or duplicate complete physical input in the
scored panel. Check all traces before inspecting the results.
No refitting, leaderboard-based changes or early stopping.
The earlier software-only development set used different curve settings.
The final version above has the same layout cases. Its development
curves and the original curves have all been exposed. The independent
check excludes any identical complete input from either set.

The [registration tool](../tools/reduction_lock.py) records both
revisions, the exact origin, branch and an individual digest of every
input before the scored run. Commit the resulting receipt and seed
to the same branch. The creation command opens an exclusive attempt
journal before the draw. It flushes the initial seed, each generated
specification digest, each completed result digest and the completion
or exception separately. A missing completion record fails acceptance.
A clean reproduction after publication must match the committed
seed to the first protocol revision with full history and check the
journal against the transcript. The seed is controlled by the authors
and is not independently random. This process cannot rule out private
experiments outside the documented procedure.

Generate 64 tasks per family. An independent stream per case draws
integers from the full SHA-256 digest of `seed/family-dd/counter`
modulo the requested range. Case labels have two digits and the
counter starts at zero. Indices 32 through 63 form the shift. Cases
are paired across methods. The complete benchmark is 256 tasks,
including variants with the same underlying response law.

## Layouts

The [array realization](calibrated-layouts.md) defines the public
signatures, six sensor widths, actual row lengths, hidden set,
power-of-two capacity and verified optimum. Each instance has $m=2$
or 4 marks alternating in the first half, then 4 or 6. The number
$k$ of other axes is 7 or 8 in the first half, then 10 or 11.
Draw $m$ distinct marked axes in order without replacement.

* **Sparse** draws one responsive sensor and a signed response from
  $-2,-1,1,2$ at each of $k+1$ orders. Invert the binomial transform
  to build the local traces. This deliberately tests exact cancellation.
* **Diffuse** draws independent local changes uniformly from $-2$ to
  $2$. If an order used in testing has no responsive sensor, replace
  one randomly chosen trace by all ones. This is a control for a
  possible advantage confined to the designed sparse panel.

Each method ranks six physical sensors by predicted absolute response
using settings $(1,1)$. Ties prefer the smaller width. A common group
testing algorithm proposes physical queries and verifies the output.
In direct mode each method gets at most
$m(2+\lceil\log_2\lceil d/m\rceil\rceil)$ target measurements
including one verification. A failed answer uses the same known feasible
fallback. The common bound leaves no allowance for post-failure retries
under this controller. Report actual charges even for early finishes.
In paid mode every method has the same additional allowance of
$6\lceil d/m\rceil$ control readings and can reuse the first successful
sensor of each size locally. Every output must meet the capacity and
every paid-mode output must be optimal.

## Curves

A task gives six candidate vector components, each described by
$n+1$ signed integer changes drawn uniformly from $-9$ through 9.
At $t=q/(p+q)$ choose one component whose absolute change on a
degree-$n$ Bézier curve is largest. This is a maximization problem
with one measured choice, no retries and ties accepted. The scorer
uses exact adjacent reductions. The verifier uses the Bernstein basis.
The six values share a positive normalization, omitted because it
cannot affect the winner.

* **Polynomial** uses unit control weights.
* **Rational** uses positive integer control weights drawn from 1 to
  17. In the raw condition the model sees the original changes. In
  the weighted condition the input adapter multiplies by the public
  control weights. All methods receive both conditions. The exact
  denominator is common to the six candidate components.

The first half uses $n=7,\ldots,12$ with settings cycling through
$(2,5),(5,2),(1,4),(4,1)$. The second uses $n=24,\ldots,32$ and
$(2,11),(11,2),(1,7),(7,1)$. Report the number of exact choices
and the mean fraction of optimal absolute response retained. Round
each fraction down to millionths before aggregation.
After protocol review we paired each setting with its reversal before
registration. The first checkpoint is undefined for $p\ge3$ and then
predicts a tie, choosing the first component. Report the 32 defined
cases and 32 abstentions separately in each curve family. Include
16 applicable cases in each shifted half.

## Comparators and resource accounting

1. Use the frozen program, initial symmetric prior and the first and
   second checkpoints. Include the two word blocks alone, the last
   block alone, reversed blocks and the no-prediction fit. Five of
   these comparisons must agree exactly with the learned output
   because their parameters coincide. Also apply a separate control
   rescaling the two settings to sum to three before evaluating the
   first checkpoint. The algebra predicts that this supplied
   normalization will exactly match the final model. A raw checkpoint
   win must not be attributed to a new capability beyond this control.
2. Compare with a frozen 36-parameter network trained on the same
   73 successful pulse pairs and its rational projection. A third
   method retrieves the closest stored observation by normalized
   position and settings and chains the stored ratios. Circularly shift
   the learned coefficients once as a position control.
3. Include total unsigned magnitude, seeded shuffle and feedback that
   ranks sensors by add-one-smoothed success rates on local controls
   then total magnitude. Without previous controls the last rule
   repeats magnitude. Include direct repeated adjacent summation
   as the exact classical control on correctly represented inputs.
4. Keep the same six candidates, tie rule except for the shuffle,
   verification, group schedule and measurement allowances across
   methods. Coefficient vectors may be cached by their public
   settings. No cached prices or instance records carry between
   cases. Report training, program evaluation and experiment costs
   separately. Use three rotated runs of the [ranking timer](../bench/reduction_cost.py)
   to report median process time and actual ranking invocations per
   method for the two domains. The timer includes building missing
   coefficient vectors. Each method starts with its own empty
   coefficient cache in each run. Query counts are not matched wall time. External
   general-purpose language agents are outside this small exact test.

## Decisions

These criteria are fixed before drawing. Report all, including ties,
even where a strict win is known to be impossible.

* **Exact reuse** requires all direct layouts optimal and all weighted
  and polynomial curve choices optimal. Require agreement with the
  exact classical method on those conditions. Any discrepancy there
  is a failure of the implementation or the stated mapping.
* **Benefit of fitting** requires at least 8 additional optimal direct
  layouts on sparse arrays and 8 additional optimal polynomial choices,
  each out of 64 against both the initial and first checkpoints. On
  each shifted half require a positive difference. Report the
  paired win, tie and loss counts. Against the first checkpoint
  additionally require positive differences on the applicable
  polynomial subset both overall and in the shifted half.
  No equivalence to a randomized
  population or independent real applications is asserted.
* **Lower experimentation cost** requires strictly fewer paid
  readings on sparse arrays than each of the field, neural, snapped,
  retrieval, feedback, magnitude and shuffle controls. Report diffuse
  comparisons separately and every control, including analytical ties.
* **Representation shift** requires a drop of at least 8 exact
  rational-curve choices without the public weighting transformation.
  A loss on raw inputs is negative evidence for transfer without
  assistance. Recovery after the adapter credits the supplied map.
* **Strong cumulative superiority** would require strict improvements
  on both domains against the preceding checkpoint, single-block
  retraining and classical evaluation at the same trial allowance.
  The identical parameters and exact classical solution already rule
  that conclusion out here. The purpose of retaining these controls
  is to identify what the smaller positive findings actually mean.

The [decision computation](../verification/reduction_decisions.py)
verifies equal choices, not just aggregate quality, for identical
fits, the normalized first checkpoint and the specified classical
implementation. It records all paired outcomes.

Only verified frozen histories count. If verification fails, preserve
the first record, investigate and report the failure before interpreting
a repaired analysis.
