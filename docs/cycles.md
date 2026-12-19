# A limitation of anonymous priorities, and an exact repair

## An obstruction at arbitrary depth

Use a star with three outer vertices. At each outer vertex add a loop.
Replace each of the six edges by a path of length 2k+1, with all 2k internal
vertices fresh, for k at least one. A loop becomes an ordinary cycle through
its original vertex. This gives a simple cactus on 4+12k vertices with
maximum degree three. Different cycles share no edges.

For any subset S of the four original vertices, the best extension of S
to an independent set uses k vertices per subdivided edge except when
both endpoints are in S, in which case it uses k-1. For a loop these are
the same endpoint. Thus the optimum with this S is

    6k + indicator(center in S) times (1 - number of outer vertices in S).

Every optimum contains the center and no outer vertex. Its size is 6k+1.
On each spoke every even internal vertex measured from the center is
forced, and each odd one is forbidden. This follows from the unique
maximum independent set of the remaining odd path.

All original vertices have three neighbors in the first distance class.
At each distance j from 1 through k, classify internal vertices by their
distance from the nearer original endpoint along the replaced edge.
The neighbor counts by class are identical within each class, including
the central two internal positions at distance k. This is an equitable
partition. Every class contains a forbidden vertex. The result also holds
on the action-entry incidence representation. Give each shared entry the
unordered classes of its two faces and each private entry its single class.
There are four entry slots at each face, with precisely enough private
entries to fill the slots left after its neighbors.

Any synchronous message-passing network with uniform initial states within
these classes and shared multiset updates must give identical first-step
scores within each class, at every depth. A graph-wide pooled vector shared
by all nodes does not break this induction. Some maximum-score choice is
therefore unsafe. Uniform selection within the whole set of tied maximizers
fails with probability at least 1/4. The original class contains three
forbidden vertices out of four. Each internal class contains at least one
forbidden vertex on each spoke among twelve total vertices. Later decisions
cannot compensate for a lost unit. This does not apply to unique positional
features, marked-node probes, search with backtracking or a tie-breaker
that solves another problem. For the full frontier and ascending
lexicographic source-pair tie rule used here, one can put the two
corresponding source columns first without changing any score.

The 16-node case was found by pruning the allowed alphabet of local
signatures, then recognizing that its two root witnesses describe one
unrooted graph. The family for all k is an analytical extension. Neither
discovery is attributed to the network acting alone.

## Why this is a circuit obstruction

Realize a cactus of maximum degree four by a bipartite graph whose four-cycles
have that conflict graph. Start with a square. At a bridge glue a square on
one unused edge. At an incident cycle of length l choose two adjacent unused
sides, with common vertex z. Make a fan of l squares about z. Consecutive
spokes meet one new opposite vertex per sector, with the old square as one
sector. The spokes are the shared sides. There are no extra four-cycles in
a fan of length at least three. The other bipartition vertices each join two
consecutive spoke ends, and no two join the same pair. At a vertex reached
through a cycle, two adjacent free sides remain. At one reached through
a bridge there are three consecutive free sides. Allocate incident cycles
before bridges.

Gluing along a square cannot create a new crossing four-cycle. Such a cycle
would need two external paths of length two between opposite corners of
the common square. Either path would create an existing four-cycle sharing
two edges of that square, excluded in the components. Gluing along a single
edge also preserves the claim. The resulting four-cycles meet in at most
one bond and each bond is used by at most two of them. The packing theorem
therefore transfers the lost unit to a circuit that **commits to reuse in
both rows**. Simply forming the sum first would impose no such restriction.
On the 16-face example even an optimal program can start by computing
the same sum if it uses it only once. The matrix need not embed on a
physical pixel grid.

## What the synthesis search supplied

For a degree-two choice, add one bit indicating whether it lies on a cycle
with exactly one vertex of degree at least three, called its junction.
This was candidate 19 of the finite language in the exploratory plan. A
degree-two vertex belongs to at most one cycle. Recompute the bit on the
remaining conflicts at every step.

The highest priority layer contains isolated vertices, leaves and marked
vertices adjacent to the junction. For the latter, a cycle of length l
can contribute at most floor(l/2) vertices. There exists a set of this size
excluding its junction and containing either specified neighbor of that
junction. Replacing any solution on the cycle by this set preserves all
external constraints and cannot reduce the objective. The ordinary exchange
argument handles leaves and isolates.

If there is no high-priority move, each nonempty component is a cycle. In
fact a connected cactus with more than one block has an end block, either
a leaf edge or a cycle with a single junction. Every vertex of a lone
cycle lies in some optimum. Deleting a chosen vertex and its neighbors
preserves the class. Induction proves exactness under arbitrary ties
within layers. Frozen scores may break those ties but are unnecessary for
the guarantee. The bit is nonlocal information. It is not a new local neural
layer and does not evade the anonymous obstruction.

There are at most 76 signatures including the bit. In the reference scheduler,
the first deletion breaking each cycle invalidates its entries once. While
intact, its junction count only decreases, crossing the thresholds one and
zero at most once. Degrees are bounded, so all other score changes have
constant-radius updates. Lazy invalidation in a fixed number of queues
gives linear scheduling time in the conflict graph size with a fixed
table and amortized constant-time hashing. This excludes the optional
quadratic debugging scans in audit mode. Enumerating input
pairs and emitting and checking a circuit are separate operations. Known
specialized graph methods already solve independent set on cacti in linear
time. The result concerns the sufficient observation and its verified search.

## Priority search and prior work

The search maintains an alphabet of signatures. Given that alphabet, ask
which signatures can occur at an unsafe root of a graph using only the
alphabet. Any others can be placed together in the next highest layer.
If every remaining signature is unsafe somewhere, whichever is assigned
maximum score among them has a concrete losing instance. Every failed
candidate in results/observers has such a closed set. To verify a failure
one only needs the finite graphs and their exact independent sets. To
verify the successful candidate one can use the proof above, without
trusting the generator.

The underlying end-block idea is classical. In particular Kalyani Das
[studied independent sets on cactus graphs](https://camo.ici.ro/journal/vol12/v12b9.pdf)
using blocks and cut vertices. Treat the sufficient observation as a
rediscovery of that principle. The comparison with anonymous greedy
priorities, explicit obstruction and reduction to addition counts are
the contributions under investigation.
