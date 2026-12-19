# The size of a test for a stopping rule

A small example can teach a rule for finishing a computation. It can
also reward stopping after a fixed number of rounds. How large must a
test be to distinguish those behaviors? Here the number of tests and the
precision of a score have separate, measurable effects on the answer.

## Model

Use the [growth language](discovery-plan.md), allowing **all** integer
radii from 0 to R as well as iteration until stable. A degree gate
g in 1 to 4 selects roots. Grow through neighbors of that same degree.
Compare two different entries of (one, g, crossing edge count, number of
distinct outside neighbors) by less than, equality, or greater than.
The resulting bit b is zero off the gate. Include the zero program. Score

    A d + B s + b(C d + D s)

with current degree d and sum s of neighboring degrees. On a finite simple
cactus of maximum degree four, choose a maximizer and delete its closed
neighborhood. Recompute scores and repeat. Exactness requires a maximum
independent set under **all** ties. As in the [circuit reduction](cycles.md),
the graph describes competing savings. Any such graph, including a disjoint
union, can be realized by an addition problem and [lifted](transfer.md) to
one sparse scalar filter.

A test supplies the exact savings attainable conditional on each first
choice. It passes if every score maximizer can attain the optimum. A suite
is complete if passing it implies universal exactness. Size means the
**largest number of choices in one test**. One label is one conditional
optimum. The theorem also determines the leading constant for the minimum
total number of labels because the extra tests in our constructions have
constant size. It places no bound on the cost of finding these tests.

## Theorem

Write L for the smallest multiple of four at least R+3. A single test
cannot suffice in either weight class. The following bounds hold for
the minimum size, with tests of arbitrary topology within the domain.

| Coefficients | Budget | Lower bound | Upper bound | Leading term |
|---|---|---:|---:|---:|
| Finite reals | Two tests | 4(R+3) | 33+4L | 4R |
| Finite reals | Three or more | 2R+5 | max(49,9+2L) | 2R |
| Integers from −2 to 2 | Two or more | 2R+5 | max(31,9+2L) | 2R |

Each leading term is accurate to an additive constant independent of R.
The lower bound 2R+5 improves to 2R+6 for even R. The upper bounds hold
also for sublanguages formed by dropping some finite radii. The lower
bounds use radius R and particular predicates. This includes the actual
six stopping options at R = 8. If finite radii are unrestricted **no
finite suite is complete**, even if one can observe decisions throughout
each test.

These are results about the minimum diagnostic information in this class.
The assumptions on program syntax, ties and available labels are essential.

## What a stable program sees

Apart from a pure cycle, a connected component induced by degree-two vertices
is a path, possibly a singleton. It has two edges leaving it. They have one
distinct outside neighbor exactly on a cycle with one junction, a vertex of
degree at least three. Call this a terminal cycle. Let T denote its degree-two
vertices and O all other degree-two vertices outside pure cycles. A pure
cycle is harmless, since every first choice is safe. A probe with g = 2
run until stable has fixed bits on O and T. Write O(s) and T(s) for the
resulting affine scores. On T, s = 4 in the interior and s = 5 or 6 at a
neighbor of the junction.

In an even terminal cycle, if the junction is forbidden in every optimum,
the alternating path after excluding it has a unique optimum, taking exactly
the odd distances from the junction. Both neighbors are safe. The vertex
opposite the junction on a cycle of length L is unsafe since L/2 is even.
In general a neighbor of a terminal junction is always safe by the end-block
exchange in [cycles.md](cycles.md).

## Why the lower bounds hold

Two bad rules show that a complete suite must contain distinct kinds of
tests. Scoring by −d passes on any graph with a leaf or isolate. It can fail
in the absence of both, for example on the three-arm obstruction. Scoring
by b times s with the stable one-outside predicate at degree two passes
whenever there is a terminal cycle. It also passes in the absence of both
leaves and isolates, by taking an end block or a pure cycle. It fails on a
three-vertex path. Thus a two-test suite needs one test with a leaf or
isolate and no terminal cycle, and another, G, without leaves or isolates
and with a terminal cycle.

For every R consider the finite-radius head

    −d + b(s − 2d),    g = 2,    b = [one outside neighbor at radius R].

