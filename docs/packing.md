# Exact reuse on a perforated grid

This is an analytical consequence of the [component argument](witnesses.md).
It is independent of how well the neural proposal policy performs.

## Sparse intersections

Call a family of distinct four-entry witnesses linear if any two intersect
in at most one entry. Form a graph H whose vertices are the distinct
witnesses. Join witnesses that intersect. Then the optimal number of
additions is the direct cost minus the independence number of H.

For achievability, choose pairwise disjoint witnesses. In each, combine the
two occurrences of one forward pair into a fresh input. This saves one
addition per witness. Finish each row directly.

For necessity, use the arbitrary-subset forward contraction sequence for an
optimal circuit. A group of three disjoint pairs would give two distinct
witnesses sharing a pair, contrary to linearity. A size-two contraction
therefore saves exactly one. A later witness containing the new symbol must
contain both of its occurrences, because the symbol must occur on the same
side of two occurrences of a repeated pair. Its lift intersects the chosen
witness at those two entries and cannot equal it, since the other two were
deleted. This is impossible. Witnesses avoiding the new symbol are exactly
the old witnesses disjoint from the chosen one. Induction leaves an
independent set. This covers arbitrary sharing at arbitrary depth. A
nonlinear family can exploit deeper sharing and the formula need not hold.

## Application

Take any finite subgraph of the ordinary two-dimensional integer grid,
with any subset of unit horizontal and vertical edges. Read scalar or
vector data on one color, and for every non-isolated opposite-color vertex
compute the sum of its neighbors. There is one input per source vertex.
This is a finite unweighted graph reduction, with no spatial translations
needed. Its zero-shift problem in the compiler also satisfies the lower
bound even if the compiler is allowed arbitrary shifts.

A witness is exactly a four-cycle. Every simple four-cycle is a unit square.
Two distinct unit squares share at most one edge. Their conflict graph is
the induced subgraph of the dual grid on complete squares. This graph is
bipartite by parity of a corner's coordinate sum. Write E for the number of
edges, m for the number of nonempty outputs, q for the number of complete
squares and M for a maximum matching in this conflict graph. The optimum is

    E - m - q + |M|.

Indeed, by König's theorem the minimum vertex cover has size |M| and its
complement is a maximum independent set. A matching and a cover of the
same size certify the value without trusting the optimization routine.
The emitted addition program must also have this cost and the specified
integer coefficients. A full W by H grid of vertices has q=(W-1)(H-1).
Its grid of complete faces has a snake path, whose consecutive disjoint
pairs form a matching of size floor(q/2). The larger checkerboard color
has size ceil(q/2), so that many additions can be saved.

With hash tables for edges and bounded-degree neighbors, finding all squares
and forming H takes expected O(E). Hopcroft–Karp then uses O(q sqrt(q))
time and O(q) space. Sorting in the reference implementation adds O(E log E)
to keep identifiers deterministic. The result applies to arbitrary holes
and deleted bonds, with no periodic wraparound. It concerns the neighbor
sum in one half-sweep. It does not by itself give the cost of a PDE solver
or of in-place updates. Weighted edges, cancellation and redundant idempotent
operations can change the optimization problem.
