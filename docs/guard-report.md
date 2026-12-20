# When a learned proof step fails to transfer

A network learned from unsuccessful graph constructions to propose
integer inequalities. On larger graphs every trained seed improved
over initialization. On fixed-gain derivative filters **every seed
got worse**. Replacing all measured input coordinates by uniform
random samples on synthetic grids did better on the derivative task.
An analytic endpoint test was faster there than any neural policy.

[Hypotheses](guard-plan.md) · [Frozen rules](guard-freeze.md) ·
[All outcomes](../results/guard-panel/) · [Computed comparisons](../results/guard-report.json) ·
[Released weights](../model/guard.safetensors) · [Training](../results/guard-fit/)

## Where the signal came from

The [preceding search](scan-optimum.md) enumerated 54,653 terminal
choices at orders 2 through 14. A partial assignment with terminal
descendants and no valid completion is a failure. There were 4,302
such prefixes. Remove the zero rows, leaving 4,163 examples.
The network sees signed moments of the partial assignment and the
number of known moments. It learns to propose a separating direction
in a convex feasibility problem. No target label, additional rollout,
stored neighbor or numerical margin is consulted by its integer
checker. Even incorrect weights cannot authorize a false elimination.

The full protocol and all policy weights were [published before the
first target run](https://github.com/nazeeh111/AlgoFoundry/tree/ee4a05356934c3cabb4db85e0a542720f371d572).
There were 42 higher graph cases and 57 affine differentiation cases.
A fresh [C++ enumeration](../verification/guard_enumerate.cpp)
checked 5,044,282 terminal assignments and returned the same seven
graph and 632 stencil vectors. The [audit](../verification/guard_panel.py)
checks the integer changes of basis, recovers each policy's surviving
prefixes, verifies all accepted vectors and reconstructs 25,883,962
neural decisions, including those in the joint solver. A separate
[training audit](../verification/guard_training.py) recovers all
50 sample streams and the first 16 gradient steps of the five main
models. It also verifies the Safetensors export.

## Complete candidates tested

Each entry for a trained policy gives the median total across five
seeds. The percentages average the fraction saved against plain
enumeration on individual nonempty tasks, giving equal weight to small
and large tasks. The fixed controls are single runs. Every method
uses the same terminal budget constraints. A neural proposal gets a
single support test at each reached internal prefix with at least two
known coordinates. Iterative projection also makes extra grid queries.

| Policy | Graph total | Mean saved | Stencil total | Mean saved |
|---|---:|---:|---:|---:|
| Plain | 15,326 | 0% | 5,028,956 | 0% |
| Initial | 13,917 | 1.46% | 3,549,076 | 17.21% |
| 512 updates | 13,577 | 1.81% | 4,309,067 | 11.40% |
| 1,024 updates | 12,209 | 3.25% | 4,346,865 | 10.38% |
| 1,536 updates | 11,928 | 3.49% | 4,465,607 | 8.51% |
| Repeated first stage | 13,101 | 2.54% | 4,426,502 | 9.38% |
| Recent only | 11,773 | 3.47% | 4,331,493 | 9.77% |
| Shuffled examples | 11,802 | 3.69% | 4,470,083 | 8.90% |
| Shuffled intact batches | 11,863 | 3.56% | 4,419,248 | 9.17% |
| Synthetic geometry | 13,371 | 1.98% | 2,789,501 | 27.99% |
| Preserve zero pattern | 11,902 | 3.37% | 4,319,633 | 10.90% |
| Fitted linear | 13,637 | 1.75% | 4,812,487 | 2.67% |
| Population optimizer | 13,809 | 1.52% | 4,186,973 | 8.79% |
| Broken feedback | 14,840 | 0.52% | 4,726,468 | 5.87% |

For the released seed 101, the final checkpoint won 7, tied 35 and
lost 0 graph comparisons against initialization. It won 7, tied 15
and lost 35 stencil comparisons. The five final totals span
11,697–12,024 and 4,274,960–4,526,206 respectively. A single order can
dominate the totals. At graph order 17 the released checkpoint
eliminated 1,246 more leaves than its initial version, while neither
changed the order-15 count. The raw per-order results and all paired
comparisons are in the report.

The rule learned something specific to the geometry of the original
failures. The controls do not isolate their magnitudes as essential.
In particular, replacing every nonzero coordinate by a uniform draw
preserved most of the graph benefit and the stencil failure. Training
order has no robust advantage over the intact-batch rearrangement.
Neither registered learning criterion passed across both families.
These results give no evidence for scaling up this network.

## Which alternatives worked?

| Single fixed procedure or solver | Graph evaluations | Stencil evaluations |
|---|---:|---:|
| Radial | 13,982 | 3,542,408 |
| Gram inverse | 14,330 | 4,021,815 |
| Smooth interpolation | 13,550 | 2,827,847 |
| Nearest trained row | 12,080 | 3,351,696 |
| 4 projection steps | 13,652 | 3,201,856 |
| 16 projection steps | 11,806 | 2,399,767 |
| 64 projection steps | 10,634 | 1,980,613 |
| Exact endpoints | 1,744 + 50 | 375,804 + 632 |
| Neural then endpoints | 1,402 + 50 | 313,827 + 632 |

The memory control used 4,095,194 and 791,424,201 distances. It saw no
match at the registered rounding precision, including global sign
reversals. This is evidence against exact row retrieval and leaves
other forms of memorization possible. The longest projection used
176,035 and 19,301,422 extra grid maxima. Counts for the final two
rows include all endpoint probes followed by every retained candidate.
This alternative sees the full affine vector in the last variable.

The endpoint algorithm follows from convexity. If the value at one
end exceeds the bound by e and the inward derivative is $-d<0$,
all points less than $e/d$ from that end are infeasible. A nonnegative
inward slope excludes the entire interval. Move inward by the ceiling,
check again, and repeat on the opposite side. Convexity makes all the
interior points feasible for that bound. Other tests, such as exact
multiplicity, still apply. The independent enumeration checks these
counts using exact rational perturbations.

## Time and total cost

Each entry below sums per-case medians of three fresh interleaved
CPU measurements in milliseconds. The [raw receipts](../results/guard-timing/)
include the order, task hashes and elapsed measurements. All 396
fresh searches verified the counts, decisions and accepted lists
against the corresponding replay. These are single-threaded NumPy
implementations on a busy arm64 Mac. Small-case overhead is substantial.

| Procedure | Six graph grids | Five stencil grids |
|---|---:|---:|
| Plain | 8.052 | 313.768 |
| Initial | 15.662 | 311.174 |
| Final | 16.449 | 355.273 |
| Synthetic | 17.714 | 261.811 |
| Smooth | 15.085 | 268.104 |
| 16 projection steps | 61.248 | 551.845 |
| 64 projection steps | 182.592 | 1,313.750 |
| Endpoints | 9.397 | 48.017 |
| Joint | 16.928 | 108.023 |

The neural rule plus endpoints did less terminal work than endpoints
alone on both panels. It was slower in both. The registered practical
gain criterion failed. Measured training, validation and logging across
50 fits used 32.41 CPU seconds, of which 31.21 were model fitting.
The panel used 43.03 seconds in evaluation calls and 0.82 in setup,
including 0.72 for the dictionary. Fresh timing calls used 14.65 seconds
with 0.81 for their separate setup. The component counters exclude
interpreter startup, preparation outside those blocks, earlier source
generation, development and independent audits. See the [per-fit costs](../results/guard-cost/)
and [panel costs](../results/guard-eval-cost/).

## What the search certified

The unguarded proof found the same optima as all policies. At order
19 and width 24 a graph module needed 268,176 vertices, improving the
294,928 ceiling from the unequal-step constructions. This bound is for
the specified graph family and tested widths.

In 26 of 57 stencil cases the search improved the starting formula.
At order 17, width 22 and gain four, the norm fell from 28,288 to
18,564, reducing the worst-case factor for unit spacing from 7,072 to
4,641. At order eight, width 15 and gain two the norm fell from 140 to
122. The first omitted Taylor term in that second case grew from
$4.5h f^{(9)}(0)$ to $33.5h f^{(9)}(0)$. The gain in noise resistance
comes with a bias cost.

A post hoc [rational verifier](../verification/stencil.py) applies
both signs of worst-case noise to all 632 stencils, starting from
integer polynomial observations. It certifies the best unrestricted
real formula at each of 20 distinct grids. The ratio of integer to
real worst-case factors ranges from 2.60 to 175.25 with a median of
20 across the 57 cases. The integer restriction is expensive. The
[certificates](../results/real-stencils.json) include dual polynomial
values at every node. The [width-free bound](periodic.md) and the
[bit-depth question](bit-plan.md) are responses to this finding.