On a degree-two path, a proper initial expansion has two distinct outside
neighbors. The only positive changes outside pure cycles are at neighbors
of a terminal junction, where the score rises from −2 to −1 or 0. This
requires reaching the full path from its end, hence a cycle of length at
most R+2. All such moves, leaves, isolates and pure-cycle moves are safe.
In particular the head passes any test with a leaf, isolate or short
terminal cycle. It fails on a sufficiently long
[three-arm obstruction](cycles.md), where no terminal endpoint is reached
from the other end within R rounds and an unsafe degree-two choice ties.

Any failing graph must therefore contain a component with at least two
terminal cycles, each of length at least R+3. The two can share at most
one vertex. This gives 2R+5. At equality the component is exactly two
such cycles sharing a junction. For even R they are odd cycles. Avoid
the junction and every remaining vertex belongs to some optimum, giving
the improvement by one. This particular head fails at the stated improved
bound. Use two cycles sharing one junction, of lengths R+3 and the smallest
even integer at least R+3. The shared junction is forbidden, because each
cycle can contribute its full independent-set size while avoiding it.
A vertex at distance two on the even cycle is an unsafe maximizer.

For two real-weight tests it is G that must reject this head. Two further
heads constrain G. Both are exact on the first test in the sense that
they pass its first-move check.

* Set (A,B,C,D) = (−7,1,3/2,0), and use stable g = 2 with one outside.
  Then O(8) = T(5) = −6, T(6) = −5 and T(4) = −7. All degree-three and
  degree-four scores are at most −9. A nontrivial leaf scores at least −5.
  With no such leaf and no terminal cycle, all components are harmless.
  This head fails on the graph H below, where an unsafe O(8) ties T(5).
  If G has **any** degree-four terminal junction, T(6) wins safely.
  Thus every terminal junction of G has degree three.
* Set (A,B,C,D) = (−7,1,−4,0) and use stable g = 2 with two outside.
  Then O(s) ≤ −14, T(5) = −9 and T(4) = −10. Degree four scores at most
  −12. The degree-three maximum −9 requires s = 12. Again all dangerous
  nonleaves lose to any nontrivial leaf in the first test. This head
  fails on H, where an unsafe (3,12) ties T(5). Thus G must include
  a degree-three vertex whose three neighbors all have degree four.

Count end blocks away from this vertex. Each incident bridge to a
degree-four neighbor leaves three slots at that neighbor and hence
at least two outgoing blocks, each leading to a distinct terminal cycle.
If all three edges are bridges, this already gives six. Otherwise two
edges are on the same cycle. Each of their endpoints has two further
slots and leads to at least one additional end block. The remaining
bridge accounts for two more. These branches are disjoint off the
central block by the cactus property. Hence there are at least four
terminal cycles. All have degree-three junctions, so they share no
vertices. All have length at least R+3, giving 4(R+3).

Finally, on a finite collection of graphs the stable exact rule
−d + b s can be copied by a finite radius at least their largest order.
The copy agrees on every induced residual. It fails on the longer
three-arm obstruction U(R+1), whose degree-two paths have 2R+2 vertices.
No finite suite identifies exactness without a bound on truncation.

## The constructed tests

Test F is the 31-vertex [forest](two-filters.md) from the earlier experiment.
For a degree-two probe it forces

    A + 2B > max(O(2), O(8), 4A + 8B).

All leaves have s = 2, and all three rivals have unsafe representatives.
The endpoints in s bound every other nonleaf score.

A link of length n below means a path of n edges with fresh interior
vertices. A terminal attachment adds a link to a fresh junction on a
fresh cycle of length L. All the graphs below are bipartite cacti.

### The large test H

Start with a square x–v–z–y–x and a single edge y–h. For each pair
(x,p), (z,q), (h,w), add two internally disjoint length-three links,
making a hexagon. Add a square in which p and a new vertex u are adjacent.
At u, q, h, w make terminal attachments with link lengths 3, 4, 3, 4
respectively. The order is 33+4L. The optimum is 17+2L.

To prove the optimum, partition the vertices. The initial square with
its one pendant vertex contributes at most three, with equality only
at x,z,h. The interiors of the six hexagon links contribute at most
one each. The square containing p,u contributes at most two. The
length-four attachments, counting the starting vertices q,w but no
terminal junction, contribute at most two each. The remaining two
attachment interiors contribute at most one each. The four terminal
cycles contribute at most L/2 each. All bounds can be met together.
Take x,z,h. Omit p,q,w and select u and its opposite. Take the available
interior vertex on each hexagon link. On the length-four attachments
take positions one and three, and on the length-three attachments take
position two. Avoid the terminal junctions.

