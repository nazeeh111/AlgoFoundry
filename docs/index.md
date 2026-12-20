# Pricing several restrictions without rebuilding a circuit

The [learned charge rule](edits.md) can emit a circuit and prove its
minimum length in one traversal of a forest. Suppose we want only the
length for many alternative sets of **forbidden sharing opportunities**.
Running a new traversal per query is wasteful on a long path. A count
can change at many vertices and still have almost no net change.

The [C++ index](../kernels/edits.hpp) uses this cancellation. Its
construction is human work. It accepts either learned encoding of the
certified rule, and rejects other state tables. It supports independent
queries against the same base tree or forest. Each request blocks any
set of edges. It neither commits the changes nor removes terms from
the requested sums.

## Interface

Parents must precede children. Use −1 for each root. An edit identifies
the child endpoint of an incoming edge. The returned value is savings
relative to direct evaluation. Subtract it from twice the original edge
count to obtain additions. For a three-site chain both individual edits
are free but the joint edit costs one.

```cpp
#include "kernels/dispatch.hpp"
#include <cassert>
int main() {
    af::Ints parent{-1, 0, 1};
    // Decoded model/edits.json, in order of population, input bit, state.
    af::Program model{{0, 1, 1}, {1, 0}, {1, 0}};
    af::Index index(parent, model);
    assert(index.query({1}) == 1 && index.query({2}) == 1);
    assert(index.query({2, 1}) == 0);
    af::Dispatcher worker(parent, model);
    assert(worker.query({1, 2}).savings == 0);
}
```

`Index` is immutable. `Dispatcher` uses reusable mutable scratch space
and should have one owner per concurrent worker. Passing the wrong
parent representation or blocking a root is an error. Duplicate
restrictions are idempotent. The supplied implementation limits the
forest to 2²⁸ vertices. The benchmark loader also limits the size of
one input to a million vertices.

## What gets precomputed

Number vertices in a parent-first order. Write q(v) = 1 if v can offer
itself to its parent and h(v) for the number of children with q = 1.
Then q(v) = [h(v) = 0] and its contribution to savings is 1 − q(v).
A change in one child flips the parent's bit exactly if all the **other**
children send zero, assuming their bits do not change.

Store q implicitly via h. For each vertex v with parent p, set

    run(v) = 1 + run(p)    if h(p) = q(v)
             0              otherwise

Roots have run zero. This counts how many successive ancestors would
flip in response to a change in v, with all off-path children held
fixed. A single restriction at v removes its contribution to h(p).
If q(v) is zero nothing changes. Otherwise there is one less saving
precisely when run(v) is odd.

