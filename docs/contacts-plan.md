# Can a certificate identify a useful training intervention?

This plan concerns **new random perturbations of seven familiar
measurement families**. The [previous cohort](omissions.md) is
exploratory. Its canonical final optimizer became strictly
suboptimal on three deletions, one of which also produced the
best complete retraining score after the missing case was restored.
That coincidence could be specific to this one history.

## Hypothesis

Removing a problem that makes the current optimum fragile can change
what experiments the learner tries next. Retrain without that problem,
then restore it and learn a two-weight combination of the old and
alternative policies. This always includes the incumbent and both
whole endpoints. Optimal training loss cannot increase. We hypothesize
that the procedure finds **more improvements than equally many random
or high-error interventions**, and carries the advantage to different
signals. We will test both claims separately.

## Freeze and population

Use the public commit that first contains this plan and
[the driver](../bench/contact_trial.py) as the 40-digit seed. Only
a separate tiny fixture with 21 training tasks and seven validation
tasks has been generated for this implementation. The earlier
exploratory study also compares additional directions from its 639
omissions. Those measurements cannot change the procedure here.

Generate 18 cohorts independently from the seed and the cohort number.
Strip noise and tolerance from the original specifications and deduplicate
before sampling. Within each family sort by a seeded digest of the
remaining specification. Take disjoint training and validation slices
in that order.

| Family | Train | Validate |
|---|---:|---:|
| Derivative | 40 | 12 |
| Block | 10 | 5 |
| Forecast | 10 | 5 |
| Change | 25 | 12 |
| Missing | 25 | 12 |
| Cycle | 25 | 12 |
| Surface | 25 | 12 |

Each task has an independent deterministic stream of bytes derived from
the seed, cohort, family and draw index. Set noise bounds to nine plus
a byte modulo 23 and the tolerance denominator to 40 plus a byte
modulo 161, with numerator one. The generator fixes the exact encoding.
These are reproducible finite simulations. Geometries can repeat
between cohorts and were part of previous investigations. The 18
cohorts give 2,880 training and 1,260 validation draws. This is a
within-domain test. The diffusion and coded aperture study is separate.

Compute the real optimum and a certificate of least bit depth.
An independent reader checks the certificate before use. Cap each
reference at 50,000 continuous subproblems. An unresolved input
invalidates completion of the panel under this plan. Do not replace
it, choose another salt or change the score. A later technical repair
must be reported and the affected data rechecked.

## Comparisons and resources

Start from the signed forecast each time. Use five cumulative stages
in the [original order](correction.md), three exact updates per stage,
the continuous proposal and the same first-success stopping rule.
No inputs from other cohorts are used to fit parameters. Each arm gets
**three full retrainings**, each starting with an empty log and one
case absent. Use these rules to order candidate omissions.

* **Gap** ranks the loss excess of the incumbent on the final section
  after each deletion, largest first. Prefer a changed canonical
  optimum at equal excess. Settle all relevant ties using the
  original log and additional queries when needed.
* **Error** ranks the incumbent's number of failed attempts on each
  training case, largest first.
* **Random** uses a seeded permutation. Use this same permutation for
  remaining ties in both other arms.

Restore the missing case. For each of the three proposals
independently, fit the two-axis section between the original
model and that proposal on all 160 tasks. Begin with the original
history. When the new coefficients are identical to the old ones,
keep the original. Choose the smallest full training loss. Prefer
the incumbent on ties, followed by the earliest proposal. Report
actual query counts for training, omitted trials and restoration,
including the extra evidence for the gap rule. Shared physical
evaluations and coincident proposals are charged to each arm using
them. The number of slots is matched. Exact query counts, elapsed
time and CPU work need not match.

Generate validation tasks only after training all cohorts. Score
the original fixed rule, baseline learner and each of the three
selected models. Run each in isolation at a common certified gain.
Allow at most two complete proposals and stop at first success.

## Decisions and failure conditions

The endpoint is the total number of failed attempts, equivalent to
maximizing the sum of first and two-attempt success. Report both
success counts, every cohort, ties and actual work. Compare paired
losses at cohort level. A gap advantage on training requires lower
total training loss than **both** error and random. A transfer
advantage requires lower validation loss than both controls and
the baseline, with a one-sided paired sign test below 0.05 against
each, omitting zero differences. Use exact binomial tails. Requiring
all comparisons to pass is an intersection test. These probabilities
use an exchangeable-sign model across perturbed cohorts. They are
descriptive if that assumption fails. Cases within a cohort share
weights and do not supply independent replicates. In particular,
improved training loss alone cannot count as transfer.

No results of this study can be used to select weights or algorithms
for its own validation split. Record negative outcomes and any
missing data. The separate unseen-family panel will retain its
original 46-weight primary model regardless of this study.
