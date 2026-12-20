# Skipping work without correcting the model

The [first edit index](index.md) recognizes the two winning state tables.
This leaves a concern about attribution. Could a fast implementation
already know the matching answer? We built a second compiler which can
execute **every candidate**, including the wrong ones, without consulting
a matching solver. It also handles location-dependent rules and signed
costs unrelated to matching.

Use a forest with a fixed rooting and a one-bit state at each vertex.
The state at v is any fixed constant-time function Fᵥ(d, h) of its
number of children d and the number h of them in state one. Let cᵥ(b)
be an integer attached to each state. A query removes k distinct edges,
retains all resulting components, and asks for the new sum of cᵥ over
the entire forest. All changes are relative to the original input.
The theorem assumes constant-time word operations and sums that fit
in a word.

**Theorem.** After O(n) preprocessing and storage, the sum can be
computed in O(k+1) time for child endpoints supplied in DFS preorder,
or O(1 + k log(k+1)) time when sorted internally, using O(k+1) query
storage. The output is the value of the supplied program even if its
predictions are wildly wrong. The result applies to arbitrary degree.
A node cost depending on the current arity as well as the state would
require a modification.

## How to use it

Compile with C++17. The [implementation](../kernels/binary.hpp) is
header-only. Parents precede children and −1 denotes a root. The
following uses the released charge program. Both alternatives matched
the independent reference on all [recorded inputs](../results/edit-test/).

```cpp
#include "kernels/binary.hpp"
#include <cassert>
int main() {
    af::Ints p{-1, 0, 1, 2, 3};
    af::Machine model(af::Program{{0, 1, 1}, {1, 0}, {1, 0}});
    af::BinaryIndex<af::Machine> engine(p, model);
    af::Ints edits{2, 1};
    assert(engine.base() == 2);
    assert(engine.query(edits) == 1);
    engine.order(edits);
    assert(engine.ordered(edits) == 1);
}
```

To provide a different program implement `state(vertex, arity, ones)`
and `value(vertex, bit)` on a deterministic rule object as in the
[nonlinear tests](../tests/binary.cpp). Supply a vertex of the original
forest to block the edge from its parent. Root IDs are invalid. Duplicates
are idempotent and are charged as input positions. `ordered` checks
the ordering produced by `order`. Parent-first numbering by itself need
not be preorder. The machine adapter checks its operation table for
associativity. The general engine does not require an associative
operation. The implementation uses signed 64-bit totals and a limit
of 2²⁸ vertices. Users must choose costs that fit all intermediate sums.

## Proof

**Preprocess.** Store the arity dᵥ, count hᵥ, and bit bᵥ of every node.
Define its change on toggling by wᵥ = cᵥ(1−bᵥ) − cᵥ(bᵥ) and the
inclusive root-to-vertex prefix Wᵥ of these changes. Use an artificial
root with W = 0 and no charge to join components. Let stop(v) be the
first strict ancestor whose state would remain unchanged in response to
a single toggle at v. For a real parent p recompute

    Fₚ(dₚ, hₚ + 1 − 2bᵥ).

If this equals bₚ, set stop(v) to p. Otherwise p toggles and stop(v)
equals stop(p). For an original root set stop(v) to the artificial
root. A bottom-up pass and a top-down pass suffice. The key is that
once a Boolean state changes we know its new value. A third state
would leave more than one possible destination.

**Find the relevant forks.** Mark only cut children and the artificial
root. Their virtual tree adds the lowest common ancestors of consecutive
marks in preorder. Every fork between changed branches occurs among
these ancestors. Descendants of a child form a contiguous interval,
so the transition between two occupied child intervals witnesses the
fork. On any open virtual edge at most one original child can supply
a change. No cut child is in its interior.

A stack stores the active root-to-last-mark path. At the next mark
find its lowest common ancestor with the previous mark. Finalize and
pop every completed subtree, inserting a frame at the common ancestor
if needed. Then push the new mark. Since a completed subtree is an
interval it cannot be entered again. This is the standard virtual-tree
construction. At most one fork is added per new mark. Each frame
carries changes in arity and incoming one-count.