For multiple edits the held-fixed assumption can fail. Both children
of a parent could cease to be available at once. Simply adding the
single-edit losses fails on the [lake inputs](edits.md#the-new-objective).

## A query on k edits

Join the trees under an artificial sentinel which carries no charge.
Take the sentinel, both endpoints of every edit, and the lowest common
ancestor of each consecutive pair of these marked vertices in DFS
order. Sort and deduplicate. In this list make the nearest strict
ancestor of each vertex its parent. This virtual tree has at most
4k + 1 vertices.

* Every fork on the union of paths toward the root is included. Marked
  descendants in two different child subtrees meet at a boundary
  between consecutive groups in DFS order. The lowest common ancestor
  there is the fork. Thus on an open segment between consecutive
  virtual vertices only one child can have changed, and no cut
  lies inside the segment.
* Initialize the change in h at the parent of every cut v with −q(v).
  In a bottom-up pass, merge changes from still-connected children
  before recomputing the new bit. A cut child may affect its own subtree
  cost. It sends no new information across that cut.
* At a vertex v whose bit changed by d, the local cost change is −d.
  For a non-cut v let L be the number of strict interior vertices
  before the next virtual ancestor. Exactly min(L, run(v)) of them
  flip. Changes alternate in sign. A run of even total length,
  including v, cancels. An odd length contributes −d. For a cut v
  the length is just one.
* When all L interior vertices flip and the connection is intact, pass
  (−1)^L d to the ancestor's accumulator. In particular, for L = 0
  pass d without assuming this ancestor will flip. Ignore messages
  arriving at the sentinel.

The invariants are that each processed segment pays for its own interior
vertices once and that each pending accumulator contains the exact change
in the incoming count from processed and removed children. They hold
at the leaves by definition. The open-segment property just proved
makes the alternating update valid and preserves both invariants.
The sentinel ends the calculation with the exact difference in cost.

The DFS tour has adjacent depths differing by one. Block the tour in
lengths of half the base-two logarithm, rounded down with minimum one.
Tabulate within-block minima for every possible sequence of signs.
There are O(√n) such patterns with O(log² n) entries each. A sparse table
over O(n/log n) block minima takes O(n) space and construction work.
This gives constant-time lowest common ancestors. The index uses O(n)
preprocessing and space. A single edit is O(1). For k ≥ 2, comparison
sorting and the endpoint lookups take O(k log k) time, with O(k) temporary
space. This proof concerns the count. Emitting a full circuit still
takes at least its output size.

## Measured comparison

The [original plan](edits-eval.md) used three sizes per family. Each
sparse batch at fixed size consisted of 64 different query draws.
The dense case used eight draws. Algorithms saw the same sets. The
native verifier reconstructed a matching by removing leaves. Every
timed invocation was checked against the reference, outside the timed
region. A further Python check computes all answers again by minimizing
vertex covers. See the [recorded observations](../results/edit-bench/)
and [standalone replay](../verification/edit_measurements.py).

These are median microseconds per eight-edge query in the 65,536-site
panel, over 11 randomized interleaved rounds after warm-up. CPU is process
time on one ARM64 host. Elapsed time varied greatly with descheduling.

| Family | Scan CPU | Propagate CPU | Index CPU | Scan elapsed | Propagate elapsed | Index elapsed |
|---|---:|---:|---:|---:|---:|---:|
| Path | 115.44 | 520.28 | 6.67 | 2,235.42 | 21,015.99 | 7.08 |
| Binary | 122.20 | 0.47 | 5.75 | 5,127.33 | 0.66 | 5.79 |
| Comb | 130.98 | 0.48 | 7.03 | 5,848.75 | 0.48 | 7.05 |
| Broom | 121.31 | 195.55 | 6.62 | 6,697.21 | 9,655.75 | 199.31 |
| Prüfer | 532.95 | 1.25 | 6.81 | 24,869.94 | 2.05 | 264.40 |
| Recursive | 532.77 | 1.40 | 14.72 | 23,942.41 | 1.41 | 32.71 |

The index outran the scan on all six panels but beat ordinary incremental
propagation on only two. With a quarter of edges blocked the scan won
on all six. A dense array lookup was a faster single-edit option. Its
reported preparation in the first benchmark is **additional** to
constructing the index from which it was populated. A dedicated lookup
can instead be derived from the runs alone.

The index required 3,088,536 bytes of static array payload at this size,
against 393,216 for scanning and 917,504 for propagation. This excludes
allocator overhead and dynamic scratch. Median index preparation was
2.26 to 4.37 CPU ms across the six. Against scanning, the extra construction
cost would take about 8 to 25 eight-edit requests to recover if these
medians held. That calculation does not imply an advantage over an
incremental method that is already faster per query.

## Follow-up comparison

We [fixed a dispatch rule](https://github.com/nazeeh111/AlgoFoundry/blob/0d51c85f8d5ed340ffdb748df4a2de3d09dad634/docs/dispatch-plan.md)
before generating new batches. Singleton requests use the index. If
n ≤ 8k times the bit length of k, scan. Otherwise process up to 4k
dirty nodes in descending parent order. Each affected parent is queued
once. If more work remains, reset the mutable scratch state and run the
sparse index from the original tree. The heap size is O(k), since a
processed node can enqueue only its parent. For a set of k distinct
edits this bounds the query work by O(min(n, k log(k+1))) with O(n)
persistent storage. The additional unary-chain control jumps only
through runs of parents with a single child. It uses the nearest
intervening cut on each chain as a stopping point.

Both new families have 65,535 vertices. In **Series**, every spine
vertex has an attached path of two vertices. Its neighbor in that
branch is charged and sends no offer to the spine. A change can thus
propagate through a vertex with multiple children. In **Mixed**, an
independent fair coin at each site sometimes replaces this two-vertex
branch with two leaves. Then a local change need not travel far.
The other six families have 65,536 vertices and use fresh batches.
These two new families are designed stress cases.

| Family | Scan | Propagate | Unary jumps | Index | Adaptive | Restarts / 64 |
|---|---:|---:|---:|---:|---:|---:|
| Path | 84.172 | 367.906 | 0.695 | 3.547 | 5.109 | 63 |
| Binary | 95.281 | 0.243 | 0.484 | 4.188 | 0.182 | 0 |
| Comb | 109.547 | 0.310 | 0.408 | 5.375 | 0.250 | 0 |
| Broom | 92.547 | 146.500 | 0.573 | 4.672 | 5.094 | 58 |
| Prüfer | 426.906 | 0.896 | 2.547 | 5.859 | 1.070 | 0 |
| Recursive | 437.047 | 1.070 | 1.055 | 6.125 | 0.875 | 0 |
| Series | 102.250 | 124.641 | 143.797 | 7.188 | 7.703 | 60 |
| Mixed | 208.828 | 0.383 | 0.613 | 5.297 | 0.324 | 0 |

The table uses median CPU microseconds per eight-edge query in the
[follow-up](../results/dispatch/). Each round times a batch. The number
of repetitions can differ across methods to allow short calls to be
measured. Every answer must still agree. For Series, median elapsed
times in the same column order were 1,351.74, 4,098.63, 3,795.59, 13.40
and 7.86 microseconds. Even the order of the two fastest methods changes
across clocks. This is an illustration of work done, not a service
latency estimate.

Unary jumps were the strongest sparse control for the path and broom.
The index handled Series in 7.19 CPU microseconds, where unary jumps
took 143.80. Adaptive propagation retained most of this advantage while
avoiding the higher overhead of the index on the five families with no
restart at eight cuts. The adaptive structure used about 4.40 MB of
static numerical arrays and took 1.95 to 4.18 CPU milliseconds to build.
Compared with a 7.70 microsecond adaptive query on Series, the 2.15 ms
setup cost is substantial. Repeated queries on a fixed tree are the
intended workload. At one edit lookup won everywhere. At a quarter of
the edges a direct scan or its equivalent adaptive scan always won.
There is no representative sample of production graphs in this
comparison, or comparison with all other dynamic matching methods.

The first run and this follow-up took 1,213 and 864 seconds elapsed
respectively, including input preparation and access to a shared CPU.
The [test](../tests/edits.cpp) compares every restriction set on 5,913
small topologically numbered forests, 64,000 common-ancestor queries,
20,000 mixed changes and 5,000 sets on a 200,001-node path. See
[verification commands](reproduction.md#reproduce-transfer-from-the-failed-comparison).

## Removing the matching-specific guard

The [Boolean program compiler](binary.md) generalizes the index to
all 96 candidates. For DFS-ordered inputs it answers k simultaneous
restrictions in O(k+1) time after linear preprocessing, including for
rules that compute the wrong function. It includes separate measurements
for its internal sorter so a caller need not supply the order for free.
