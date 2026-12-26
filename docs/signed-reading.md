# The worst original fit beats even the best possible switched start

The [registered test](signed-plan.md) passed on **both new families**.
Retraining with a stronger verifier saved 32 reads on the historical
source, yet every switched optimum increased aggregate cost on wave
and spectral measurements. Using the same enlarged library at
deployment, the selected refit used **7.78%** more weighted reads
on waves and **8.82%** more on spectra. Every question still received
a correct answer.

[Public seed](https://github.com/nazeeh111/AlgoFoundry/commit/54dc7d42fd8fb83e364edb9a18610c03c7adedd6) ·
[Full results](../results/signed-reads/summary.json) ·
[Independent audit](../results/signed-reads-check.json) ·
[Timing data](../results/signed-reads-time) ·
[Learned response map](proof-map.md)

## Testable prediction

The [exploratory calculation](stronger-results.md) found that two
mathematically valid proof rules, $U$ and $L$, together change the
first action learned on 2,160 historical proposals. This is true for
any subset of 51 other optional rules, including all of them.
Every switched optimizer reads the wide average first, then if
necessary either the half or three-quarter step. Every optimum
in the original verifier starts at the half step. The source
calculation does not stipulate how well these choices transfer.

Before generating the new cases, we fixed the input laws, budgets,
certificates, optimizer and decision rules. A separate pilot exposed
the domain equations and showed a gap for the primary bound on 24
unscored tasks. The scored panel has 64 instruments with three error
and target profiles for each of two systems. The wave measurements
use two initial time slices and rational evolution. The spectral
measurements have signed triangular periodic gains. The actual
integer formulas all use a common independently certified depth
per task. Every binary path at that depth contributes to this study,
regardless of what a search agent might submit.

## The certificate

Give a switched program the full library and allow it to see each
path's best future continuation after the required first purchase
and the two possible second purchases. It still needs to buy all
readings of some proof, or twelve readings if no proof fires.
The [lower bound](../algofoundry/read_shift.py) even lets it choose
which second reading to take with hindsight on each individual path.

The other side is an exact maximum over all training-optimal base
programs. For each tied threshold gap consider every possible split
of the target values. Optimize the two suffixes to maximize target
cost subject to optimal training cost. The comparator must commit to
a single program for the whole family. Giving it extra proofs later
can only lower this worst cost.

| Equal task weighting | Wave | Fringe |
|---|---:|---:|
| Minimum over original training ties | 98,676 | 99,920 |
| Maximum over original training ties | 98,679 | 99,970 |
| Lower bound for all switched optima | 106,318 | 108,413 |
| **Certified penalty** | **7,639** | **8,443** |
| Selected refit with enlarged library | 106,354 | 108,733 |

Each column has total mass 49,152. A task with $h$ decisions gives
each path weight $256/2^h$. The original optimal gap allows four
different partitions on waves and one on fringe. On fringe, even a
single partition permits 50 reads of variation through suffix ties.
Subtracting the maximum from the lower bound gives the unavoidable
aggregate cost of the learned first moves. The positive gaps on both
families meet the primary decision rule. This comparison requires
no sampling model and does not apply to every path individually.

## Secondary contrasts

| Strategy | Wave | Fringe | Raw wave | Raw fringe |
|---|---:|---:|---:|---:|
| Original order with either library | 98,676 | 99,920 | 46,230 | 46,651 |
| Refit with enlarged library | 106,354 | 108,733 | 50,177 | 50,747 |
| Balanced with enlarged library | 98,603 | 99,943 | 46,192 | 46,661 |
| Analytic with enlarged library | 98,514 | 100,588 | 46,139 | 46,901 |
| Fixed oracle with original library | 103,551 | 101,709 | 48,123 | 47,283 |
| Fixed oracle with enlarged library | 100,334 | 101,367 | 47,253 | 47,211 |

The fixed oracle chooses a permutation separately for each task
after seeing every path. It must keep that same order across the
task's paths. An exact subset optimization gives its best cost.
Raw counts give greater influence to tasks with more paths.

On wave, the refit increased cost on 157 tasks, decreased it on 21,
and tied on 14. On fringe the counts were 172, 13 and seven.
Combine profile differences within each instrument. The sign tests
below assume independent fair signs under the null. A pass requires
both lower total cost for the original and a one-sided exact
probability below 0.05 on each family separately.

| Comparator with the original order | Wave favorable / unfavorable blocks | Tail | Fringe favorable / unfavorable blocks | Tail |
|---|---:|---:|---:|---:|
| Refit, both use full library | 61 / 3 | $259/2^{64}$ | 64 / 0 | $2^{-64}$ |
| Refit uses full, original uses base | 61 / 3 | $259/2^{64}$ | 64 / 0 | $2^{-64}$ |
| Fixed oracle, both use base | 64 / 0 | $2^{-64}$ | 53 / 7 | $1.55\times10^{-10}$ |
| Fixed oracle, both use full | 45 / 13 | $3.97\times10^{-6}$ | 46 / 10 | $1.59\times10^{-8}$ |

Each registered directional comparison passed. The first two are
numerically identical here. The original policy read the same
number under both verifiers on each path. These are not independent
replications. Also, on wave, the simple analytic control beat the
original by 162 weighted reads. No comparison selected that policy
after seeing scores.

## What it cost and what was checked

The [independent reader](../verification/signed_results.py) regenerated
every specification and verified the dual certificate, integer
solution and lower-depth exclusion. Across 46,080 paths it checked
552,960 scalars against exact rational curves, found maximum error
below half a tick and counted 3,181 passing formulas. Each verifier
requested the same five direct prices, all on fringe. The reader
checked the fixed optima, every available proof, all tied partitions,
transfer bounds, aggregate scores and sign-flip tails.

The main program used 0.165 CPU seconds to verify with the full
proof library and the switched program used 0.167. Generating the
store including tree expansions took 42.39, and direct pricing
after those expansions took 5.83. An additional 31.86 CPU seconds
went to per-task bounds and fixed oracles and 5.95 to the summary.
Arithmetic, cache behavior and measured clocks need not track
the acquisition metric. This outcome concerns access to existing
forecasts. It does not establish an end-to-end acceleration or
an improvement in the quality of invented filters.

The reading study has its own preregistered endpoint and independent
audit. It does not examine the signed controller results. Use
`sh tools/check-signed-reads.sh train` to rebuild it from the public
reference data and run both checkers.