Equality forces p,q,w absent, since two selected ends of a length-three
link would lose its interior contribution. This forces u. The indicated
attachment positions and forbidden terminal junctions now follow.
The unsafe representatives needed below are

| Group | Unsafe extremes | Where |
|---|---|---|
| O | s = 4 and 8 | middle of a length-four attachment, and v |
| T | s = 4 | opposite each terminal junction |
| Degree three | s = 6 and 12 | a terminal junction, and y |
| Degree four | only s = 9 | p |

Each T(5) vertex is safe. No two degree-three vertices are adjacent,
and likewise for degree four. A gate other than two gives the same
probe value throughout each degree. Since all extrema then have unsafe
representatives, no such probe can pass, whatever the radius or weights.

For a finite degree-two probe the ends of a terminal path cannot reach
the opposite end, since L−2 > R. A probe returning to a single junction
can only do so at interior positions with s = 4. If any probe does, one
at the center of each terminal path also does, giving an unsafe representative.
All remaining degree-two vertices have two outside neighbors, including
both unsafe O extremes. All nonempty groups therefore have unsafe score
maxima by affinity. The same argument rules out a stable bit giving
identical values on T and O.

### A smaller test K

Use a square in which x,z are adjacent. Give x and z terminal attachments
of length three and four respectively. Its order is 9+2L. Its optimum
is 5+L. Indeed the square, the attachment interiors and the terminal
cycles contribute at most 2, 1+2, and L respectively. Equality is possible
by taking x and its opposite, and avoiding both terminal junctions.
The length-four link forces z and its terminal junction absent. Thus x
is forced, as are position two of its link and the exclusion of the
other terminal junction.

Degree three has s = 6 on the two forbidden terminal junctions, and s = 7
on x,z, one of which is forbidden. At any radius the probe values agree
within each of those two groups, even though x and z are adjacent.
Ordinary degree two has unsafe representatives at both s = 4 (middle of
the length-four link) and s = 5 (square neighbor of x distinct from z).
Terminal s = 4 has an unsafe center, and T(5) is safe. The preceding
finite-radius argument applies verbatim with these new extremes.
Thus K too forces a stable degree-two probe separating T and O.

## Passing the suites implies exactness

For real coefficients take F,H. Alternatively take F, H with R = 0,
and K at radius cap R. In the latter suite K forces stability and the
small H imposes the same stable comparisons as the large H.
Either way T(5) must strictly beat T(4), both O extremes in H, and
the degree-three and degree-four extremes there.

* When b is one on T, F gives A < 0 and A+6B < 0. H gives B+D > 0 and
  T(5) > max(O(4),O(8)). These are exactly the sufficient inequalities
  of the [two-filter proof](two-filters.md).
* When b is one on O, T(5) > T(4) implies B > 0. Beating the (3,12)
  vertex gives A < −7B. Then every degree-three or degree-four score
  lies below both T(5) and the smallest nontrivial leaf score A+2B.
  F puts every O score below that leaf score, and H puts every O score
  with no leaf neighbor below T(5). Also T(6) > T(5) > T(4).
  These are sufficient by the same leaf and end-block exchanges.

For the small integer class take just F,K. The second case is impossible
since B ≥ 1 and T(5) > 3A+7B would imply A < −2B. In the first case F
and the integer bounds imply B ≤ 0. Thus O(4) ≥ O(8), and the comparison
against O(4) in K supplies the full required inequality. The preceding
reasoning proves the three upper bounds. Universally exact heads pass
all the tests by definition.

## Executable check

For R = 8 the [record](../results/grow_test/horizon.json) includes the
actual sparse supports. F has 96 taps. H, the small H, and K have 235,
139 and 97 taps, and checked programs of 193, 113 and 79 additions.
The [constructor](../algofoundry/horizon.py) emits a fresh suite for
other caps. The independent standard-library [checker](../verification/horizon.py)
rebuilds the conflict graphs from equal differences, checks the conditional
optima by bipartite matching and vertex covers, and expands all three
new programs. It compares each suite against the 191-inequality criterion
for all 450,625 small integer settings including every radius 0 to 8.
Exactly 90 pass. The continuous and asymptotic statements rely on the
proof above. These examples were designed after the acquisition experiment.
They are not held-out evidence for the query policy.
