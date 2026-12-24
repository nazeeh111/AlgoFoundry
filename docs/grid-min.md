# Minimum weighted depth inside a query rectangle

Given $m$ additions of signed constants to closed rectangles of a
zero-initialized $W$ by $H$ grid, answer any later query rectangle.
Return the minimum, the number of grid points attaining it and the
lexicographically first such point, comparing $x$ before $y$. To query
maximum depth, negate each input weight and negate the returned
`Best.value`. Keep the count and witness unchanged. Neither dimension
needs to be small.
The [implementation](../algofoundry/grid_min.py) uses Python integers.

```python
from algofoundry.grid_min import Grid

g = Grid(9, 8, [(1, 3, 2, 7, -1), (1, 2, 1, 5, -1)])
print(g.query(0, 8, 0, 7))    # Best(value=-2, count=8, x=1, y=2)
print(g.query(2, 8, 4, 6))    # Best(value=-2, count=2, x=2, y=4)
```

All endpoints are inclusive in the API. Supply updates and queries as
left, right, bottom, top, with the signed weight last for each update.
The query endpoints can be new. In the second example one of the
two minimizing rows meets the edge of an update.

## Claim and scope

**Theorem.** Write $n=m+2$. A static index takes $O(n\log n)$ time
and words to construct and answers an online rectangle query in
$O(\log n)$ time. This counts word operations. We assume coordinates,
partial sums, multiplicities and products through $WH$ fit in a
constant number of words and use constant-time arithmetic and bit scans
on words of at least $\lceil\log_2 n\rceil$ bits. Larger Python integers
incur their actual bit costs. No updates are allowed after preprocessing.

