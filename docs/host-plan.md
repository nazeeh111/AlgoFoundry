# Stress test of the query bound on ordinary graphs

The [all-ranks question](radius-plan.md) led to a less permissive
test. Can two connected, uncolored, simple bipartite graphs of maximum
degree three have distinct tree homomorphism counts while agreeing
for every input tree of less than exponential size? Here the input is
a free tree without labels or loops, the output is the total number
of edge-preserving vertex maps, and the two hosts have the same order.
The graph version is of interest in its own right for experiment
selection and for comparisons based on the statistics of tree patterns.

## Analytical candidate, before implementation

Use a chain of $m$ modules of widths $4,2,2,4$ with two additional
vertices at each end. At a four-vertex entrance keep three observable
modes, constant, $(1,-1,0,0)$ and $(1,1,-1,-1)$. A pair of equal
branches can square the middle mode to reach the last one. The link
to the next module should transmit the last mode, annihilate the
middle one and cost four edges. Use vertices of degree 3, 1, 2, 2
at the first entrance by attaching two two-edge paths through the
two extra initial vertices. At the far end vary only a grouping of
four outputs into two pairs. The target is an exact first
distinguishing order of $10\cdot 2^m-7$ on $12m+4$ vertices in each
host. On the explicit candidate tree we expect a difference of
$2^{2^{m+1}-1}$ homomorphisms. Check the indexing and symmetry
carefully. This construction was proposed analytically and has not
yet been tested. It is not a measured neural discovery.

## Tests

Generate adjacency lists and validate actual degrees, absence of
parallel edges and loops, connectivity and bipartition. Measure
ordinary color refinement separately. Run a generic weighted span
search without the predicted order. Test exact smallest separating
trees including rerootings. Separately try direct unrooted enumeration,
the transfer of low-order signals through mixed copies of the two
graphs and reconstruction of the candidate counts. A lower bound for
symmetric signed programs alone does not suffice. An upper bound
that is single exponential in the order of one host is needed to
interpret the growth. Do not claim optimality of the base for simple
graphs. Check prior work on tree homomorphism tests, counting logic,
weighted tree automata, graph parameters, and witness size for
bounded treewidth. Disclose any overlap or earlier bound.

The motivating algorithmic task is to synthesize a least-order test
given two explicit descriptions and explain why a small vocabulary of
training queries fails. The first implementation of the generic span
search and truncated power examples already worked on residual
dimensions one through twelve before this plan.
