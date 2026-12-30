# Can the next example become cheaper to process?

The [replay learner](routed-replay.md) knows its current state and
receives a triple of positive integer magnitudes. Its next state
must agree with refitting on **all** the comparisons seen so far.
What is the fewest comparisons of signed partial sums it needs in
the worst case? The answer starts at **seven**, can fall to **four**,
and never rises along any stream under the published training rule.

That last property is fragile. Reverse the tie direction on just the
second feature. The first arrival can lower the depth from seven
to six and the second can raise it back to seven, even as the
number of possible next states decreases.
A passive device that just collects constraints also exhibits falling
costs. Declining query depth alone is weak evidence of learned skill.

[Decision graph](../model/routed-signs.json) ·
[Depths and examples](../results/routed/signs.json) ·
[Tie experiments](../results/routed/sign-ties.json) ·
[Measured times](../results/routed/sign-cost.json)

## Use the compiled rule

From the repository root with Python 3.12 run
`sh tools/check-routed-signs.sh`. This regenerates the trees and
perturbed learners in memory, checks the two independent proofs,
runs the workloads and tests the public interface. It compares
the existing timing samples with the workload definitions.
For fresh machine-specific measurements run
`python3 -IBu bench/routed_sign_cost.py --measure`.

```python
from algofoundry.routed_replay import load as replay
from algofoundry.routed_signs import load as comparisons

model, trees = replay(), comparisons()
state = 0
for triple in [(2, 4, 3), (2, 3, 4)]:
    column = trees.column(triple)
    following = trees.advance(state, triple)
    assert following == model.transitions[state][column]
    state = following
print(state, model.observe(state))  # 29 (-2, 2, -1, 0, -1)
```

Two implementations share the same file. The first identifies one
of 25 input types for an ordinary table lookup, also usable for the
smaller advice and student tables. The second takes the full replay
state and directly computes its successor. Both raise `ValueError`
for ambiguous tasks. Use exact integers, including on equality
boundaries. The caller retains state only on a successful return.

## What counts as a question?

The task routes three independently signed magnitudes $(T,U,V)$.
A signed partial sum has three coefficients from $\{-1,0,1\}$.
One question compares two such sums, reporting less, equal or greater.
The 27 possible sums give 30 nonconstant comparisons after removing
repetitions, reversing signs and cancelling common factors.
No other inspection of a triple is allowed in the decision problem.
Input validation, routing through a known table and reporting its
weights are separate. The objective is the **maximum number of
questions over all possible next inputs**, at a fixed pre-state.

The `strict` contract requires rejection of ambiguous inputs. The
`promised` calculation assumes the triple is already known to
be solvable. This promise is free only in that calculation.
The shipped graph implements the strict contract.

Normalize $T+U+V=1$. The 30 comparison planes cut the open positive
triangle into 156 open regions, 237 open segments and 82 vertices.
All 475 sign patterns have positive integer witnesses after rescaling.
To check completeness, let $h_v$ be the number of lines through an
interior intersection $v$. Inserting the lines adds one region per
line and $h_v-1$ further regions per intersection. There are
$30+\sum_v h_v$ open segments, since each incident line is split
once there. Endpoints with zero magnitudes are excluded.
Each sign word describes a convex set, so it cannot describe two
disconnected faces. Equalities of partial sums determine all symbol
collisions, the comparison set and ambiguity. Thus checking one
representative of each sign word covers the entire positive domain.

## How optimality is established

For one objective and a remaining set of faces, a leaf is possible
exactly when all required outputs agree. Otherwise a budget of $d>0$
works if some allowed question leaves **every** nonempty branch
solvable with $d-1$ further questions. This follows by removing the
root of any successful tree or joining the three successful subtrees.
It covers adaptive choices and arbitrary reuse of previous answers.

The [synthesizer](../bench/routed_signs.py) evaluates many objectives
at once. Each bit indicates feasibility for a separate objective.
The objectives need not use the same next question. It stores shared
subtrees once. The [independent checker](../verification/routed_signs.py)
instead computes losses. At depth zero an adversary needs a pair
of faces that require different answers. At positive depth every
question must admit some losing reply. The checker tests budgets
zero through seven for all 315 objectives, first with rejection and
then under the promise. It runs all 56,050 combinations of the
118 shipped roots and 475 faces, reaching all 3,934 internal nodes.

| Output under the strict contract | Minimum depth across pre-states | Maximum | Falls | Unchanged | Rises |
|:---|---:|---:|---:|---:|---:|
| Full successor for exact weights | 4 | 7 | 1,101 | 1,824 | 0 |
| Next weights only | 4 | 6 | 875 | 2,018 | 32 |
| Successor for advice | 4 | 6 | 231 | 394 | 0 |
| Next advice only | 4 | 6 | 206 | 416 | 3 |
| Successor for student success | 4 | 6 | 149 | 226 | 0 |
| Next success only | 4 | 5 | 99 | 262 | 14 |

