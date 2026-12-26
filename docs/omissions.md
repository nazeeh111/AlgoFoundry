# What changes when one training problem is removed?

The [registered historical study](deletion-plan.md) asks two different
questions. Remove a task from the **last optimization**, holding the two
directions fixed. Then remove it from **the entire history**, including
the experiments that taught the generator which direction to try.
Every example was already exposed when these questions were registered.

[Weights and trajectories](../results/omissions/all.json) ·
[Fixed directions](../results/omissions/section.json) ·
[Independent replay](../results/omissions/replay.json) ·
[Times](../results/omissions/time.json)

| On the omitted problem | Original | Last optimization | Full retraining |
|---|---:|---:|---:|
| Changed coefficients | — | 3 | 328 |
| Changed initial path | — | 2 | 33 |
| Changed attempted paths | — | 3 | 44 |
| First attempt succeeds | 517 | 515 | 504 |
| Either attempt succeeds | 555 | 553 | 547 |
| Better loss | — | 0 | 0 |
| Worse loss | — | 3 | 18 |
| Total failed attempts | 206 | 210 | 227 |

All counts have denominator 639. Each column after the first uses one
refit per omitted task. A first success has loss zero, a successful
retry costs one, and a double failure costs two. Thus the full-history
intervention produced 13 first-attempt losses and eight final losses.
Three omissions affected both outcomes. All 18 adverse changes matter
even though 26 other action changes left the binary results unchanged.

## What the last optimization misses

The incumbent has 9,975,977 tied settings in the last two-dimensional
section. Every one of them becomes strictly suboptimal in exactly
three leave-one-out fits, as follows from the [gap identity](deletion.md)
and the checked data. The three identities may depend on tie-breaking.
Ten deletions admit winners with different omitted-case outcomes.
Summing the best omitted losses over tied optima gives 210 and the
worst gives 221. A hypothetical choice that used the omitted results
would have access to extra information.

Across the original 639 inputs, there are 329 distinct coefficient
arrays among the fully retrained models, including the original
coefficients observed in 311 runs. They induce 144 distinct sequences
of attempts. Of the 328 different arrays, 98 have the same observed
behavior as the original on all 639 problems. In a full replay, 43
models improve the original total and 93 worsen it. Those totals
include all the other training inputs and describe in-sample behavior.

| Stage of removed case | Cases | Changed coefficients | Changed attempts on the omitted case | Worse loss |
|---|---:|---:|---:|---:|
| Derivatives | 189 | 107 | 13 | 4 |
| Blocks and forecasts | 60 | 48 | 4 | 1 |
| Changes and missing values | 210 | 133 | 22 | 11 |
| Cycles | 90 | 40 | 5 | 2 |
| Surfaces | 90 | 0 | 0 | 0 |

## An unexpected lead

The three strict cases for the canonical final weights were `1-023`,
`2-041` and `missing-16-08-unequal`. Full retraining after removing
each in turn produced losses 210, 203 and 209 on all 639 inputs.
Removing `2-041` hurts that case. The initial filter fails and the
second succeeds. At the same time the new weights change 177
trajectories overall. On 24 tasks their loss improves and on 21 it
worsens. They give two fewer first successes and five more successes
within two attempts. Their combined loss of 203 is the lowest among
all 639 retrainings. We noticed the relationship after seeing the
results. It motivated a [prospective intervention test](contacts-plan.md).

## Work and verification

The 639 learners requested **1,376,598** distinct measurements summed
over their private histories. Each used between 1,931 and 2,719. All
runs include their common training prefixes in these counts. The
computer reused physical measurements and identical training prefixes
until the removed task would have been encountered. Summing recorded
setup and run times gives 1,210.88 CPU seconds and 4,685.39 elapsed
seconds. The comparison on all inputs, five cold starts and the
separate frozen-section experiment are additional. Execution times
are machine and load dependent. The fixed-section fit and every
deletion were settled with 1,089 observations under the original
capped fitter.

[Verification](../verification/omissions.py) rebuilds the response
models and every fixed-section deletion with a direct table. It
replays the 639 omitted trajectories, recomputes every final
training loss over the retained tasks, and compares every distinct
model on the complete cohort. Each coefficient array is reduced
to a primitive common denominator. The first run of each stage
(indices 0, 189, 249, 459 and 549) was separately trained without
restoring a prefix in a clean checkout of
[the registered code](https://github.com/nazeeh111/AlgoFoundry/tree/d35a85e0b9009ea86cb19e38ef95f317ff721342).
All five records were byte identical. The independent reader verifies
the final behavior and frozen fits. The training command below
reproduces the intermediate optimization histories.

```sh
sh tools/check-omissions.sh
sh tools/check-omissions.sh train
```