**Resolve a segment.** Suppose x is finalized and a is its virtual parent.
Apply Fₓ once with the corrected input counts. Pay wₓ if x flips.
A cut at x prevents transmission of its new value.

1. For a cut with original parent p = a, decrement the arity at a
   and subtract the original bₓ from its incoming count. Stop.
2. For a cut with p strictly inside the segment, compute
   Fₚ(dₚ−1, hₚ−bₓ). No other change reaches p from below, by the
   fork property. If p keeps its state, stop. Otherwise pay wₚ
   and use p as the starting toggle z.
3. For an intact edge take z = x if x flipped. Otherwise stop.

For the remaining single toggle at z, put s = stop(z). If s is strictly
below a, add W(parent(z)) − W(s) and stop. Otherwise add
W(parent(z)) − W(a). This pays exactly the flipped interior nodes,
excluding both z and the destination. In the latter case a real
destination a receives a toggled child y. Add 1−2bᵧ to its pending
count. **Equality s = a must transmit the input change.** A parent
insensitive to one change may respond to several changes together.

The required child y can be found in constant time. Take the DFS Euler
tour with the parent repeated after each child. In the interval from
the first visit to a to the first visit to z, the rightmost vertex of
minimum depth is the last visit to a before entering the child subtree
containing z. Its successor is y. Choosing the leftmost minimum would
fail for later child subtrees. The same constant-time range-minimum
structure used for common ancestors suffices with the rightmost tie rule.

**Induction.** Before finalizing a frame its two pending changes are
the exact effects of all finalized descendant segments on the immediate
child counts. The three cases above either account for a removed child,
transmit a single surviving bit change or stop below the parent. Open
segments have disjoint interiors. Thus each changed vertex is charged
exactly once and the invariant holds at the next frame. At the artificial
root only the accumulated sum matters. There are O(k) constant-time
operations following any required sorting. The plus/minus-one Euler
range-minimum index has linear construction and space as described in
the [first analysis](index.md).

## Why input order matters

Here is a lower bound for a **restricted comparison model**. It is
not a word-RAM lower bound. On a path with n vertices, key p denotes
the cut between positions p and p+1, numbered starting at one. Suppose
the query procedure can inspect the parity of each key and compare two
keys, with no other access to the positions. The end positions 0 and n
are fixed. A sorted list of cuts partitions the path into gaps. The
matching count is (n minus the number of odd gaps) divided by two.
An odd gap is exactly a change of parity between consecutive positions.

Fix k labeled keys, with ⌈k/2⌉ odd and ⌊k/2⌋ even, and choose n = 2k+3
if k is even and n = 2k+2 otherwise. Every order of the labeled keys
can be realized with these parities by successive increments of one or
two. The final position has the parity of k+1. There are
⌈k/2⌉! ⌊k/2⌋! fully alternating orders, each with k+1 odd gaps.
Interchanging any adjacent pair of keys in such an order removes two
parity changes, increasing the count by one. The transcript must
therefore compare each adjacent pair of labels in that order. Otherwise
the swapped order gives exactly the same comparison outcomes. All
adjacencies together determine the full order, so distinct alternating
orders reach distinct leaves. A deterministic binary comparison tree
requires Ω(k log k) worst-case comparisons. The argument allows any
fixed preprocessing independent of the variable keys. It excludes
integer indexing, radix methods and tests against arbitrary thresholds.
The linear algorithm on ordered lists and the sorter for general trees
are compatible with this restricted statement.

## Checks and limitations