[Lau and Ritossa, full version of ITCS 2021, Lemma 8.2](https://arxiv.org/pdf/2101.02003#page=33)
give $O(n\log^2 n)$ preprocessing and space and $O(\log^2 n)$ query time
for Static 2D Grid Range with addition updates and maxima. The comparison
is to that lemma, which also serves a larger algorithm. It does not
change the exponent of their result for interleaved updates and queries.
The newer [di Gravina and Di Gregorio preprint, Section 7](https://arxiv.org/abs/2611.41763)
covers other update families including assignments. Its separable
profiles address a distinct setting. The bounds below say nothing about
assignment updates or dimensions above two. A targeted search on
24 December 2026 did not establish priority.

## Proof

Use half-open intervals internally. A summary of a nonempty set stores
its minimum cost, multiplicity and first witness. To merge disjoint
sets with equal minima, add multiplicities and take the earlier witness.
A constant cost shift changes just the minimum. If a cost on a product
set is a sum of one function of $x$ and one of $y$, add their minima,
multiply multiplicities and pair their earliest witnesses.

### A one-dimensional primitive

For an array of $s$ summaries on successive disjoint intervals of $x$,
we need a summary over any nonempty range of entries. Earliest witnesses
in different entries have the same order as their entries. Ordinary
constant-time range minima after linear preprocessing are standard.
See [Bender and Farach-Colton](https://ics.uci.edu/~eppstein/261/BenFar-LCA-00.pdf).
Here are full details for the count as well.

Divide the array into blocks of $\lfloor\log_2 s\rfloor+1$ entries,
possibly with a short last block. For each nonempty prefix of each block
store two bit masks. In the first mask keep the indices of suffix minima,
including ties. When appending a value pop all strictly greater values
from the right of the stack, then push its index. In the second mask
also pop equals. Thus, masked to a query's left endpoint and using the
prefix ending at its right endpoint, the lowest remaining bits give the
first and last minimizing entries. Each index is pushed and popped at
most once per mask. When pushing $j$ on the first stack, let $P_j$ equal
its multiplicity plus $P_i$ for the previous top $i$ if equal. An earlier
equal entry is still linked precisely when no strictly smaller value
has intervened. For first and last minimizing indices $a,b$ in a query,
the required mass is $P_b-P_a+\mathrm{count}_a$. A one-block query
therefore costs constant time and includes the first witness.

For complete blocks use a disjoint sparse table. At every dyadic
division of the block array store all suffix summaries of the left
half and prefix summaries of the right half. The highest differing
bit of the endpoints identifies the division for a query spanning
at least two complete blocks. A single complete block has its own
summary. Merge at most two partial blocks with this answer. Because
there are $O(s/\log(s+1))$ blocks and $O(\log(s+1))$ levels,
preprocessing and storage are linear. Small arrays including length
one are direct. A word with one extra bit or a constant number of
words suffices for the masks.

### Nested cuts

Compress $y$ using the update boundaries and domain ends. Construct a
balanced binary tree on the elementary $y$ intervals. For each update,
descend into all overlapping children until reaching a node covered
in full in $y$. Assign the update there and do not descend further
on that branch. The assigned nodes are disjoint for a given update.
Each level visits at most two partially covered nodes and at most four
children of such nodes, so one update visits $O(\log n)$ nodes.

Each node $v$ splits its $x$ axis using both boundaries of **all**
updates visiting it, plus the domain ends. Call each resulting interval
a slab of $v$. The cuts of a child are a subset of the parent's. There
are $O(n\log n)$ slabs over all nodes by the visit count. Sort once
by $x$ and pass the boundary events down in order. This also builds
the local function $D_v$ of $x$, the sum of updates assigned exactly
at $v$. For each edge, an ordered merge records the child slab containing
each parent slab and the parent indices of every child cut. Each node
has at most two children, so all this work is linear in the visit and
slab counts after sorting.

### The two passes

Fix a node $v$ with span $Y_v$. Write the total cost for $y\in Y_v$ as

$$
 A_v(x) + B_v(x,y).
$$

Here $A_v$ sums updates assigned to strict ancestors and is independent
of $y$. The subtree contribution $B_v$ includes $D_v$, is constant
in $x$ throughout each slab and can vary with $y$. An update meeting
$Y_v$ either stopped at an ancestor or, on the relevant branch, is
assigned in this subtree. This proves the decomposition.

1. Bottom up, for each slab compute the vertical summary of $B_v$
   on $Y_v$. At a leaf its value is $D_v$, with the whole span tied.
   At an internal node merge the two children's summaries for the
   containing child slabs and shift by $D_v$.
2. Top down, take as input the horizontal summary of $A_v$ separately
   on each slab. At the root every point has value zero. Build two
   one-dimensional indexes in slab order. The first stores the product
   of the horizontal and vertical summaries on each slab, hence the
   answer on that slab times $Y_v$. The second stores the horizontal
   summaries shifted by $D_v$. For child $w$, $A_w=A_v+D_v$. The second
   index gives its required inputs by taking the range of parent slabs
   comprising each child slab.

Both passes are linear in the total slab count. This finishes the
preprocessing bound. Simply using the precomputed horizontal minima
on a query's two end slabs would be incorrect because a minimizing
$x$ might lie outside the query.

### Clipping a new query without another logarithm

Find the two endpoint slabs at the root by binary search. Carry their
indices and the summaries of $A_v$ on **only the included part** of
each endpoint slab. When both endpoints lie in one slab, carry the
summary of the common intersection once. At the root these summaries
use zero cost and the actual included lengths.

If the node is covered in $y$, combine each clipped horizontal summary
with its slab's vertical summary. Merge with the first index on all
strictly intermediate slabs. If a query cuts a leaf in $y$, the vertical
cost is uniform. Use the second index on the interior, the two clipped
ancestor summaries shifted by their local values on the ends, and the
actual clipped $y$ length and first row.

Otherwise descend. The precomputed edge maps give the two endpoint
slabs of the child, and for each such slab the parent slab interval
that forms it. Intersect that interval with the current parent index
range. At most two parent slabs in the intersection have clipped
summaries. Shift these by $D_v$ and merge with the second index over
the remaining whole slabs. If both endpoints fall in one child slab,
use their common range and merge it only once. This gives exactly the
child invariant because $A_w=A_v+D_v$ at every included coordinate.

Each edge thus costs constant work, including all clipping, with no
search below the root. The query traverses the same kind of interval
cover in $y$ as an update, with up to two additional partial leaves.
The query time is $O(\log n)$. The returned minima and counts refer
to original grid positions even for unequal slab widths. $\square$

## Checks

```sh
python3 -m unittest discover -s tests -p test_grid_min.py
```

The tests compare every query of multiple small fields to direct
summation, check overlapping slabs and thin rectangles, test block
boundaries with many ties, and use an integer grid of side $2^{112}$.
A regression test counts slabs, table entries, edge transfers, node
visits and range reads for nested inputs through 256 updates.
The [deletion application](trace-fit.md) needs the count so that a
large set of tied fits is never replaced by a single convenient choice.
