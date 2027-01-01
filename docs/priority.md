# When every verifier order agrees

The preregistered [measurement experiment](field-evidence.md)
failed. We then asked whether the particular priority shuffle
explained the loss. It does not. On the 177 primary tasks, pooling
the symbolic examples wins or ties among the 34 registered
methods under **every** choice of common verifier orders. The
proposed worst-family ranking always costs 1 to 10 more calls.

Going back through the lessons revealed an unexpected reversal.
Training on Triangle first saves at least 25 calls over the
untrained planner. Adding Triangle last to the other three
families **costs at least four**. Both conclusions hold for every
priority on this panel. They can coexist because the other learned
weights change which problems are already easy.

This is a retrospective analysis on known tasks. We examined all
15 nonempty combinations of four training families and all 24
ways to introduce them. Selection on this panel cannot certify
a curriculum for future instruments.

[Explore the counts](../results/routed/priority.json) ·
[Paths for 36 expanded policies](../results/routed/priority-paths.zlib) ·
[Path generator](../bench/priority_study.py) ·
[Independent calculation](../verification/priority.py)

## Fixed panel, arbitrary orders

The main metric is the registered loss, the number of paid calls
through acceptance or nine after eight unsuccessful calls. Every
expanded transcript in the comparisons displayed below ends in
acceptance. Across all 10,702 transcripts, 56 for the historical
last-block value model and 208 for historical retrieval reach the
cap without success. Charging eight actual calls for these paths
also leaves those two methods behind the pool on the main set and
behind the highlighted three-family policy on the stricter set.

A verifier tests all required comparisons for the proposed program
and returns the first failed one, or acceptance. Use a separate
arbitrary order for each instrument, shared across methods and
unchanged during the search. For example, if a candidate fails
both 576 and 292, receiving 576 rules out any shared order that
would return 292 first for a second candidate failing both.

The total cost of the symbolic pool ranges from 254 to 261. The
balanced model ranges from 256 to 271. Subtracting the two
intervals would allow the balanced model to win. The extrema
require incompatible priorities. The paired calculation below
rules out such a win. Positive values mean the pool saves calls.

| Competitor | Minimum savings | Maximum savings | Mean savings |
|:---|---:|---:|---:|
| Pool with signed tie break | 0 | 0 | 0 |
| Bucket only | 0 | 14 | 7.85 |
| Balanced model | 1 | 10 | 5.63 |
| Earlier value model with planner | 2 | 17 | 9.32 |
| Trained opening only | 4 | 19 | 11.42 |
| Retrieval with planner | 5 | 10 | 7.28 |
| Signed counts with planner | 19 | 32 | 25.90 |
| Balanced weights without planner | 20 | 42 | 29.05 |
| Common order with planner | 99 | 165 | 128.62 |

Means use independent uniform permutations on the fixed instruments.
The only possible ties are the signed tie-break variant, which always
has the same cost, and Bucket alone. Bucket ties with probability
$25/1{,}492{,}992$ under that law. No part of this calculation uses a
sampling distribution over instruments.

There is a limit to the result. On the stricter cohort of 105
new solution sets, the balanced model still loses 1 to 6 calls
to pooling, but some other agents can win. The late greedy
reference can beat the pool by up to three on that cohort.

## What does each new block teach?

Fit on any subset of the four symbolic families by counting one
hit per training task solved. The four bit values in the downloadable
tables are Drop 1, Exchange 2, Triangle 4 and Bucket 8. Add the bit
values for included blocks. Mask zero uses the simplest shortest-depth
proposal. Mask 8 is the last-only model. Mask 15 is the symbolic
pool. Each of the other 13 is an additional retrospective ablation.
The same planner, tie rules and eight-call limit apply throughout.

The counters commute. The order changes intermediate checkpoints
only. Among 24 possible four-step sequences just one strictly
improves at **every** step for every common order on the primary
panel.

| Newly added block | Guaranteed saving over previous stage | On new solution sets |
|:---|---:|---:|
| Triangle | 25 | 15 |
| Drop | 3 | 1 |
| Exchange | 10 | −2 |
| Bucket | 13 | 6 |

The negative entry means the third step can lose two. No full
sequence satisfies the same strict requirement on the 105 cases.

### A shorter sequence

