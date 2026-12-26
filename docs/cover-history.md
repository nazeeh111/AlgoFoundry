# Testing group purchases on the actual training log

Choosing groups has a [worst-case advantage](closure.md) over
purchasing one label at a time. It made little difference to the
log we wanted to compress. Both procedures retained more than the
[certified optimum of 1,272](minimum-log.md), and selecting groups
took more CPU time.

The experiment concerns a **retrospective certificate**. The compiler
first classifies 4,211 reachable labels from 639 historical tasks and
fixes 870 labels used by winning policies. These include replays of
omitted tasks. Among the other labels a success cannot increase a
rival's optimistic loss. That leaves 2,749 optional failures.
Neither greedy procedure sees the minimum certificate or a solver's
proposed retained set.

[Search](../bench/cover_history.py) · [All moves](../results/cover-history/history.json) ·
[Independent step counts](../results/cover-history/steps.json) ·
[Clocks](../results/cover-history-time.json)

## Keep the two comparisons synchronized

The full geometry has 2,498 by 1,056 elementary regions. Start with
no active rivals. For each of the two proposed logs find violated
rivals in the same full partition with a separation limit of 48.
Pool the additions and remove duplicates. Recompute **both** proposals
from the mandatory labels on the enlarged common list. Stop only when
neither procedure has a violation. Recomputing allows a proposal to
shrink on a larger constraint set.

| Active rivals | Individual labels | Grouped labels | Group moves |
|---:|---:|---:|---:|
| 48 | 211 | 211 | 211 |
| 96 | 321 | 316 | 235 |
| 192 | 360 | 361 | 320 |
| 256 | 402 | 395 | 349 |
| 346 | 415 | 415 | 365 |
| 417 | 416 | 419 | 377 |
| 482 | 420 | 423 | 379 |
| 541 | 422 | 419 | 370 |
| 573 | 422 | 420 | 373 |
| 574 | 423 | 421 | 374 |

The counts in this table exclude the mandatory 870. At the end,
the [joint log](../results/cover-history/joint.json) retains 1,291
labels and the [individual log](../results/cover-history/individual.json)
retains 1,293. They share 1,255 labels. Both reproduce the minimum
and tie count of every fit and cover all optimal trajectories,
including the union of 367,511 winning weight pairs.

## Check the moves without the flow solver

The [step reader](../verification/cover_steps.py) separately
reconstructs the schedules, costs and failure prefixes for 574
challengers. There are 237,924 nonempty prerequisites counted with
multiplicity. The largest local search in these active rows involves
14 optional labels. For each local subset record bit sets of the
rows on which it earns the first and second units. A row with one
unit left can earn the second if its first is already paid. Clip
the credit at the outstanding demand.

At every selected move the reader checks that the claimed gain and
new residual are exact and that no permitted group has a higher
ratio of gain to cost. A previously checked maximum remains an
upper bound on an unchanged task, because all outstanding demands
can only decrease. Once a task itself receives a label its maximum
is invalidated. This checks density, not a unique tie order. The
[separate upper checks](../verification/minimum_log.py) reconstruct
the final fits from each retained log without the discarded labels.

Preparing experiments took 19.15 CPU seconds and the partition
another 3.81. The synchronized search took 77.09 CPU seconds,
including 14.69 for separation, 26.48 for individual purchases and
35.43 for groups. Timings are from a shared host. Compression saves
two retained bits relative to the individual rule on this instance.
The dramatic difference on the constructed family would be a poor
estimate of this practical effect.

```sh
sh tools/check-cover-history.sh
sh tools/check-cover-history.sh all
```

The first command checks the retained logs and every proposed step.
The second also regenerates the entire selection history and compares
the three generated files byte for byte. Both accept `PYTHON` and
write to a new directory under `build`.
