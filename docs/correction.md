# Learn when to reverse one decision

[Final weights](../model/correction.json) · [Training inputs](../results/correction-inputs.json) ·
[Histories](../results/correction/fits) · [Independent audit](../results/correction/audit.json) ·
[Proofs](../results/correction/references.json)

An integer filter can have the right algebraic response but amplify the
noise in the readings too much. The learner gets one retry. It estimates
the future noise cost while building a filter, and can use the measured
response of a failed formula to choose the decision to reverse. Its
weights comprise 19 coefficients for selecting an action and 27 for
selecting a reversal. Each is an integer divided by the same positive
integer. The [released file](../model/correction.json) stores them all
in 1,478 bytes with SHA-256
`b4f71a9f991a82c4846c650b5f9dc9a5b24edea0f5e2abf1920700ba73134d78`.

The [previous 180 tests](marginal-results.md) and all earlier line
measurements are exposed. Development included 21 fits of alternative
starting rules, feedback and regularization on 462 historical records,
with comparison on the 180. Two approaches tied at a final sum of
298 successes across budgets one and two on those 180. We chose the
one using the size of each miss and the failed filter's response.
Its first direction was fixed by hand. The training record below
uses a cleaned input list and computes each candidate from scratch.
These numbers measure learning on known problems.

## Fit from the log

Start from the [same conditional geometry](adjacent-model.md). Label
the nearest integer 0 and its other neighbor 1. Keep the automatic
last rounding and the order chosen from the covariance. At one
prefix, each possible next integer induces a partial normalized
signal $y$. For a remaining pivot $j$ let $e_j$ denote its nearest
rounding error at the current conditional mean. Let $B_j$ be its
normalized change in the signal per unit innovation. The dual
direction is $g$. The initial rule minimizes

$$
 \sum_i \big[|z_i|-g_i z_i\big], \quad
 z=y+\tfrac34 e_1 B_1.
$$

Only the immediately following displacement enters this initial
estimate. The signs matter. The earlier distributional law used
magnitudes. Other forecasts use a damped sum, all remaining shifts,
or a floor derived from unresolved sensitivities. Coefficients smaller
than one scale the forecasts. A partial score uses both candidate
observations and may be highly informative near the end. It does
not call the terminal evaluator. A candidate can happen to coincide
with a terminal response, for example if the final rounding error is zero.

The exact [feature map](../algofoundry/two_attempts.py) combines
nine earlier scores with nine forecasts and an intercept. If a cost
is $a$ on branch 0 and $b$ on branch 1, encode
$10^6(a-b)/(0.05+a+b)$ rounded to an integer. The intercept is
$10^6$. A positive dot product selects branch 1. Reversal scores
use the same vector times $1-2c$ for the chosen action $c$, plus
position, remaining count, reciprocal count, action and four
statistics of the actual terminal response. At a structural zero
the sign used in a directional score comes from the tested integer
numerator. This corrects a pilot approximation by floating-point
accumulation. A reversal changes the chosen branch and regenerates
the suffix. Only a failure permits the retry.

At gain $C$, let the real minimum noise be $R$, the tolerance be
$\epsilon$ and the tested integer price be $p$. Define
$z=(p-CR)/(C\epsilon R)$. Acceptance is the exact comparison $z\le1$.
After observing outcomes, estimate each child's price by the best
value of $z/(1+z)$ observed through it. Use a difference only where
both children have observations. For each observed failure, group
other observations by their first divergence. Compare the best
observed prices in these groups to learn which reversal to prefer.
A different suffix can appear on the subsequent attempt. These
comparisons propose directions and have selection bias.

Two ridge logistic fits produce new direction vectors. Both use
penalty one, 15 Newton steps and absolute price gap as sample mass.
A comparison among $m$ observed alternative divergences also divides
that gap by $m-1$. Normalize the directions separately by their
absolute sums and round to units of $10^{-5}$. Fit the two mixing
weights **jointly** using [partial-log optimization](trace-fit.md).
The optimized criterion is total failed attempts, even when the
directions came from continuous prices. A known incumbent permits
abandoning a candidate batch once its confirmed failure count is
strictly greater. Within a tie take the least mixing weights in
lexicographic order. The old model is available at $(0,0)$.

## What the learner actually did

Each stage adds the indicated family and retains all earlier
measurements. First challenge the incumbent with a constant preference
for the farther branch and a reversal based on the distance to the
conditional mean. Next fit and test two successive proposal pairs.
Only the evaluated paths supply prices. The training manifest
contains problem definitions and minimum bit depths. It excludes
terminal costs, labels, numerators and the reference proof trees.

| New experience | Cumulative cases | Distinct filters priced | Total failed attempts at fit | Weight changes |
|---|---:|---:|---:|---:|
| Derivatives | 189 | 514 | 45 | 2 |
| Forecasts and sums | 249 | 695 | 71 | 0 |
| Changes and gaps | 459 | 1,415 | 147 | 3 |
| Cycles | 549 | 1,802 | 187 | 2 |
| Surfaces | 639 | 2,160 | 206 | 0 |

The trainer had 25,468 possible within-task terminal paths across the
639 inputs. It priced 2,160 during this run. These counts exclude the
earlier pilots, the independent calculation of the bit depths and
the controls. The initial CPU measurement was 10.18 seconds for the
fit. Regenerating the 639 reference certificates separately took
11.95 CPU seconds and 40,329 continuous subproblems. The independent
reader checked 5,345 proof nodes, the observed filters and directions
and the optimal weight pair and multiplicity at all 15 steps.
[Raw process and elapsed times](../results/correction/timing)

Three of the old derivative specifications occurred twice. We kept
`0-012`, `1-032` and `1-004` and dropped `0-052`, `1-056` and `2-048`,
respectively. The pairs have identical noise, tolerance and bit depth.
All three duplicates were inside the historical source. The old
experiments retain the original multiplicities. This audit also checked
proportional noise vectors and equivalent rational tolerances.

### Controls

Changing only the direction labels to pass/fail gave 202 failures
from 2,397 prices. Using a combination of binary and continuous
feedback gave 197 from 2,124. Masking the four terminal statistics
gave 206 from 2,470. Reversing the direction labels gave 216 from
2,517. Repeating the fixed direction alone gave 216 from 1,559.
These are costs of learning and final training errors on the same
639 cases. The directions with reversed feedback still faced an
accurate acceptance test. In this run they ended with exactly the
weights of the fixed-direction control. No conclusion about unseen
problems follows from these comparisons.

## Reproduce

Use Python 3.12 with `requirements-verify.txt` installed. Run from
the repository root with one numeric thread. Select a fresh output
directory per run. The first command trains without loading the old
cost archives. The audit uses the separately released references.

```sh
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
python3 -m algofoundry.train_correction --out build/refit
cmp model/correction.json build/refit/checkpoint-5.json
python3 -I verification/correction.py --base build/refit --reference results/correction/references.json
```

To regenerate the inputs and certificates and replay the other fits,
see [the reproduction script](../tools/check-correction.sh).
The [effect of deleting an example](deletion.md) can be calculated
exactly while the scoring directions stay fixed. Repeating the entire
learning process is a separate [experiment](deletion-plan.md).