The [plan](https://github.com/nazeeh111/AlgoFoundry/blob/e173b47967e83979462b1283d25550f80ac7d0ef/docs/binary-plan.md)
predated implementation of this generalization. The earlier
[charge models](edits.md) and experiments stayed fixed. For each of 96
state tables we built a new index on each of 432 oriented inputs, then
compared arbitrary and ordered calls with every saved forecast.
Each interface reproduced **all 285,120 forecasts**, including
**255,100 incorrect** ones. No solver can substitute optimal answers
and pass this test. We also checked 9,600 cases with nonlinear rules
and signed costs, 3,254 tour-successor queries, malformed inputs and
the alternating-order argument on keys through size nine.

    python3 -I verification/binary.py --out build/binary.json
    python3 -m bench.binary --out build/new-times
    python3 -I verification/edit_measurements.py binary

Only the first two commands create files. The last checks the published
timings, answer rows and input digest. The generic compiler is a result
of analyzing the learned program. We designed this data structure.
We did not train the model to invent virtual trees, range minima
or a sensitivity index.

## Matched measurements

These are process microseconds per query, medians of 11 interleaved
rounds after warm-up. Each query disables eight edges. Each batch
contains 64 such inputs with different random draws. Sorted and
unsorted refer to the **same compiler**, with input preparation
already done in the sorted column. Only the unsorted column includes
copying and sorting the cut list. The specialized index is the earlier
two-sort method on the same fresh inputs. The last two columns are
ordinary incremental propagation and its faster-on-paths version that
can jump through single-child parents.

| Family | Specialized | Unsorted | Sorted | Incremental | Unary jumps |
|---|---:|---:|---:|---:|---:|
| Path | 12.844 | 6.562 | 1.766 | 421.172 | 2.172 |
| Binary | 3.453 | 0.797 | 0.681 | 0.203 | 0.315 |
| Prüfer | 2.750 | 0.703 | 0.662 | 0.828 | 1.328 |
| Recursive | 1.516 | 0.719 | 0.457 | 0.375 | 0.391 |
| Series | 7.562 | 3.281 | 3.445 | 145.281 | 166.953 |
| Mixed | 3.547 | 0.781 | 0.888 | 0.828 | 1.203 |

Across six families and four query sizes, the unsorted general method
had a lower CPU median than the original specialized one in all 24
cells. The median of the 24 time ratios was 1.78. The ordered interface
improved on sorting internally in 16 cells. Plain propagation was the
sole winner in 13 cells, unary jumps in two, and the general method
in eight, including five with sorted inputs. At two cuts on a Prüfer
tree the first two methods tied at 78.125 nanoseconds.

Series and Mixed have 65,535 vertices, and each other tree has 65,536.
The general index took 2.75 to 5.01 CPU milliseconds to prepare. Its
static payload for a 65,536-vertex tree was 3,940,544 bytes against
3,088,536 for the old index. On the measured eight-cut path case the
extra preparation took 443 microseconds. Saving 6.282 microseconds
per unsorted query would amortize that difference after approximately
71 queries against the old index. Unary jumps were cheaper per query
there. For all groups, including elapsed times, see the [observations
and summaries](../results/binary-time/). The host was contended and
the [earlier negative control](mesh.md#further-test-of-memory-order)
demonstrates timing variability. These comparisons concern specific
implementations. They do not isolate the effect of learned parameters
on speed or establish state of the art.

## Query workspace

The reported payload counts elements in fixed arrays. Temporary and
retained scratch are separate. With four-byte integers and the tested
structure layout, these are bounds on requested element storage for
`k` input restrictions and `n` vertices.

* The two-sort index uses at most `4k+1` four-byte keys and that many
  12-byte frames. Both lists are local to the call.
* The general index reserves `2k+1` 16-byte frames. The unsorted
  interface also copies `k` four-byte keys for an lvalue input. The
  ordered interface takes a reference and uses no copy. Both release
  the frames on return.
* Plain and unary propagation keep the capacity of their heap and
  touched lists between calls. At most `k` four-byte IDs are pending,
  since one pop adds at most one parent. At most `n` IDs are touched,
  since a vertex is queued at most once in reverse topological order.
  Unary propagation also keeps space for up to `k` pairs of integers.

These bounds exclude vector headers, spare capacity, allocation overhead,
stack frames (including logarithmic sorting depth) and the caller's batch.
The timing harness holds both raw and preordered lists. Supplying the
latter can require additional work and storage at the caller.
