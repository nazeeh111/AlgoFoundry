# Learning when to stop looking

The two-filter result started with nine human-supplied features, including
the one needed to solve the problem. We repeated the experiment with an
elementary graph programming language. Can a learner compose that
observation and reject finite lookahead?

## Registered scope

The [plan](https://github.com/nazeeh111/AlgoFoundry/tree/eb679344fbd0beeaf45f71d294d5d8873065582f)
followed the primary result and the teaching study. The
[full fitted trajectories](https://github.com/nazeeh111/AlgoFoundry/tree/53510404f49bdcf0e0f595b33efd1dd02258e8cd)
were published before the universal and four-arm tests. The designer
knew the end-block solution. New test problems are structural relatives
chosen to expose the difference between finite expansion and closure.
The neural AF3 policy stays fixed throughout. This is a separate trained
symbolic model, with exact empirical loss over a finite class.

The [learner](../algofoundry/grow.py) reads only scalar offsets and
conditional savings from 225 constructed filters. It rebuilds candidate
reuses and their conflicts. At a root, check its degree, grow through
neighbors of that degree, and compare two of four quantities. These
are one, degree, crossing edges, and distinct outside neighbors.
The [language](discovery-plan.md) includes five finite stopping points
(0, 1, 2, 4, 8 rounds) and iteration until stable. No cycle finder,
end-block flag or precomputed root features enter the fit.

The language has 433 syntactic programs, counting duplicates. Each combines
with 625 small integer weight settings. A mistake occurs if even one
maximizer cannot be extended to an optimal schedule. For each of the 225
source filters the learner accumulates losses over all settings. During
acquisition it retains mistake masks only for initially perfect fits.
This differs from the planned full loss accounting but is equivalent
while a perfect fit survives, as one always did. A separate replay of
all losses verified unchanged choices and counts at every step. The
learner selects first by mistakes and then by the registered simplicity
order. There is no
gradient or policy rollout in this stage. The history includes all 225
updates, all retained settings, their query votes, every subset fit and
both first-move values and offsets for the nine added examples.

## What changed

| Training reached | Perfect fits | Selected expression | Certified exact fits |
|---|---:|---|---:|
| 225 source filters | 822 | −2d + s + s[d = 1] | 90 |
| Add U(5) | 174 | −d + bs with 8 rounds | 90 |
| Add U(9) | 90 | −d + bs until stable | 90 |

The first query changed the weights and features. The second changed
**only the stopping rule**. All later queries left the selection intact.
Here d is degree, s is the sum of neighboring degrees, and the selected
program for b is the following.

    Return zero unless the root has degree two.
    Start with the root. Until the set stops growing, add all its
    degree-two neighbors. Count distinct neighbors outside this set.
    Return one if that count equals one, and zero otherwise.

Run this procedure on the current conflict graph after each deletion.
A degree-two component is a path or a pure cycle. A path has exactly
two outgoing edges. Its outside neighbors coincide precisely when the
path closes at one junction. A pure cycle has no outside neighbors.
Thus the selected program reconstructs the [terminal-cycle observation](cycles.md).
A marked neighbor of the junction scores 3 or 4. Any other marked
vertex scores 2. If no marked vertices exist, the rule takes a vertex
of minimum degree. The end-block and leaf exchanges give exactness for
every finite simple cactus of maximum degree four, under any ties.

For every finite radius r, U(r+1) has degree-two paths too long to
complete in r steps. Every observed class has an unsafe member. A stable
probe with any other degree gate fails on U(1) for the same reason.
For stable degree-two probes the distinct values on ordinary and
returning paths reduce to the [191 comparisons](cutoff.md). Pure cycles
cannot introduce an unsafe maximum. The [certifier](../algofoundry/grow_test.py)
checks the 822 survivors, saving a margin or an explicit losing choice.
The 90 positive results include syntactic duplicates. The guarantee
follows from this analysis, independent of the training loss.

## Does choosing experiments help?

The pool contains the nine related [three-arm tasks](cycles.md) U(1)
through U(9). Each queried task returns all first-move savings, so
a larger question costs more labels. Each method starts with the
same 225 filters and 2,863 conditional labels. Count additional queries
until the selected program first has the guarantee.

| Acquisition order | Extra filters | Extra labels |
|---|---:|---:|
| Most disagreeing pairs | 2 | 176 |
| One vote per distinct prediction profile | 3 | 216 |
| Uniform without replacement, exact expectation | 5 | 344 |
| Smallest first | 9 | 576 |
| Largest first | **1** | **112** |
| Repeat the smallest nine times | No hit | 144 spent |

Most disagreement counts unordered pairs of retained settings that
predict different sets of maximizing actions. Computing all initial
votes costs 473,472 root scores and gives only 14 different prediction
profiles across the pool. Program multiplicity matters. Giving one vote
to each distinct profile changes the path. The learner collects the
full nine examples. A first hit is measured retrospectively. The method
has no independent stopping detector. The entire fitting run including
all nine labels and alternative schedules took 1.43 parent CPU seconds
on the reference machine, excluding the earlier construction of the
225 source filters and the subsequent proof and benchmark work.
The comparisons count label efficiency. They provide no basis for a
wall-time advantage over simpler orders.

All 512 subsets agree on one necessary and sufficient condition for
the selected fit to be exact. U(9) must have been seen. In each of
the 9! orders the first-hit position is therefore the position of U(9).
Each of the other eight precedes that one half the time, giving means
of five filters and 112 + (576−112)/2 = 344 labels. This also explains
why the largest-first heuristic wins. On these examples, directly
challenging the largest available radius beats disagreement.

## Does prior experience matter?

A [post hoc ablation](../results/control-growth.json) removed the entire
225-example history. U(9) alone left 1,212 perfect settings. All nine
queries together left 1,146. Both selected b s, using the same stopping
instruction as the final fit but omitting the −d term. This head gives
all three vertices of a three-vertex path score zero. Taking the center
saves only one addition where two are possible. The source set alone
also fails, while the source set plus U(9) suffices. This is joint
identification under the fixed preference order. It does not require
all 225 examples, nor does it show that their order was important.

## Transfer beyond the pool

The [held-out record](../results/grow_test/four.json) uses four arms
and sizes k from 10 to 16. The center now has degree four, absent from
the training conflicts. The proof of the star obstruction gives maximum
savings 8k+1. With fixed first-index ties, each earlier fit missed by
one addition on all seven sizes. The selected fit reached every minimum,
from 247 additions at k = 10 to 391 at k = 16. A post hoc reversal of
the index order **removed the deficit of the eight-round fit on all
seven**. The source fit remained one addition short and the final
fit remained optimal. At the first step the eight-round fit allows
all 16k degree-two vertices, including 4k forbidden spoke positions.
The final fit allows only eight safe choices. Thus the guarantee under
arbitrary ties survives this control. A claim that the final model
always emits shorter programs would fail. These are seven deliberate
scale checks on one new construction. They do not estimate performance
on a population of unrelated tasks. Neither result shows an advantage
over the classical end-block method.

An [independent audit](../verification/growth.py) reconstructs the
labels, updates and votes using a different implementation. A
[second checker](../verification/four.py) traces all eight subdivided
edges, replays every choice of all three models, and expands the
21 emitted programs to disjoint input sets. The [size theorem](horizon.md)
explains when testing at small sizes can detect finite unrolling. Its
additional examples were designed after this experiment.

## Compiling the selected rule

Literal expansion separately from every root can take quadratic time
even for the first decision. The [compiled executor](../algofoundry/boundary.py)
uses the following invariant. Insert each live vertex at its first
degree-two state. Unite neighbors when their degree-two lifetimes
overlap. Mark the entire historical component as damaged if any member
leaves degree two or is deleted. Propagate damage on union.

An undamaged component has exactly its current degree-two members.
Keep its at most two outgoing edges, removing both directed copies
of an edge when joining across it. Joining two ends of the same path
can instead close a pure cycle. A damaged component can contain no
currently returning path. Indeed, all vertices on such a path have
retained both incident edges since entering degree two. The only
possible outside contact is the common junction, currently of degree
at least three and hence never previously of degree two. No historical
union could have crossed this boundary. This proves that ignoring
damaged components can never hide an eligible return.

Maintain queues for degree and two more queues for the marked endpoints.
Only these endpoints can win when any marked component is present.
Enqueue both when a returning path forms, recheck at removal and demote
a degree-four junction to the degree-three queue if it lost an edge.
A live junction dropping to degree two instead joins its neighbors.
If no endpoint remains, take a minimum-degree vertex. Ties need not
match the literal first-index implementation. Audit mode verifies that
the selected vertex actually maximizes the original expression at
every step.

For n vertices there are at most n insertions and fewer than n successful
unions, O(n) bounded-degree events and O(n) queue entries. Union by
size and path compression by halving give O(n α(n)) amortized scheduling
time with constant-cost adjacency operations and O(n) space. This bound
excludes discovery of the conflicts, cactus validation, emission and
proof checks. The validator uses a cycle algorithm. It sends no cycle
labels to the scorer. Known linear-time cactus methods already solve
this optimization problem.

At k = 4,096 the [scaling test](../results/scale/boundary.json)
scheduled 65,541 choices with 65,537 degree-two insertions and selected
32,769 reuses. Median single-process CPU time over three measured runs
after one warm-up was 374 ms. Median elapsed time under load was 12.75 s.
Literal first-step expansion would visit 32k² = 536,870,912 degree-two
vertices with repetition, by counting eight paths of length 2k in
vertices. This is an operation count. No speed ratio was measured.