A cell in the last three columns counts a **state and input type**
in the corresponding machine. These are exhaustive transition
counts, with repetitions for inputs leading to the same destination.
They imply no frequency under a real workload. Output-only rows
start with the corresponding full pre-state but may discard
information needed later. The input type by itself costs seven
questions with rejection and six with the promise. Requiring the
full successor with the promise gives 1,399 decreases and no
increase for the 117-state machine.

## What can cause a decrease?

For a passive memory $S$ accumulating constraints, two input sets
$A,B$ have the same effect exactly when $S\cup A=S\cup B$. This
equality persists for every larger memory. A tree that computes
the old union can therefore compute the later union by relabeling
its leaves. The same argument holds for the uncompressed learner
that returns the union and fitted weights. For a fixed incoming
weight the new union uniquely determines the new fit, and the
union is part of the required result. Both controls have the same
partition at the same support.

The 710 passive states have 6,804 decreasing edges and 10,946
unchanged. The 1,847 uncompressed pairs have 17,785 decreasing
and 28,390 unchanged. Neither has an increase. For the **minimal**
117-state machine the argument fails. In 28 distinct adjacent
state pairs two previously merged inputs separate. Its nonincrease
is an exhaustive finite result for this choice of comparisons.

## A counterexample with the same training data

Keep the same five features, minimum-margin update, zero initial
weights and task stream. On a tie, compare directional coordinates
in order, using descending order only on the second coordinate.
For this variant the full successor has 133 possible states.
Both of its increasing transitions are reachable as follows.

| Prefix | Weights after the prefix | Possible next states on solvable inputs | Strict depth of next task |
|:---|:---|---:|---:|
| Empty | $(0,0,0,0,0)$ | 21 | 7 |
| $(1,2,2)$ | $(-1,1,0,1,0)$ | 18 | 6 |
| Then $(2,1,4)$ | $(-2,1,-1,0,-2)$ | 12 | 7 |
| Or instead $(4,2,5)$ | $(-2,1,-1,0,-2)$ | 13 | 7 |

The last two branches give the same weights. The distinct sets of
future behaviors explain why the resulting states differ. Even a
smaller set of answers can be harder to separate with the allowed
questions.

Of the 32 choices of ascending or descending priority at fixed
coordinate order, two have increases. The other reverses the first
four directions. State counts range from 108 to 203. Seven further
coordinate orders were chosen exploratorily. One of those also
has increases. These seven do not constitute a random sample.

The [perturbation study](../bench/routed_ties.py) uses signed
permutations, which preserve inner products and addition. Transforming
the inputs and mapping the fitted weights back changes only the
tie rule. The [checker](../verification/routed_ties.py) leaves all
training data in their original coordinates. It uses explicit tie
priorities and merges states in decreasing order of support size,
since only self-loops fail to enlarge support. It checks all transition
digests and solves the adversarial game for the 910 distinct output
partitions across the 39 variants and two controls.

## Timings and limits

Median process microseconds per arrival over nine rotated batches,
including comparison with expected weights. Columns 1–3 use the
same compiled transition table. Column 4 uses state-specific trees.
Column 5 keeps the comparison tree and replaces the transition table
with a cache of ordered possible weight corrections.

| Workload | Set construction | Greedy tree | Optimal tree | State-specific | Optimal tree + cached fit |
|:---|---:|---:|---:|---:|---:|
| 384 arrivals on maximum-update streams | 96.070 | 1.620 | 1.565 | 1.948 | 3.664 |
| 384 arrivals on one long stream | 92.279 | 1.589 | 1.573 | 1.711 | 2.349 |
| 340 arrivals on diagnostic branches | 91.079 | 1.826 | 1.715 | 2.212 | 4.218 |
| 200 arrivals scaled by factors near $2^{512}$ | 117.505 | 3.600 | 3.525 | 3.625 | 4.470 |

The greedy classifier separates pairs with different answers and
has worst depth eight. It already captures most of the timing
improvement. The exact classifier improves that depth to seven.
The state-specific program often uses fewer questions and took
longer here. These microbenchmarks include neither compilation nor
loading. The shared graph takes 82,386 bytes as JSON. Synthesis of
the reference graph and its depth report took about 3.7 process
seconds in one run. The [benchmark](../bench/routed_sign_cost.py)
includes the direct refit, workload digests, raw samples and an
option to measure locally.

The last workload changes both the numbers and the stream. A
[separate control](../bench/routed_scale.py) holds the order and
all 1,048 tested nodes and outcomes fixed across 200 arrivals.
It times evaluation of each linear expression, conversion to a
sign, a check against that outcome and loop overhead. With twenty
passes per batch and twelve alternating batches per size, the
[median process time](../results/routed/sign-scale.json) per checked
sign was 111.76 ns on the original triples and 372.35 ns on their
scaled copies. Run `python3 -IBu bench/routed_scale.py --measure`
to repeat the measurement.

These are follow-up experiments on a known domain. They establish
the cost of reproducing one learner under specified observations.
A hand-written universal score already solves the underlying task.
Neither lower bounds on replay nor improved implementation timings
establish better invention on unseen problem families.
