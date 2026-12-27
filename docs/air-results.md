# Does experience choosing experiments transfer to a different job?

A policy learned to choose the next numerical filter to try. We then
froze its weights, gave it anonymous lists of proposed compression
programs, and let it test them with one bit of feedback per experiment.
It saved 60 trials against a shuffle. **It lost by 67 trials to an
adaptive agent.** The final training update saved four trials over its
predecessor. That difference changes sign under alternative tie orders.

[Protocol](air-plan.md) · [Registration](../results/experiment-order/registration.md) ·
[Weights](../model/trial-order.json) · [Full table](../results/experiment-order/comparisons.csv) ·
[Raw first run](../results/experiment-order/study.json) ·
[Independent replay](../results/experiment-order/study-check.json) ·
[Exact lower bound](../results/experiment-order/certificates-check.json) ·
[Shared tie analysis](shared-ties.md)

## What was held out

The first six months of the [public data](../data/air/README.md)
were used to develop a lossless coding experiment. They gave an
adverse pilot. The later 42 months were held out for the public
protocol, from September 2013 through February 2017. There were
504 distinct PM2.5 series and 274 dew point series after merging
identical station records. The calendar and data types were known.
The transfer target was one coding task with two signals. It is
different from [training on numerical filters](experiment-order.md).
The list interface and the family of inner policies stayed fixed.

In each month and signal, the inner learner chooses a compression
policy from the 96-sample summaries. A single binary experiment
reveals whether one predictor's full frame meets the announced
threshold for one series. The outer policy chooses which experiment
to conduct next. All actors have to certify exactly the same
inner program, including ties. This experiment measures the cost
of discovery. Every correct ordering attains the **same final rate**.
Neither the compiler nor the rate criterion was invented by the model.

[Independent serialization](../verification/air_frames.cpp) verified
all 24,896 complete frames. The driver saw 4,014 distinct
series-program proposals in the compiled charts. There were 84
episodes and 45 actors per episode. Calibration priced every
predictor, even if the actor never queried it. The ranking procedures
saw the corresponding verdict only upon purchase. No feedback
carried between episodes. There was no weight update on the study.

## Fixed decision rules and results

The final policy is `direct-4`. Each successive direct update added
another source family. Here $p$ is the exact one-sided sign-flip
tail for savings **by the final policy**, separately over 42 months.
Zeros remain in the distribution. Triples combine consecutive
groups of three months, yielding 14 blocks per signal. The randomization
calculation assumes that conditional on the absolute differences
the null distribution is invariant under independent sign changes
for each month, or for each three-month block in the sensitivity
analysis. Exchangeability by itself would be insufficient. Seasonal
dependence makes sign invariance uncertain. Counts and bounds
apply to this fixed dataset without that assumption.

| Actor | PM2.5 | Dew point | Trials | Monthly $p$, PM / dew | Triples $p$, PM / dew |
|---|---:|---:|---:|---:|---:|
| Adaptive impact | 1,295 | 496 | 1,791 | 0.99994 / 0.97902 | 0.99976 / 0.95850 |
| First-position rank | 1,346 | 511 | 1,857 | 0.56758 / 0.55876 | 0.55579 / 0.54956 |
| **Direct 4** | **1,347** | **511** | **1,858** | — | — |
| Direct 3 | 1,353 | 509 | 1,862 | 0.26215 / 0.93750 | 0.30469 / 0.87500 |
| Direct 2 | 1,350 | 512 | 1,862 | 0.41540 / 0.50000 | 0.41089 / 0.50000 |
| Direct 1 | 1,352 | 519 | 1,871 | 0.34404 / 0.04883 | 0.32617 / 0.01562 |
| Pilot-winning feature | 1,360 | 525 | 1,885 | 0.21588 / 0.08731 | 0.21155 / 0.09937 |
| Shuffled labels | 1,363 | 537 | 1,900 | 0.19827 / 0.00831 | 0.16492 / 0.02246 |
| Shuffle | 1,379 | 539 | 1,918 | 0.03948 / 0.00404 | 0.03857 / 0.00586 |
| All historical labels, predictive | 1,392 | 535 | 1,927 | 0.01363 / 0.01717 | 0.00647 / 0.00781 |
| Coding pilot, predictive | 1,398 | 532 | 1,930 | 0.02292 / 0.03631 | 0.01587 / 0.04102 |
| Purchased labels, predictive | 1,405 | 530 | 1,935 | 0.00500 / 0.03023 | 0.00269 / 0.02930 |
| Reversed scores | 1,405 | 534 | 1,939 | 0.01063 / 0.05632 | 0.02466 / 0.03186 |
| Batch | 1,533 | 581 | 2,114 | <0.00001 / <0.00001 | 0.00006 / 0.00012 |

**All three preregistered decisions failed.** Superiority to the six
specified controls required a positive saving with $p<0.05$ against
each, on each signal. The agent lost to impact on both. It did
not pass against the pilot winner `up-09`. The cumulative decision
also required passing against all three earlier checkpoints.
Dew point alone got worse from stage three to four. The strongest
claim required beating the entire panel, including `up-11`, the
single first-position rank feature that edged out the final weights.
That feature was selected here for discussion after scoring. No new
primary comparison was declared.

