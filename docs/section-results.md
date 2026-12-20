# A learned choice transfers and a stronger claim fails

The final solver uses a **338-parameter** neural rule fitted on
differentiation. It selects which coefficient to fix next. It sees a
description of the current feasible region and its possible slices.
There is no test-time training, model ensemble, rollout or lookup
in the primary rule. The decisions change the cost of finding a
formula. A separate proof determines whether the answer is correct.

The [protocol and weights](https://github.com/nazeeh111/AlgoFoundry/tree/135c1b6b1e43649138f56fa61fd373d31031bc40)
were public before testing. The [initial question](section-plan.md),
[development decisions](section-development.md) and
[frozen evaluation](section-freeze.md) distinguish researcher choices,
the training task and two families of new responses. Prediction at
the next step and the sum of the next three steps change **all**
response moments. They use the same grid structure, noise objective,
polynomial representation and solver. The analytic [forecast law](forecast-law.md)
was derived in advance. Earlier code checks used small examples
outside the panel. This is a limited transfer experiment.

[All traces](../results/section-panel/) · [Controlled comparisons](../results/section-report.json) ·
[Model](../model/section.safetensors) · [Training histories](../results/section-fit/) ·
[Standalone proofs](../results/section-proofs/) · [Try the solver](use-filter.md)

## What changed when the weights changed?

The primary work unit counts a nonterminal slice or an interpolated
vertex record before deduplication. The latter dominates the selected
rule's cost. Count completions first, then compare work on the same
completed cases. The two families have 30 problems each. The table
reports **all work spent**, including stopped attempts. Parentheses
give the number completed when fewer than 30. Each cell is one
separate run on the whole family.

| Prediction | 101 | 211 | 307 | 401 | 503 |
|---|---:|---:|---:|---:|---:|
| Initialization | 4,661 | 16,456 | 41,775 | 5,259 | 4,704 |
| 256 updates | 6,775 | 6,583 | 5,658 | 6,217 | 6,442 |
| 512 updates | 4,570 | 4,547 | 4,645 | 4,689 | 4,630 |
| **768 updates** | **4,528** | **4,523** | **4,520** | **4,522** | **4,521** |
| Scrambled costs | 4,853 | 44,227 | 5,952 | 47,705 (29) | 5,296 |
| Repeated first stage | 10,115 | 9,542 | 11,110 | 10,380 | 9,503 |
| Last stage alone | 4,546 | 4,525 | 4,497 | 4,513 | 4,507 |
| Reordered batches | 4,523 | 4,544 | 4,528 | 4,506 | 4,507 |
| Linear | 4,523 | 4,517 | 4,502 | 4,496 | 4,517 |
| Evolution | 4,563 | 4,657 | 4,516 | 4,596 | 4,604 |
| Index and ranks hidden | 4,695 | 4,657 | 4,657 | 4,687 | 4,581 |
| Cross entropy alone | 4,863 | 4,853 | 4,825 | 4,906 | 5,052 |

| Block sum | 101 | 211 | 307 | 401 | 503 |
|---|---:|---:|---:|---:|---:|
| Initialization | 6,286 | 40,502 (29) | 69,437 (26) | 6,512 | 6,349 |
| 256 updates | 9,804 | 9,479 | 8,872 | 9,100 | 8,626 |
| 512 updates | 5,850 | 6,199 | 5,808 | 5,833 | 5,817 |
| **768 updates** | **6,140** | **6,179** | **6,093** | **6,106** | **6,085** |
| Scrambled costs | 10,240 | 74,708 (26) | 7,902 | 73,419 (26) | 7,414 |
| Repeated first stage | 26,534 (29) | 20,465 | 22,995 (29) | 24,080 (29) | 23,333 |
| Last stage alone | 5,798 | 6,125 | 6,089 | 6,102 | 6,082 |
| Reordered batches | 6,094 | 6,063 | 6,044 | 6,157 | 6,164 |
| Linear | 6,113 | 6,113 | 6,132 | 6,132 | 6,113 |
| Evolution | 5,867 | 5,940 | 5,887 | 6,121 | 6,120 |
| Index and ranks hidden | 6,096 | 6,111 | 6,158 | 6,112 | 6,028 |
| Cross entropy alone | 6,040 | 7,026 | 6,127 | 7,536 | 7,475 |

All five final checkpoints beat their own initialization, first stage
and scrambled-feedback control in **both** families. The registered
transfer and feedback criteria pass. The other two questions have
negative answers. Progress is uneven across stages. On block sums all
five last-stage-only controls beat their corresponding final models.
The last stage changes task difficulty and the number of informative
decisions. There is no evidence here that accumulating stages is
necessary, or that continued training is safe for each task.

## What does the best alternative cost?

| Procedure | Prediction | Block sum |
|---|---:|---:|
| First shortest integer range | 4,611 | 6,262 |
| Shortest range then span | 4,582 | 6,337 |
| Smallest span | 4,590 | 6,363 |
| Shortest range then corner | 4,593 | 6,210 |
| Shortest range then standardized misalignment | 4,622 | 5,895 |
| Smallest spread | 4,667 | 6,321 |
| Shortest range then spread | 4,666 | 6,195 |
| Five-neighbor memory | 4,921 | 9,165 |
| Charged single-slice previews | 19,000 | 23,368 |
| Selected weights, seed 101 | 4,528 | 6,140 |

All rows in this table complete both families. The strongest matched
procedures in hindsight are the linear fit at seed 401 on prediction
and last-stage-only training at seed 101 on sums. These were **not**
the release choices. The frozen seed-101 final model beats the best
fixed rule in 11 prediction cases, ties in 15 and loses in four. That
saves 54 units, about 1.18 percent. Against that same rule it checks
36,018 crossing pairs instead of 35,499. For sums, five wins, 21 ties
and four losses against the best fixed rule cost 245 extra units.
Counting wins alone gives a misleading impression. The fixed rule was
chosen per family in hindsight.

The memory control took 4,491,520 and 7,029,600 training-vector distance
evaluations with zero matches at its squared-distance threshold of
$10^{-12}$. This excludes literal matches in that representation along
its own trajectories. It does not exclude learning familiar shapes.
The blind model zeros two indicators plus the position. Removing those
three features hurts prediction at every seed. The effect on sums
depends on the seed. The fitted linear scorer beats the nonlinear
model at every seed on prediction. These results weaken any claim
that a complex hidden representation is essential.

### Dependence on the grid

Each entry sums six cases at one degree or 15 at one noise profile.
The fixed columns use the strongest fixed rule for the entire family.
The other columns use the released weights.

| Group | Prediction, fixed | Prediction, trained | Block, fixed | Block, trained |
|---|---:|---:|---:|---:|
| 5 | 1,803 | 1,890 | 1,885 | 1,840 |
| 8 | 816 | 796 | 1,582 | 1,878 |
| 11 | 573 | 508 | 855 | 838 |
| 14 | 854 | 854 | 819 | 819 |
| 17 | 536 | 480 | 754 | 765 |
| Equal errors | 2,292 | 2,322 | 2,787 | 2,785 |
| Unequal errors | 2,290 | 2,206 | 3,108 | 3,355 |

On prediction the uniform profile reverses the small advantage.
On block sums the uniform profile has a two-unit advantage and the
unequal profile accounts for the entire deficit. Both families share
noise draws and interpolation geometry. The five seeds are training
replicates on fixed cases. The 300 paired comparisons do not represent
300 independent draws from an unknown population.

## Which decisions caused the regression?

A [post hoc intervention](../verification/section_shift.py) compares
512 and 768 updates at seed 101. At every state visited by the final
policy we also asked what the middle policy would do. For each
disagreement we reran the solve changing **one** decision, then gave
control back to the final policy. Each unmodified path first had to
match the frozen output. This diagnostic uses the observed outcomes.

The policies disagree at 17 of 222 decisions for prediction and 12 of
291 for sums, on seven problems each. The total cost changes on six
problems per family. The final policy saves 42 units in prediction
and loses 290 on sums. A single unequal-noise block case, degree five
with 13 samples, accounts for 254 of the 290. In that case reverting
the first disagreement at gain two has no effect. At decision 23,
at gain eight, taking coordinate one instead of six cuts 1,076 units
to 882. On another branch, at decision ten, the same reversal saves
88 units. Each figure describes a separate counterfactual. The savings
need not add because later states depend on earlier choices.
[Every intervention in both directions](../results/section-shift.json)
is retained. No checkpoint was changed as a result.

## Actual cost and independent solvers

Each time below is a sum of five per-problem medians, in milliseconds,
from [three interleaved fresh solves](../results/section-timing/) of
the uniform grids with seven free entries. Full times include geometry.
Weights are loaded before the timed loop. The machine was shared, on
Apple arm64 with one numerical thread. A full comparison uses CPU time.

| Family and rule | Search CPU | Full CPU | Full wall |
|---|---:|---:|---:|
| Prediction, smallest span | 28.93 | 61.35 | 1,047 |
| Prediction, final | 41.43 | 75.52 | 1,708 |
| Block, shortest then corner | 39.71 | 82.59 | 2,325 |
| Block, final | 50.88 | 95.39 | 1,955 |

The registered CPU speed criterion fails on both families. These are
tiny solves and wall times vary substantially. The 360 timed solves
cost 5.73 CPU seconds in total. All returned the archived results.

The [external MILP](../bench/section_milp.py) solved the same integer
boxes, with a per-call cap of 2,048 nodes. HiGHS returned the same
minimum on **60 of 60** cases in 107 optimizer calls. Its
[reports](../results/section-milp/) used 3.03 CPU seconds including
geometry. All positive answers pass exact checks. Its floating negative
answers are comparison data. The independent signed inequalities supply
the proof. HiGHS operates outside the exact solver's work budget.

Source collection used 192 tasks, 1,502 decision records and 5,973
actions, including 4,471 alternative continuations and 545 censored
costs. These include development data and cost ties. Of 1,216
informative examples, 1,053 entered training. Data collection cost
10.61 CPU seconds and all fitted runs and setup 8.07. Measured times
for [collection](../results/section-source-cost/) and
[training](../results/section-cost/) were 196.96 and 143.76 seconds
elapsed. The [development comparison](../results/section-dev-cost.json)
adds 2.08 CPU seconds. The [matched panel](../results/section-eval-cost/)
took 35.19 CPU seconds plus 0.53 of setup, 666.16 seconds elapsed.
The ledger excludes pilot runs, independent verification, release
work and human research. These figures do not price the full project.

No external general-purpose language agent was evaluated. The strongest
tests here are frozen specialized policies, evolution of the same
weights, explicit retrieval, handcrafted decisions, charged lookahead
and a separate mathematical optimizer. An advantage over a frontier
agent or an end-to-end practical speedup remains unestablished.

## What was independently checked?

The [action audit](../verification/section.py) checks the hashes of
the trained, frozen and source data, the candidate moments, the
integer costs, all 39,176 neural decisions and the exported tensors.
It reconstructs 1,149 distinct paths within cases, sharing work when
traces agree. It follows the recorded non-neural actions. It checks
the lookahead results, cap and preview counters separately without
reconstructing the preview tree. During development of the audit, a
relative interval midpoint originally double-counted the integer
width. We fixed the checker and reran it. The registered code,
scores and weights stayed unchanged. The [audit log](../results/section-audit.json)
records 4,123 valid completions and 17 stops across 4,140 runs. The
stops comprise one scrambled run on forecasts and five initialized,
three repeated and eight scrambled runs on blocks, counted per case.

The [independent proof checker](../verification/noise.py) verifies
the real minimum, a dyadic formula and a complete tree of integer
bounds at the preceding depth. There are 241 nodes in 71,549 bytes
of certificate files for the 60 cases. Depths range from five through
nine fractional bits for prediction and zero through four for sums.
At zero bits feasibility suffices. The lower-bound trees were built
with a fixed rule, independently of the neural trace, and can certify
the answer of any solver. The trained policy supplies the positive
witness on each case. [How the inequalities work](noise-certificates.md).

From the checkout root with the verification requirements installed,
the principal checks are

```sh
python3 -I verification/noise.py results/section-proofs/*.json
python3 -I verification/section.py --out results/section-audit.json
python3 -I verification/section_report.py
python3 -m verification.section_shift
```