One route that passes the stepwise requirement on **both** cohorts
is Bucket, Drop, Exchange. We chose to highlight this route after
seeing the results. Its pooled ranking uses 35 training examples
and no signed counts. The guaranteed gains over each preceding
checkpoint are 93, 1 and 5 on the main cohort, and 48, 1 and 2 on
the stricter cohort. The final policy is `subset11` in the tables.
It costs 249 to 255 calls on the 177 tasks and 158 to 161 on the 105.

That policy beats every registered competitor under every common
priority by at least four calls on the main cohort and one on the
stricter cohort. This is a comparison after selection. Among the
other retrospective variants, training just on Triangle and Bucket
can beat it by one on the main cohort. On the stricter set Exchange
and Bucket can beat it by one. The smaller models therefore also
provide counterexamples to a claim of universal superiority.

To reproduce a chosen checkpoint from the released counters, run
the following from the project root with Python 3.12.

```python
from algofoundry.quiet_field import Planner, Policy, load
from bench.field_sensors import generate
from bench.quiet_targets import directions
from algofoundry.quiet_rank import dot

weights = load()
planner = Planner()
book = generate("four-event-engineering-check", ("pulse", 4, 0))
checks = directions(book)
for mask in (0, 8, 9, 11, 15):
    priority = sorted(range(644), key=lambda j: -sum(
        counts[j] for k, counts in enumerate(weights.counts[1:])
        if mask & (1 << k)))
    answer = Policy(tuple(priority), planner).search(
        lambda w: next((d for d in checks if dot(w, d) <= 0), None))
    print(mask, len(answer.history), answer.history[-1][0])
```

## How to check every order

The [generator](../bench/priority_study.py) intercepts a call
whenever the next response is unknown. It branches over each failed
comparison, keeps only prefixes compatible with a common order and
restarts the deterministic policy with that prefix. Reaching a
terminal response gives one transcript. For every proposed program
$w$ receiving failure $d$, require $d$ to come before every other
difference failed by $w$. The intersection of two transcripts'
constraints is realizable exactly when that directed graph has
no cycle. A topological order gives a witness. Conversely any real
order satisfies every edge.

For each instrument the minimum and maximum gap are therefore
the extrema over compatible pairs. Since instruments may choose
separate orders, their minima add and their maxima add. The results
are attained, even if no single order over all possible differences
achieves them on every instrument simultaneously.

The generator calculates probabilities by conditioning on the first
letter of the remaining comparisons. The independent check gives each
letter an independent uniform time in $[0,1]$. Both produce a uniform
permutation with probability one. Let $M$ denote the vertices with
outgoing edges. Conditional on times for $M$, a vertex outside $M$
contributes the factor one minus its latest predecessor time.
An unconstrained vertex contributes one.

For a fixed consistent order of $M$, integrate the latest time first.
Write $S$ for a suffix of $M$ in that order and $c(S)$ for the number
of outside vertices with a predecessor in $S$. The integral gives
the product of $1/(|S|+c(S))$ over nonempty suffixes. Indeed, on
integrating the next latest variable, its exponent counts outside
factors assigned to it plus the exponent carried by later integrations.
Each integration adds one to that power and divides by the resulting
power. The [checker](../verification/priority.py) sums over allowed
suffixes by a subset recurrence. The exponential factor depends
only on the number of distinct required minima, at most the two
probe budgets combined. Each transition also scans the outside
vertices. More passive comparisons increase the work.

Every single-policy path is replayed, including the order conditions
and terminal decision. Distinct verified transcripts for a deterministic
policy are disjoint. Unit probability therefore proves coverage of
every order, since every individual permutation has positive mass.
For joint distributions the checker convolves the per-instrument
probabilities with exact rational arithmetic.

The audit covers **10,702 single-policy transcripts** for 23 registered
methods and the 13 additional ablations. For each of the remaining
11 registered methods a cheaper lower bound suffices. Give it its
first call, allow its most favorable possible response and charge
at most three calls for the lower-bound calculation, even when its
actual loss is larger. Their smallest summed lower bound is 283,
already larger than the worst 261 for the pool. On the strict
cohort their smallest bound is 179. The verification command is
`sh tools/check-priorities.sh` after the [measurement checks](field-evidence.md).

In `priority.json` each cost row stores path count, minimum, maximum
and exact mean. A difference row `A/B` gives the cost of B minus
the cost of A. The six entries are minimum, maximum, mean, probability
of the minimum, number of tasks allowing different transcripts and
number allowing different cost gaps. The small probability of a tie
is conditional on the specified priority law. It is not a confidence
level for a scientific finding.