The direct objective reduced trial counts against both predictors
trained on the same numerical domain. The direct policy beat the
shuffle in 19 PM2.5 months, lost in 12 and tied in 11. It won 17
dew point months, lost five and tied in 20. The corresponding
comparison with impact gave 9 wins, 28 losses and 5 ties on PM2.5,
and 10 wins, 18 losses and 14 ties on dew point. The [full
table](../results/experiment-order/comparisons.csv) gives every
contrast with integer tail numerators in both directions, denominators,
zeros and costs. These are descriptive comparisons without a
multiplicity correction. No inference uses a pooled signal test.

## Why the search agent won

The following investigations are **retrospective**. Using all
answers, solve the [exact evidence problem](trial-certificates.md).
It costs at least **1,601 observations** to determine the same
optima and canonical programs with the survey's independent unknown
bits. Explicit hindsight orders attain this bound. The
[proofs](../results/experiment-order/certificates.json) contain
977 obstructions, checked by independent minimization. Terminal
programs demand 929 observations, of which 726 are successes. Another
672 rejections are needed to eliminate alternatives. The proof treats
undisclosed program prices as independent unknown verdicts. A search
that could reason directly about the residuals would have different
information.

| Signal | Minimum | Final excess failures | Final excess successes | Impact excess failures | Impact excess successes |
|---|---:|---:|---:|---:|---:|
| PM2.5 | 1,135 | 143 | 69 | 101 | 59 |
| Dew point | 466 | 21 | 24 | 9 | 21 |
| Total | 1,601 | 164 | 93 | 110 | 80 |

Impact paid for 54 fewer failures beyond the lower bound and 13
fewer successes outside the final program. This is a count
decomposition. It does not identify which individual rejections could
be removed without changing the rest of the trajectory.

To measure the possible effect of a different tie rule, let each
episode have a completely arbitrary ordering of proposal IDs, fixed
throughout the episode and **shared** by both policies. Keep scores,
fit ties and inputs unchanged. Two [independent calculations](shared-ties.md)
establish that the impact agent saves **65 to 74** experiments
against the last direct checkpoint. Every integer in the range is
attainable. Thus the choice of tie order cannot account for its lead.
In contrast we exhibit orderings where the last checkpoint saves 16
or loses 20 against its predecessor. These two orders are
counterexamples to robust dominance. They need not be extremal.

## Cost in computation and in labels

The [recorded clocks](../results/experiment-order/costs.json) are from
a busy shared machine. Entries sum measured intervals and exclude
idle gaps, restarts, compilation, independent rechecks and the cost
of developing the algorithms. Stages ran concurrently with other work.
The [restart record](../results/experiment-order/restart.json) lists
57 completed evaluation episodes before a host restart and 27 new
ones after it. The second log covers all 84, including those checked
and reused. The resumed run checked and retained
the existing pairs of trajectories and timings under the same
registration. This chronology comes from the operator's log.
The public archive by itself can establish internal consistency
and replay every outcome, but cannot certify the time of first
access or exclude a hidden run. The logs exclude interrupted
work for which no complete receipt survived. These are measured
components of discovery cost, not a full utilization bill.

| Component | CPU seconds | Sum of wall seconds |
|---|---:|---:|
| Four direct updates on precompiled numerical data | 115.714 | 3,917.585 |
| Study data load and schedule compilation | 2.612 | 89.877 |
| Full coding calibration | 83.717 | 3,333.401 |
| Panel setup | 0.051 | 0.181 |
| All 45 agents | 15.212 | 611.503 |
| Of which, direct 4 | 0.301 | 10.733 |
| Of which, impact | 1.097 | 45.294 |
| Hindsight certificate construction, episodes | 1.634 | 62.735 |
| Shared tie search, episodes | 2.271 | 94.501 |

The impact agent simulated 10,601 failures in addition to its actual
queries. It paid about 0.796 extra CPU seconds over the direct policy
in return for 67 fewer trials. If both agents ran online on identical
hardware, charged a constant additional CPU price for each experiment,
and amortized training and setup completely, the crossing point would
be **11.88 ms per query** on these measurements. Real calibration
evaluated every frame, so no such online time saving was realized.
All direct updates together took much more CPU time than the
difference in inference cost for this workload.

## Reproduce from the public repository

After installing the verification requirements, run

```sh
python3 -I tools/air_lock.py history
sh tools/check-order.sh study
sh tools/check-air-certificates.sh train
sh tools/check-air-ties.sh train
python3 -I tools/air_summary.py
```

For a ZIP without Git history use `check` in the first command.
Appending `train` to the second command rebuilds calibration and
all policy trajectories in a fresh directory. Source fitting and
control reconstruction are described in [experiment order](experiment-order.md).
The test's hash ordering comes from the [first public
revision](https://github.com/nazeeh111/AlgoFoundry/commit/a7430c2baf2ee0556265918f049e21a30f90cd83).
The Git compatibility correction used to seal the registration came
before any study calibration. The [record](../results/experiment-order/registration.md)
specifies its exact scope.
