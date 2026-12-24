# Can experience predict the cost of rounding errors?

The [public freeze](https://github.com/nazeeh111/AlgoFoundry/commit/b16401ed0d5d395aea00402be4dc023b0b3348de)
fixed 60 fits, 120 actors, ten agents and an evaluation schedule before
the first substantive comparison in either [new signal space](prediction.md).
All 180 reference depths were solved and checked. **None of the seven
registered criteria passed.** The final distribution consistently
beat a control given corrupted feedback, but learning longer did not
reliably improve the proposals.

[Training protocol](marginal-freeze.md) · [Model](adjacent-model.md) ·
[Machine report](../results/marginal-report.json) ·
[Independent replay](../results/marginal-audit.json) ·
[Released weights](../model/marginal.safetensors)

## What changed in the experiment?

Previous training let a model choose a rounding order. In 44 of 210
test cases even a perfect ordering policy would fail. The next model
chooses the *integer* at each step instead. It estimates the effect of
the remaining decisions on the measured signal. The order is fixed
by conditional variance. A 32-parameter mixture of eight distributions
of signed perturbations gives each choice a predicted cost.

We exposed the 210 old tests and used them in training. The new
source comprised 192 derivatives, 60 predictions or sums, then 210
changes or gaps. Expanding every legal binary path gave 16,592
distinct within-case leaves, 16,130 decision points and 2,598
successful leaves. At least one leaf worked on 420 of 462 grids.
At seed 101 the primary fit visited 60,360 decision points, counting
repetitions, with 2,373,280 reading rows in 288 updates.

The final tasks require prediction from cyclically modulated sequences
and from two-dimensional polynomial surfaces. Each family has six
degree levels, five numbers of free coordinates and three observation
profiles. The task generators were designed in advance, with small
implementation fixtures through degree two. The layouts and bounds
use the frozen revision. All actors receive the exact minimum
denominator and have a single terminal test unless specified.

## Results across seeds

Each entry counts exact successes out of 90. Seeds are in order
101, 211, 307, 401 and 503. None was chosen on these data.

| Updates | Cycles | Surfaces |
|---:|---|---|
| 0 | 53, 54, 58, 45, 53 | 73, 71, 73, 58, 68 |
| 96 | 55, 58, 56, 61, 55 | 77, 76, 76, 75, 76 |
| 192 | 60, 58, 57, 57, 59 | 74, 74, 74, 75, 74 |
| 288 | 57, 57, 57, 60, 61 | 75, 74, 74, 73, 75 |
| Reversed feedback at random nodes, 288 | 34, 26, 33, 29, 32 | 39, 36, 40, 37, 35 |

On cycles the final policy beat both initialization and the first
trained checkpoint at two seeds. On surfaces it did so at none.
Only one trajectory was strictly increasing. All ten final comparisons
to corrupted feedback were positive. The registered feedback claim
also required the transfer criterion. Jointly beating both input
ablations occurred eight times out of ten. Neither family passed
the all-seed test.

## One proposal

Below, gains and losses count cases gained and lost by replacing
the indicated actor by the deployed 288-update seed-101 policy.
The supplementary report retains every actor, stratum and comparison.

| Actor | Cycles | Gained / lost | Surfaces | Gained / lost |
|---|---:|---:|---:|---:|
| Initial | 53 | 9 / 5 | 73 | 6 / 4 |
| 96 updates | 55 | 7 / 5 | 77 | 2 / 4 |
| 192 updates | 60 | 1 / 4 | 74 | 3 / 2 |
| 288 updates | 57 | — | 75 | — |
| Repeat first block | 56 | 6 / 5 | 76 | 3 / 4 |
| Repeat last block | 58 | 0 / 1 | 75 | 1 / 1 |
| Reverse blocks | 55 | 6 / 4 | 76 | 3 / 4 |
| Shuffle stages | 56 | 2 / 1 | 74 | 2 / 1 |
| Evolution | 57 | 3 / 3 | 75 | 2 / 2 |
| Remove separate next error | 53 | 4 / 0 | 72 | 3 / 0 |
| Remove both phase features | 55 | 12 / 10 | 70 | 7 / 2 |
| Earlier 414-weight ordering model | 55 | 11 / 9 | 62 | 17 / 4 |
| Nearest at each pivot | 54 | 12 / 9 | 61 | 18 / 4 |
| Earlier 128-weight phase model | 58 | 7 / 8 | 67 | 13 / 5 |
| Fixed square plus largest pending square | 62 | 7 / 12 | 67 | 13 / 5 |
| Fixed next error, unit scale | 59 | 8 / 10 | 76 | 4 / 5 |
| Linear fit, penalty .01 | 67 | 1 / 11 | 74 | 3 / 2 |
| Five-neighbor memory | 56 | 8 / 7 | 57 | 20 / 2 |

The fixed rules with 62 and 76 respectively were best among 28 in
their own families. The linear fit used the same exposed grids with
a richer menu of 30 fixed features. Memory made 14,517,000 comparisons
and found zero matches under its squared-distance cutoff. This rules
out exact retrieval by that descriptor and leaves other kinds of
overlap possible.

The final counts by standard, unequal and shifted profile were
17, 14, 26 on cycles and 23, 26, 26 on surfaces, each out of 30.
The earlier surface peak was 26, 27, 24. The change from the second
to the last cyclic checkpoint was −3, −1, +1. For four through eight
free coordinates the final counts were 12, 13, 11, 13, 8 and
16, 14, 18, 16, 11 out of 18. In increasing degree order they were
10, 11, 9, 7, 12, 8 and 14, 11, 12, 13, 14, 11 out of 15. All
comparisons are descriptive. The cases and the fits are dependent.

## Eight proposals

The agents share a limit of eight terminal tests. Each entry gives
cumulative success by 1, 2, 4 and 8 attempts. The portfolio repeats
filters and is charged for them. The other agents exhaust a subtree
before ever repeating a leaf, and end within eight unique leaves.

| Prior or agent | Cycles | Surfaces |
|---|---|---|
| Uniform tree | 54, 59, 67, 72 | 61, 70, 73, 77 |
| Residual | 53, 58, 69, 75 | 69, 73, 76, 81 |
| Fixed phase | 56, 57, 58, 69 | 70, 70, 77, 80 |
| Sum of squares | 61, 62, 67, 73 | 67, 69, 74, 80 |
| Initial | 53, 53, 64, 68 | 73, 73, 79, 81 |
| 192 updates | 60, 62, 68, 76 | 74, 74, 80, 84 |
| 288 updates | 57, 59, 67, 76 | 75, 77, 80, 83 |
| Linear fit | 67, 68, 74, 77 | 74, 76, 79, 84 |
| Random paths | 19, 29, 35, 49 | 17, 35, 46, 56 |
| Fixed portfolio | 53, 66, 71, 72 | 69, 77, 82, 83 |

At eight tests the linear prior led the final distribution by a
single case on each family. Across 1,440 test calls the latter used
1,957 distinct prefix evaluations and 7,200 edge visits. The portfolio
used only 469 distinct terminal vectors across its 1,440 calls, counting
within case. These are specialist searches. No external general-purpose
agent was in the matched panel.

## Limits and verification

The [reader](../verification/marginal_panel.py) rebuilt the original
responses and signed lower bounds, checked 2,481 proof nodes, followed
the 21,600 actors' proposals and replayed 14,400 search attempts.
It also expanded 8,928 legal leaves, finding 1,040 valid ones. Only
80 cyclic and 86 surface cases have any successful leaf in this
binary action space. Even an oracle choosing at each prefix cannot
solve the other 14 with these moves. This limit is specific to the
chosen order and the rule requiring a nearest final move.

The timed components sum to 102.79 process seconds. These include
49.76 for training and its recorded preparation, .73 loading, 1.06
initial geometry, 4.00 minimum-depth solves, 1.00 verification,
.61 sensitivity calculations, 35.53 single proposals and 10.11 agent
searches. Across both panels the deployed single policy used .233
process seconds, the .01 linear fit .391, and memory 3.336. The
[raw clocks](../results/marginal-inference-cost/) include elapsed
time on a heavily shared host. The independent full replay, software
development, new theory and release work are outside that sum.
Matching terminal calls does not equalize CPU work or prior information.

Run `sh tools/reproduce.sh marginal` with the verification dependencies.
It rebuilds training sources, all 60 fits, the exported tensors, controls,
all test records and the independent audit. The report uses the archived
clocks for reproducibility. See the [frozen rules](marginal-freeze.md)
for the exact criteria and the list of deliberately exposed data.

## A failure no number of mixture components can fix

This is a post hoc analysis of the completed trial. Let $a$ denote
the nearer branch and $b$ the other branch. Write the observed
nonnegative triples as $q_i=(U_i,P_i,F_i)$, the absolute readings as
$h_i$ and the signed excesses as $g_i$. For a nonnegative component
$z\in\mathbb R^3$, set
$$
 L_c(z)=\sum_i\left[g_{ci}+(q_{ci}\cdot z-h_{ci})_+\right].
$$
The model compares the expectations of $L_a$ and $L_b$ under the
same distribution. A bound on $L_a(z)-L_b(z)$ valid for every z
therefore holds for any such mixture, even if the distribution can
be chosen anew at every step with knowledge of the future.

Consider the [standard cyclic example](../results/marginal-panel/cycle-04-08-standard.json)
at degree four with eight free coordinates. There are 15 observations.
The real minimum is $2519/435$, and the certified dyadic depth is six.
The fixed pivot order is 7, 5, 3, 1, 6, 4, 2, 0. Of 128 possible paths
only `0000100` works, where 0 means nearer and the last rounding is
automatic. Its numerator costs 374. The necessary fifth move after
`0000` is 1. However, at that prefix the exact supremum of the
near-minus-other score for one component is
$$
 -32084548764981319/2559302063340000000<-0.0125.
$$
In particular no mixture makes the necessary move. The result
applies to the specified seven-place observations and exact scores.
It does not cover floating-point overflow, redesigned inputs, different
pivots or asymmetric models.

To prove the supremum, subdivide the nonnegative octant by the hinge
planes of branch b. On each cell the difference is convex. The sums
of the slopes of a minus those of b, in units of $10^{-7}$, are
$(0,-9952188,-3357930)$. Along any recession direction the eventual
slope is their dot product with a nonnegative vector and is therefore
nonpositive. Convexity prevents improvement along such a ray. Every
cell is a pointed polyhedron, generated by the convex hull of its
vertices plus its recession cone. A maximum is attained at a vertex.
Enumerating independent triples of planes, including the three
coordinate faces, gives 71 distinct nonnegative vertices. The
[standalone calculation](../verification/marginal_limit.py) reconstructs
the inputs by solving the full rational conditional system from scratch
and rounding square roots by integer comparisons. It checks all 128
paths and gives the exact bound above. The two decision matrices are
in the [certificate](../results/marginal-limit.json).

All 120 single proposals missed this case. The final search agent
recovered the successful path on attempt five, and the linear agent
on attempt four. Repeated tests can repair a blind spot in a score
that no change of its weights alone could repair.

The [broader calculation](../verification/marginal_space.py) applies
the vertex test on regenerated observations, treating the resulting
seven-place values as exact. It allows a different nonnegative
coefficient vector at every visited prefix, relaxing weight sharing
and allowing exact zeros. For a positive slope in any direction the
corresponding advantage is unbounded. Otherwise the vertex calculation
applies. Under this optimistic relaxation, 79 of 80 reachable cycles
and all 86 reachable surfaces still have a successful path. Of the
34 reachable cases missed by the deployed model, the necessary
corrective action at the first irreversible error was unavailable
only on the example above. Thus the proved obstruction has limited
explanatory reach. The [complete records](../results/marginal-space.json)
preserve the relevant prefixes. Those prefix-specific choices need
not be simultaneously realizable by any common weights.

Run `python3 -I verification/marginal_limit.py` from the project
root for the single counterexample with only the standard library.
