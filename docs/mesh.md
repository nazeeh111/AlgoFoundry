# When the order of the triangles gives away the answer

A learned rule compiled 568 mesh operators to the exact minimum of
**24,465 additions** per scalar sweep, down from 32,404. A simple
algorithm that always takes the first available edge got the same result.
Reversing that order made it miss the minimum on 254 meshes. The input
numbering itself carries an elimination order.

This is a follow-up to the [paper](../paper/paper.pdf).
We [published the inputs, predictions and comparisons](https://github.com/nazeeh111/AlgoFoundry/blob/454c05eee4da1a0f5c6b41fbf9bd9bcdbef08586/docs/mesh-plan.md)
before running these policies on them. All checkpoints are frozen.
[Commands to reproduce the measurements](reproduction.md#post-manuscript-mesh-study)
run on one CPU thread.

## A real outline and a synthetic operator

For each triangle add its feature vector to the features of every triangle
sharing a side. These are unweighted closed neighborhoods of the face dual.
For example, cell 1 of a three-cell path needs `x0 + x1 + x2`. We can form
`x0 + x1` once, return it for cell 0 and reuse it at cell 1. We cannot
simultaneously use `x1 + x2` at cell 1 without counting `x1` twice.

The [Natural Earth data](../data/README.md) have 25 and 275 features at
two scales. All 284 single rings passed. We excluded 16 polygons with
holes as specified. We used exact integer predicates after decimal
scaling. At each ear clipping step we tried the shortest valid diagonal,
then repeated the entire experiment choosing the longest valid diagonal.
A separate implementation checked every ear against the eligible ones,
the source coordinates, the absence of crossings, area and edge incidence.
The triangulations determine **different linear operators**. Comparing
them examines robustness to geometry. No lake dynamics are inferred.

| Layer | Diagonal | Meshes | Faces | Direct | Minimum | First edge in reverse order, exact |
|---|---|---:|---:|---:|---:|---:|
| 110m | Short | 25 | 400 | 750 | 569 | 13 |
| 110m | Long | 25 | 400 | 750 | 565 | 19 |
| 50m | Short | 259 | 7,985 | 15,452 | 11,708 | 93 |
| 50m | Long | 259 | 7,985 | 15,452 | 11,623 | 189 |
| Total | Both | 568 | 16,770 | 32,404 | 24,465 | 314 |

There are 427 distinct unrooted tree shapes. In 426 meshes a diagonal
entry participates in three witnesses, a case rejected by the earlier
two-witness interface. The largest face count is 254. Repeated shapes,
two panels per polygon and overlap between scales make these descriptive
counts unsuitable for independent-sample uncertainty estimates.

## What is optimal?

**Proposition.** For a simple graph with no triangles or four-cycles,
the least number of binary additions computing all closed neighborhoods
is `2m − ν`. Here m is the number of edges and ν the maximum matching
size. Each feature is an independent symbol. Arbitrary reuse is free.
The claim is per channel, with no cancellation, division, approximation
or additional operations.

**Proof.** Direct cost is the sum of the degrees. If u and v are adjacent,
their closed neighborhoods intersect in precisely u and v. Otherwise
they have at most one common member. Use symmetry to interchange rows
and columns. Thus the only input pairs occurring twice correspond to
edges, and the only rows consuming such a pair are the same two
endpoints. No three inputs occur together in two rows.

Discard unused gates. Expanding each output gives a binary tree with
distinct leaves. Repeated use of a gate within one output would violate
that condition. Across different outputs the only possible shared gates
are sums of two inputs, each counted twice in the expansion. They save
one addition apiece. Two such edges meeting at v would both require
the input v in row v, an impossibility. Hence the savings form a
matching even if many witnesses meet at the same entry. Conversely,
computing one pair for each matched edge and reducing each residual
row constructs the stated bound. This argument also holds with isolated
vertices. It does not extend to a triangle, whose three rows are identical.

Every accepted polygon with n vertices yields n−2 faces and n−3
interior edges. The dual is connected, hence a tree, of degree at most
three. We provide a matching and vertex cover of equal size for **every**
mesh. A cover must touch every matched edge. Equality proves maximal
cardinality directly. The [standalone verifier](../verification/mesh.py)
also expands all 10,792 emitted programs as disjoint bit sets and checks
every assigned output, without using a matching package.

## Why the learned rule transfers, and why depth disappears

A potential savings is an edge of the dual. Two savings conflict when
their edges meet. The conflict graph is the line graph of the tree.
Each degree-three vertex creates a triangle and each degree-two
vertex a link. The resulting cactus has maximum degree four. Choosing
a savings removes all edges incident to either endpoint and leaves the
line graph of a forest. The [proved priority](boundary.md) therefore
applies at every step. Only the input adapter changed. The earlier
general-purpose compiler still refuses instances outside its contract.

In fact **one** expansion round suffices here. A conflict vertex of
degree two comes from an edge with endpoint degrees (2,2) or (1,3).
The former run lies on a chain in the tree. Every nonempty interval
of these vertices has two distinct exits. The latter kind belongs to
a triangle. One pendant edge at the junction has two distinct exits.
Two pendant edges see the same single exit after one round. With three
pendant edges the entire triangle has no exits. These cases exhaust
the degree-two components, including after deletions. The learned
comparison tests exactly one distinct exit. It consequently gives the
same scores after any positive number of rounds or at convergence.
Both tie orders confirmed identical eight-round and closure choices
on every instance. These inputs cannot demonstrate a benefit from
learning when to stop.

The earliest-edge baseline has another guarantee. An ear leaves just
one diagonal toward the still uncut polygon. Each face except the last
therefore has exactly one neighbor with a greater index. Take the
lexicographically smallest available edge. Its smaller endpoint has no
remaining earlier neighbor and at most one later neighbor. It is a leaf.
Some maximum matching includes this edge, since a different edge covering
the neighbor can be exchanged for it. Delete both endpoints and repeat.
The ordering property persists under deletion. In the reverse order
even the path `0 — 3 — 2 — 1` can lose a saving by first taking `2 — 3`.

## Results and controls

| Single pass | Additions | Exact out of 568 | Largest excess |
|---|---:|---:|---:|
| Compiled closure | 24,465 | 568 | 0 |
| Earliest edge | 24,465 | 568 | 0 |
| Latest edge | 24,875 | 314 | 10 |
| Minimum degree | 24,465 | 568 | 0 |
| Minimum degree, reversed ties | 24,472 | 561 | 1 |
| Neighbor degree sum, either tie order | 24,465 | 568 | 0 |
| First fit from 225 source filters | 24,534 | 514 | 6 |
| Same, reversed ties | 24,612 | 459 | 7 |
| Eight rounds or closure, either tie order | 24,465 | 568 | 0 |
| AF3 initial, dense and final, each | 24,465 | 568 | 0 |
| Earlier frozen local | 24,541 | 494 | 2 |
| Frequency | 24,465 | 568 | 0 |
| Explicit leaf matching | 24,465 | 568 | 0 |

AF3 uses seed 101. The native action budget was 512, more than the
number of repeated pairs on these inputs. The five native actors ran
with their ordinary tie discipline. The six explicit graph rules ran
in both orders. The remaining two methods were the compiled rule and
the matching solver. The [summary and raw programs](../results/mesh/)
record the scores, not just the best policy. The Aral Sea outline
at layer 50m, index 2, with short diagonals shows the largest reversal
loss, 397 additions against 387.

[Planning measurements](../results/mesh-cost.json) include 137 ms for
compiled selection on the prepared conflict graphs and 19 ms for leaf
matching on the already available trees, summed over both panels and
scales. This is Python process time. The 20.29 s parent total excludes
CPU spent in native subprocesses. The complete evaluation elapsed
1,092.81 s under heavy shared load. The dispatch entries cannot measure
native inference speed.

## Numerical execution

We timed one CPU thread with Float32, three independently changing
arrays of signed multiples of 1/512 and 11 interleaved rounds per
condition after warm-up. An independent double-precision gather checked
every value for every field. Direct uses unrolled degree-specific loops.
Direct in plan order visits the same rows as fusion, in that order,
but computes both sums separately. Fusion computes one vector pair sum
and extends it for two outputs. Each unmatched row runs separately.
The timed region excludes planning and includes no output allocation.

| Layer and ear | 1 channel | 16 | 64 | 256 | Direct in plan order, 256 |
|---|---:|---:|---:|---:|---:|
| 110m short | 1.369 | 1.302 | 1.101 | 0.472 | 0.541 |
| 110m long | 1.335 | 1.359 | 1.176 | 0.735 | 0.796 |
| 50m short | 1.693 | 0.733 | 0.717 | 0.732 | 0.681 |
| 50m long | 1.690 | 1.110 | 0.670 | 0.646 | 0.659 |

Values are the median direct process time per sweep divided by the
corresponding median time in the compiled plan. The last column uses
the direct-order control as denominator. Values above one favor the
tested plan. At one channel the simple earliest-edge plan gives
1.365, 1.432, 1.595 and 1.481. At 256 channels the direct-order plan also
lost on all panels in this run. Neither matching optimality nor
the arithmetic reduction predicts steady throughput on its own.

The [raw rounds](../results/mesh-timing/rounds.csv) also include elapsed
time and [the summary](../results/mesh-timing/summary.json) includes
plan sizes and logical feature reads. Clock descheduling on this machine
was substantial. For the 110m long panel at one channel the CPU ratio
was 1.335 and the elapsed ratio only 0.313. No latency guarantee or
universal speed advantage follows. For n faces, c components and k
paired edges, fusion has 3n − 2c − 2k logical feature reads per
channel. These counts do not measure cache misses.

Signed dyadic values keep all intermediate sums exact in this test.
For arbitrary Float32, take cell 1 on a three-cell path, with inputs
`(−2^24, 2^24, 1)`. Adding the center to the first neighbor and then
the last gives 1. Fusing the center with the last first gives 0 after
rounding to nearest, ties to even. See the [regression tests](../tests/test_mesh.py).
They also check 1,310 labeled subcubic trees of orders two through six
and compare all 140 through order five against a separate exhaustive
circuit search over disjoint binary splits.

## Relation to existing algorithms

[Jia et al.](https://arxiv.org/abs/1906.03707) develop graph aggregation
with intermediate reuse. [On Greedy Approaches to Hierarchical
Aggregation](https://arxiv.org/abs/2102.01730) studies related optimization
questions. Tree matching, graph aggregation and ear clipping are classical.
We use the exact reduction to determine what the frozen policies actually
do outside their initial input adapter. We have no evidence here of an
improvement over the structural algorithms.

## Further test of memory order

After seeing the reversal we propose an exploratory paired comparison.
Keep every selected edge fixed. Compare the original layout, packing
successive matched pairs into adjacent physical rows and placing the
remaining rows last, and doing that packing within each polygon instead.
Use identical mathematical inputs after relabeling. Also visit the same
pairs in order of smaller original endpoint, in reverse of the compiled
order and in a fixed random permutation. The direct plans use the same
physical buffers as the competing fusion plans. Check that the new
indices are permutations. Measure the direct traversal of the packed
layout, which need not be as fast as the original direct baseline.
We expect packing to reduce the traversal penalty for wide vectors.
All these are steady-state comparisons assuming the chosen layout is
already resident. They do not charge for moving data into or out of it.

The following ratios use the same numerator. We divide the fresh
original-layout direct time by the time of the named plan,
at 256 channels. Original, packed and blocked mean the layouts described
above, in that order. Each has its own direct and fused timings.

| Panel | Original direct | Original fused | Packed direct | Packed fused | Blocked direct | Blocked fused |
|---|---:|---:|---:|---:|---:|---:|
| 110m short | 1.000 | 1.239 | 1.126 | 1.036 | 1.214 | 1.137 |
| 110m long | 1.000 | 1.138 | 1.067 | 1.280 | 1.079 | 1.062 |
| 50m short | 1.000 | 0.839 | 0.923 | 1.290 | 1.151 | 0.934 |
| 50m long | 1.000 | 0.537 | 0.697 | 0.806 | 0.764 | 0.661 |

In both 50m panels packing improved fusion relative to its own original
traversal. Only one then beat the original direct baseline. On the
110m inputs repeating the original comparison already **changed the
sign** of the result. In the fresh original-layout run a random order
of the same pairs gave ratios 0.879, 0.599, 0.436 and 0.303. Shuffling lost to the
compiled order in 11 and 10 of the 11 rounds on the 50m panels.

There is a stringent negative control. Global packing makes the two
direct methods visit **identical rows in identical order** using the
same kernel. Their plan arrays are still allocated separately. On 50m
short at 256 channels, their medians were 2.083 and 1.693 ms per sweep,
with the second lower in 10 of 11 rounds. On 50m long at 64 channels
the ratio reached 1.636. Different layouts ran in separate batches and
the host was shared. Variation under identical traversal limits causal
interpretation even when shuffling changed the observed timing. We
cannot assign these differences to traversal alone or claim a
reproducible speedup from packing. See the
[code](../bench/layout.py), [measurements](../results/mesh-layout/)
and [arithmetic audit of all 4,224 timings](../verification/mesh_timing.py).
An initial statistics check mistook the new traversal names for direct
methods and rejected the run before saving any measurements. We fixed
the check and reran every layout.
