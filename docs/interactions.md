# All pairs in two sweeps

On a forest, suppose a vertex needs the sum of its own input and
each neighbor's input. A binary addition may be shared between the two
endpoint outputs. How many pairs of opportunities can each be forbidden
without penalty but cost an addition if **both** are forbidden?

    python3 -m algofoundry.effects --input examples/interactions.json

For this five-vertex path the unrestricted circuit takes six additions.
All four restrictions are individually harmless. Three of the six pairs
cost one addition. The endpoint pair marked in the file gives response
−1. With unit weights the four nonroot entries of `product` are
−1, −2, −1, −2. The minus signs identify losses that arise only when
a second edge is disabled.

## Input and output

Input `parent` is a zero-based integer array. Use −1 for roots, with
every parent earlier than its child. Edge IDs are the nonroot child IDs.
Optional `marked` is a list of edge IDs whose joint alternating difference
is requested. The empty list returns the score. Optional `weights` is a
vector of integers or quoted rational numbers, one per vertex with zeros
at roots. The default weights are one per edge. The product excludes
the diagonal. Use `--model` to load a different fitted algebra.

For matching, `total` is the number of additions saved, `single` lists
the individual losses, and the three digits in a key of `pair_counts`
are the two sorted individual losses followed by the joint loss. All
input rows must still be computed. Marking an edge changes eligibility
for reuse, not the neighborhood itself. On the other targets there is
no interpretation of the result as an addition count.

## What was learned

The learner saw only scalar answers on unmarked trees. At the start it
has two formal directions for the one-vertex tree and a detached unit of
score. It extends the basis after a nonzero residual and fits the root
product and parent operator by exact linear solves. The mark operation
is obtained from disconnection and additivity. That transformation and
the native two-sweep compiler were designed by hand. The trained arrays
come from the [recorded queries](../results/interaction/).
[The algebraic proof](connections.md) gives necessary and sufficient
conditions for five measurements. The new coordinate parameters are
not a gradient update of AF3.

The matching teacher is the earlier [transferred counter](../model/second-edits.json).
The program executing the result sees only the [new matrices](../model/interaction.json).
An independently fitted model after a cold restart had identical weights.
A direct path reconstruction required ten ordinary measurements and six
marked labels in this implementation. The formula in the proof needs
only the same five ordinary measurements. The specialized known matching
algorithm needs no labels. These are separate comparisons.

## Results from the frozen revision

[Test design](interaction-freeze.md) · [Full forecasts](../results/interaction-shift/) ·
[Independent score table](../results/interaction-report.json)

Each column counts exact answers out of 378. The test used 18 generated
forests before rerooting, 3 rootings and 7 choices of marks. Repeated
shapes and rotations are diagnostic. They are not independent draws.

| Target | Two coordinates | Five measurements | No new operator | Swapped operator | Direct path reconstruction |
|---|---:|---:|---:|---:|---:|
| Matching | 225 | 378 | 81 | 309 | 378 |
| Expected matching | 27 | 378 | 81 | 134 | 378 |
| Expected connected pairs | 168 | 378 | 81 | 237 | 378 |
| Subtree mixture | 27 | 378 | 81 | 114 | 378 |
| Distance sum | 168 | 189 | 33 | 189 | 27 |

The five-measurement distance program was **invariant under rerooting**
despite missing half the answers. Its expanded fit got 378/378. The
extra measurement on the five-site path exposed the failure. The repair
run issued 19 ordinary queries including repeats of the original five
in a new fitting run. The [subsequent method](extension.md) uses at most
ten from scratch with the stronger rank-four promise.

On the small panel of 3,899 cases per statistic, including every marking
of each rooted shape through order seven, the unrepaired distance fit had
2,160 exact answers. The repaired version and the four smaller fits were
exact. Separately, the [lake records](../results/interaction-small/lake.json)
matched the earlier 530,148 pairwise answers on 568 meshes. There were
14,959 cases of two harmless single cuts losing one saving together, and
13,367 cases where two separate losses combined to only one. All per-edge
counts and products with signed nonuniform weights agreed.

## Practical cost

The [native experiment](../results/interaction-timing/) used signed
row weights. It computed an entire vector in each call. Entries are
microseconds per call, the median of nine family-specific medians.
Each family used eleven interleaved rounds. CPU and elapsed time
differ because the machine was shared. The quadratic method was
scheduled only at the two smaller sizes.

| Vertices | Projected CPU | Direct CPU | Columns CPU | Projected elapsed | Direct elapsed |
|---:|---:|---:|---:|---:|---:|
| 128 | 2.349 | 1.813 | 95.700 | 2.501 | 1.854 |
| 1,024 | 16.380 | 13.460 | 5,722 | 27.405 | 23.026 |
| 8,192 | 122 | 116 | — | 137.417 | 170.321 |
| 65,536 | 968 | 1,053 | — | 1,322.916 | 1,586 |
| 262,144 | 3,873 | 4,413 | — | 83,509 | 54,603.750 |

All 45 output digests were independently reconstructed on 3,033,216
vertices. The projection had lower CPU medians than direct linear
propagation in 14 of 45 comparisons, lower elapsed medians in 22.
The median direct-to-projected CPU ratio was 0.881. The median
column-to-projected CPU ratio was 181.85 across 18 small cases.
The practical result is competitive linear work with **no general
time advantage**. Computing and printing every matrix element would
still cost quadratic time.

The compiled projection uses 32 scratch bytes per vertex, direct
propagation 24, and the column method 12. All need 16 bytes per vertex
of numerical output and accept the same two integer arrays. Payload
excludes allocator overhead, the executable, the input and harness
copies. The native specialization checks the projection identities
and limits input order to ten million with absolute weights at most
one million. This keeps signed derivative sums within 64 bits.
The general Python interpreter computes exact rationals with bit costs
that can grow with order.

An earlier execution stopped before saving the final shift file. The
replay used the original frozen code per orientation and reassembled
the same answer order. A separate benchmark replay kept each timed
case intact and summed the individual clock spans. Timing excludes
unsaved attempts. Results and timing observations are stored separately.

## Reproduction

Run these commands from a checkout at the project root with the
[verification dependencies](../requirements-verify.txt). Choose fresh
destinations. The two longer panels use the original full revision as
their seed.

    python3 -m algofoundry.learn_interactions --out build/int-fit
    python3 -I verification/connections.py build/int-fit
    python3 -m algofoundry.interaction_panel --models build/int-fit --out build/int-small
    python3 -m algofoundry.interaction_shift --models build/int-fit --seed 2043a350149558d53da3143016e31686f03a752b --out build/int-large
    python3 -I verification/effects.py --records build/int-small --shift build/int-large
    python3 -m algofoundry.interaction_compile --out build/interaction_weights.hpp
    cmp kernels/interaction_weights.hpp build/interaction_weights.hpp
    python3 -I verification/interaction_times.py

To remeasure, run `python3 -m bench.interaction --seed 2043a350149558d53da3143016e31686f03a752b`.
Raw clocks are not expected to match. Recheck the new files with
`python3 -I verification/interaction_times.py build/interaction-timing`.
