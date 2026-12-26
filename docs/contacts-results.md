# Can a deletion guide the next round of training?

**It helped on training and failed on validation.** A deletion that
changes an optimum can reveal an alternative update. In this experiment
it gave no reliable signal for which update would help on other cases.

[Registered design](contacts-plan.md) ·
[Public seed](https://github.com/nazeeh111/AlgoFoundry/commit/d5eade77ea7d7ba7cb0fe9bfe881b99a8a0397e8) ·
[All cohort records](../results/contacts) ·
[Independent checks and totals](../results/contacts-check.json)

## An equal number of alternative training runs

The [original observation](intervention.md) concerned one group of 639
problems. Here the 18 cohorts start from fresh weights and empty logs.
They draw disjoint training and validation geometries within each
cohort and perturb their tolerances and sensor errors. The seven
families are familiar. A geometry can appear in multiple cohorts.
There are 2,880 training draws and 1,260 validation draws.

Each intervention trains three alternatives independently after
omitting one problem. It then restores that problem, jointly fits
the mixture of the original and alternative parameters, and chooses
by total training loss. Ties favor the incumbent. A gap is the excess
loss of the selected point over the optimum on the same two-dimensional
section after one omission. The other two methods rank by number of
failed attempts and random order. The validation inputs are generated
after training, with a common certified precision and two trials per
agent. A first success ends the search. A problem therefore costs zero,
one or two failures.

| Selection | Training failures | Validation first successes | Within two | Validation failures | Validation trials |
|---|---:|---:|---:|---:|---:|
| Initial forecast | — | 957 | 1,030 | 533 | 1,563 |
| Baseline training | 1,034 | 956 | 1,039 | 525 | 1,564 |
| Gap | **1,021** | 958 | 1,035 | 527 | 1,562 |
| High error | 1,032 | 960 | 1,039 | 521 | 1,560 |
| Random | 1,031 | 961 | 1,040 | **519** | 1,559 |

The training criterion required lower loss than both other selection
methods. The validation criterion required lower loss and a one-sided
paired sign probability below 0.05 against each of three comparisons.
The gap rule failed all three. Most cohort scores tied. These tests
treat the nonzero cohort signs as independent and fair under the null.

| Gap against | Validation wins | Ties | Losses | One-sided probability |
|---|---:|---:|---:|---:|
| Baseline | 2 | 13 | 3 | 13/16 |
| High error | 1 | 13 | 4 | 31/32 |
| Random | 1 | 12 | 5 | 63/64 |

## Work, reuse and verification

| Method | Charged training trials | Training CPU seconds |
|---|---:|---:|
| Baseline | 10,272 | 51.42 |
| Gap | 41,405 | 118.61 |
| High error | 40,812 | 116.42 |
| Random | 41,226 | 115.74 |

Each intervention includes the baseline. Selections overlap. There
were 126 distinct retrainings across the 162 slots, 28 omissions
with strictly positive gaps and 43 extra diagnostic queries. Counting
the baseline once and coincident retrainings once gives 83,196 logical
training trials, including the restored comparisons. Sharing the
outcome cache also across retrainings leaves 12,295 distinct training
task/path pairs summed within cohorts. Cold training histories and the
availability of observations during each fit remain separate.

All training calls together used 205.56 CPU seconds and validation
9.92. Preparing the certified training and validation inputs used
199.06 and 108.59 more. Timings are [recorded separately](../results/contacts-time).
Independent replay is extra. The reference searches gave integer
witnesses for all 4,140 problems. The verifier checked 31,552 proof
nodes on training inputs and 14,745 on validation inputs.

The [reader](../verification/contacts.py) reconstructs each draw,
repeats the [weight updates](../verification/retraining.py), checks
the choices, and rebuilds each test trajectory from the selected
model. The long replay was resumed at completed cohort boundaries,
with each retained result checked against the input and verifier
digests. Run the complete reader with `sh tools/check-interventions.sh cohorts`.
Use `sh tools/check-interventions.sh train` to generate fresh data
and histories, then check both the pilot intervention and these cohorts.
No validation result determined the primary model of the separate
[unseen-family study](field-plan.md).
