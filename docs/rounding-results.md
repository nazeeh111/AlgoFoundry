# Learning the order of a single filter proposal

The 414-weight model learned a transferable preference relative to
random initialization. It did **not** show cumulative improvement.
At the deployment seed it solved 55 of the 210 unseen grids before
training, 132 after the first 96 updates, 132 after 192 and 126 after
288. A strong fixed rule solved 132. Keeping the extra training while
reversing the three stage blocks gave 131. No registered positive
criterion passed.

The [freeze](https://github.com/nazeeh111/AlgoFoundry/commit/d7a63e2e9641610fda544484c55970792035a026)
includes the weights, [scoring rules](rounding-freeze.md), trial
generators and [mathematical model](rounding-math.md). All outcomes
are in the [report](../results/round-report.json) and [case files](../results/round-panel/).
Training used polynomial differences. The two final objectives,
an exterior change and a missing reading, were held out above
the small degree-three implementation fixtures. These are different
functionals and sampling patterns within one representation.

## What the weights changed

Each single proposal received the certified minimum dyadic depth.
This is substantial information. A separate study timed complete
solves with the depth withheld. The policies in the first comparison
were charged for one completed numerator and an exact check.
The change column and gap column each cover 105 grids.

| Method | Change | Gap | Regressions / rescues versus final, change | Regressions / rescues versus final, gap |
|---|---:|---:|---:|---:|
| Initial weights | 31 | 24 | 3 / 32 | 1 / 43 |
| 96 updates | 63 | 69 | 4 / 1 | 4 / 1 |
| 192 updates | 63 | 69 | 3 / 0 | 3 / 0 |
| 288 updates | 60 | 66 | — | — |
| Scrambled edges | 34 | 27 | 2 / 28 | 1 / 40 |
| Repeated first stage | 62 | 66 | 3 / 1 | 1 / 1 |
| Final stage only | 63 | 71 | 4 / 1 | 6 / 1 |
| Shuffled batches | 62 | 70 | 3 / 1 | 4 / 0 |
| Reversed blocks | 63 | 68 | 4 / 1 | 3 / 1 |
| Matched evolution | 63 | 70 | 4 / 1 | 5 / 1 |
| Linear fit | 61 | 71 | 1 / 0 | 5 / 0 |
| Learned sparse score | 61 | 68 | 1 / 0 | 3 / 1 |
| Nearest-neighbor memory | 61 | 66 | 7 / 6 | 6 / 6 |
| Fixed pairwise vote | 61 | 70 | 2 / 1 | 5 / 1 |
| Fixed total penalty | 63 | 69 | 3 / 0 | 4 / 1 |
| Quadratic control | 60 | 71 | 9 / 9 | 14 / 9 |
| Final actor in raw coordinates | 32 | 48 | 3 / 31 | 5 / 23 |
| Refit with joint cue | 61 | 69 | 1 / 0 | 3 / 0 |

Each pair counts grids lost and gained when replacing the row's method
with the deployed 288-update model at seed 101. The [case-level
audit](../results/precision-tables.json) corrects an earlier entry for the
fixed penalty on gaps. Both methods solved 65 grids, the penalty alone
solved four and the model alone solved one. Both missed 35.

The controls differ
in arithmetic per proposal. The retrieval comparator made 811,281,240
distance comparisons across 4,410 query rows. No observed squared
distance was below its $10^{-12}$ match cutoff. This checks exact
descriptor overlap with that memory, not every possible form of leakage.

| Seed | 101 | 211 | 307 | 401 | 503 |
|---|---:|---:|---:|---:|---:|
| Change, initial | 31 | 36 | 41 | 33 | 55 |
| Change, 96 | 63 | 62 | 62 | 63 | 62 |
| Change, 192 | 63 | 63 | 65 | 60 | 62 |
| Change, 288 | 60 | 64 | 62 | 60 | 62 |
| Gap, initial | 24 | 42 | 56 | 45 | 62 |
| Gap, 96 | 69 | 71 | 71 | 69 | 71 |
| Gap, 192 | 69 | 72 | 70 | 70 | 70 |
| Gap, 288 | 66 | 70 | 70 | 68 | 70 |

Final weights beat their initial and scrambled counterparts separately
on all ten seed–family comparisons. Only **one of ten** also beat
the first trained checkpoint. The predeclared transfer criterion
requires both on all ten. The feedback criterion includes that
transfer requirement, so it too failed. Zero of ten passed the
additional accumulation comparisons or superior construction. One
showed strict monotone progress. The joint input beat the original,
blank and shuffled input variants together in four of ten. Neither
the best stage nor the best of the refits replaces the primary model.

## Where the result changes

The deployed policy solved 19, 23 and 18 change grids and 26, 25
and 15 gap grids in the standard, unequal and shifted profiles
respectively, each out of 35. The entire three-case net decline in gap counts between
96 and 288 updates occurred in the shifted profile. The totals on the
45 grids per family with either a new degree or a new dimension were
24 and 25. With degrees 4, 7, 10, 13, 16, 20 and 24 the counts were
$3,10,9,11,11,9,7$ and $9,10,12,8,9,8,10$, each out of 15. With
four through eight free coefficients they were $19,10,10,9,12$
and $17,17,10,13,9$, each out of 21. The case files and machine
report retain every comparator's strata. Grids and seeds are
dependent and the counts are descriptive.

## Eight proposals

[Eight agents](../bench/round_agents.py) received the same minimum
depth and eight terminal tests each. The table gives cumulative
success at 1, 2, 4 and 8 proposals. Repeated formulas consume budget.

| Prior or strategy | Change | Gap | Repeated formulas, change / gap |
|---|---|---|---:|
| Uniform tree | 61, 64, 65, 69 | 36, 38, 46, 59 | 591 / 491 |
| Initial tree | 31, 31, 42, 48 | 24, 27, 41, 55 | 454 / 383 |
| 192-update tree | 63, 64, 65, 67 | 69, 69, 69, 72 | 603 / 616 |
| Final tree | 60, 62, 64, 64 | 66, 67, 70, 74 | 586 / 577 |
| Short program tree | 61, 63, 64, 65 | 68, 68, 70, 72 | 574 / 560 |
| Vote tree | 61, 61, 63, 64 | 70, 71, 72, 72 | 626 / 613 |
| Random orders | 39, 43, 52, 64 | 38, 45, 56, 70 | 285 / 247 |
| Fixed portfolio | 61, 62, 67, 72 | 70, 71, 72, 76 | 489 / 451 |

These are specialist agents. No general-purpose frontier model was
run. The [independent search replay](../verification/round_paths.py)
reconstructed 50,400 adaptive decisions from priors, completed
trajectories and their rewards. In particular, the six tree agents
cannot get their first numerator for free. At eight proposals the
fixed portfolio beat the learned prior on both families.

## How much of the failure can ordering fix?

We [enumerated all orders](../verification/round_oracle.py) after
seeing failures on the first grids. This analysis is post hoc.
Conditioning on a fixed set of assignments is independent of the
order in which those assignments were imposed. Use the partial
integer assignment as a state and sum order counts through that
state, retaining multiplicity. The calculation covers even the
seven- and eight-dimensional cases. It has no cost allowance in
common with the single-proposal comparison.

| Property | Change | Gap |
|---|---:|---:|
| Every order succeeds | 17 | 9 |
| Some succeed and some fail | 64 | 76 |
| No order succeeds | 24 | 20 |
| At least one of the 128 centered actors succeeds | 76 | 79 |
| A successful centered order exists but all 128 miss it | 5 | 6 |
| Other chart or quadratic rule succeeds despite no valid centered order | 7 | 5 |

The [complete counts](../results/round-oracle.json) cover 1,941,408
orders, 331,036 distinct partial or complete states and 48,622 distinct
final signals counted within grid. Some 442,642 orders succeed.
Only 2,719 distinct successful signals occur. At the shifted
degree-ten change task with seven free coefficients all 140 policies
failed, yet 36 of 5,040 centered orders succeed. At 44 grids **no
choice of such an order** can succeed. This is a structural limit on
the entire class. It motivates a separate [experiment on neighboring
integer choices](adjacent-plan.md). All 210 labels are treated as
exposed in that later study.

## Time and independent correctness

Every minimum was resolved on the first reference rule. The 210
certificates used 1,027 signed lower nodes. The
[independent reader](../verification/round_replay.py) checked
29,400 single proposals, 133,350 scored decisions and 13,440 agent
proposals. It recomputes the conditional scores of the neural and
fixed actors in the centered chart, the submitted coordinates and
the exact signal and noise of every candidate. The reported score
replay excludes the retrieval decision and the alternate direct
and raw-coordinate rules. The clean training and evaluation replay
is a separate test of those implementations.

Without the gain supplied, all ten solver variants completed all
14 timed grids. Below are sums of per-grid median process milliseconds
from three interleaved runs, including the initial geometry.

| Method | Change, seven | Gap, seven |
|---|---:|---:|
| Pure corner slicing | 594.44 | 492.11 |
| Pure minimum range with span | 583.46 | 497.90 |
| Pure 338-weight branching | 611.36 | 506.03 |
| Initial ordering hybrid | 655.15 | 569.04 |
| Final ordering hybrid | 650.38 | 556.74 |
| Short program hybrid | 632.43 | 551.75 |
| Quadratic hybrid | 598.94 | 492.09 |
| Pairwise vote hybrid | 617.78 | 518.61 |
| Joint input hybrid | 689.57 | 747.95 |
| Vote with fixed deferral | 661.01 | 702.39 |

There is no measured speed advantage for the deployed hybrid.
Single-threaded HiGHS produced matching valid witnesses for all
210 cases in 442 calls. Its numerical infeasibility decisions are
not proofs. Exact signed certificates establish the minima.

The recorded components of the learning and comparison pipeline
total 558.74 process seconds. These include 281.14 for collection,
fitting and logged pilot costs, 186.45 for single policies, 23.29
for the eight-agent comparisons, 35.82 for timed solves and 16.86
for the numerical comparison. The balance covers setup, geometry
and exact reference work. The [cost report](../results/round-report.json)
uses the original clocks. The additional all-orders calculation
and agent-path replay consumed 43.97 process seconds. Implementation,
verification outside these ledgers and some exploratory work were
not fully timed. Elapsed time was much larger on the shared CPU.
No comparison is a claim about hardware-independent speed.
