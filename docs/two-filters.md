# Two first-move tests characterize exactness with real weights

The [three examples](three-filters.md) teach the bounded integer model.
Their argument leaves open an analytical question. How many first-move
tests suffice if the coefficients are arbitrary real numbers? Two carefully
designed filters suffice, and one is impossible. The tests have 66
counterfactual labels in total. This result is about diagnostic information
in a labeled instance, not a bound on the discovery effort required to find
such instances.

## Model and statement

Take any finite simple cactus of maximum degree four, including disconnected
ones. Each vertex is an available reuse. Committing it deletes it and its
neighbors and saves one addition. The objective is to save the maximum
possible number, the independence number. At every step fully recompute
the scores

    A d + B s + b(C d + D s).

Here d is degree, s the sum of neighboring degrees, and A,B,C,D are any
fixed finite real numbers. The model picks one of nine fixed observations.
The bit b is zero unless a vertex has degree two and lies on a cycle.
There it is either always zero, always one, one for odd cycle length, or
one if the cycle has zero, exactly one, or at least two vertices of a
given type. The two types are vertices of degree two and vertices of
degree above two, called junctions. Include the redundant zero test to
match training. There are no extra positional inputs, lookahead, or
tolerance bands.

A first-move test gives a conflict graph and requires that every maximizer
extend to a maximum independent set. Equivalently, each proposed first
reuse must be compatible with an optimum addition circuit when sharing
is committed in both occurrences. No later choices are tested.

**Theorem.** Universal exactness under arbitrary ties is equivalent to
passing tests F and H below. Equivalently a head must use the bit for a
cycle with just one junction, with

    A < 0,                 A + 6B < 0,
    B + D > 0,             2(A+C) + 5(B+D) > max(2A + 4B, 2A + 8B).

Both tests are realized by actual scalar filters using the
[incidence construction](cycles.md) and [scalar lift](transfer.md).
The two supports in [labels.json](../results/pair/labels.json) have
96 and 99 integer taps. They admit savings of 18 each. The exact
programs have 77 and 80 additions, respectively. The positions are large,
designed for separation, and unsuitable as literal dense convolution
arrays. All experiments here operate on sparse offsets.

## Test F

Take the disjoint union of a three-vertex path, a two-hub tree and a
four-arm tree. The two-hub tree connects two vertices by a two-edge path
and gives each three additional two-edge arms. The four-arm tree has four
three-edge arms. The two-hub example arose in an independent review of
the bounded experiment.

Leaves all have type (d,s) = (1,2) and are safe. The middle vertex of the
short path has type (2,2) and is unsafe. The middle vertex between the
hubs has type (2,8) and is unsafe. Taking the two hubs and all six leaves
saves eight, whereas forcing their common neighbor saves seven. All
degree-four vertices have type (4,8), with an unsafe representative at
the four-arm center. Each three-edge arm supplies two choices if the
center is absent and at most one if present. Every other nonleaf is
degree two with 2 ≤ s ≤ 8. There are no bits.

By linearity in s, a safe maximum requires the leaf score to beat both
extreme degree-two scores and the degree-four score. The first two strict
comparisons are precisely A < 0 and A + 6B < 0. Together they imply the
third because 4A + 8B < 2A + 8B. Hence F passes exactly under these two
inequalities.

## Test H

Start again with two hubs at distance two. Attach three terminal squares
to each hub by single edges to distinct junctions, one per square. Modify
two of the three attachments on just one side.

* In one, replace the joining edge by a path of length five.
* In another, insert a middle square with adjacent entry and exit
  vertices. Join the hub to the entry and the exit to the terminal square,
  both by single edges.

This gives 35 vertices. Each terminal square can supply two choices
even if its junction is forbidden. The middle square likewise supplies
two using its two opposite corners that avoid the entry, with the terminal
square still supplying two. The four internal vertices of the long path
supply two, whether the hub is chosen or not, by avoiding the terminal
junction. Both hubs can therefore be chosen, and every optimum does so.
The maximum is 12 + 2 + 2 + 2 = 18. The common neighbor of the hubs is
unsafe and has type (2,8). With the hub present on the long path, its
first internal vertex is forbidden. Of the next three, the two ends are
forced and the middle is unsafe, of type (2,4). In particular the junction
at the far end of that path is unavailable.

All six terminal junctions are forbidden in an optimum. For the four
direct attachments this follows from their hubs. For the other two it
follows from the forced end of the long path and the middle square's
exit, respectively. Both terminal neighbors of each junction are safe
with type (2,5), whereas the opposite vertex is unsafe with type (2,4).
The two middle-square nonjunctions both have type (2,5), one safe and one
unsafe. These forced values are also checked using bipartite matching.

Suppose F passed. Every unmarked vertex here of degree at least three
scores below the maximum unmarked degree-two extreme. For B ≤ 0 compare
with 2A + 4B using the minimum degree two. For B > 0 compare with
2A + 8B using A + 4B < 0. Both extremes have unsafe unmarked examples
off cycles. Thus no unmarked maximum is allowed.

All cycles are even and have at least two degree-two vertices. A feature
that marks the middle square alone cannot win safely because its two
eligible vertices tie. Marking every cycle makes the terminal neighbors
tie with these same middle vertices. Marking none cannot work. Only the
one-junction bit marks the terminal eligible vertices alone. Their neighbors
of junctions must beat the opposite vertices, requiring B + D > 0, and
both unmarked extremes, giving exactly the last inequality in the theorem.

## Why this suffices for every size

A competing unmarked nonleaf of degree k adjacent to a leaf has score at
most k(A+B) if B ≤ 0. This is less than the adjacent leaf score A+kB.
Every unmarked nonleaf with no leaf neighbor scores at most 2A + 4B in
this case, below any leaf score. If B > 0, every unmarked nonleaf scores
at most 2A + 8B, below even A + 2B by the second inequality. In either
case, in the absence of leaves, both marked junction-neighbor types
beat every unmarked nonleaf, and beat a marked opposite vertex since
B + D > 0. These are precisely the applicable [guard inequalities](cutoff.md).
The leaf and end-cycle exchanges, followed by induction, prove exactness.

## Why one cannot suffice

If a test contains a leaf or isolate, scoring by −d passes that test. It
fails H. If it contains neither, score just b times s with the single-junction
bit. In a component with several blocks, some end block is a cycle with
one junction. Its two neighbors attain a higher score than any other
marked type away from junctions. They are safe. If there is no such block
anywhere, the graph is a union of cycles and every choice is safe. The
empty graph imposes no constraint. This second head fails F. Thus every
single permitted test has a perfect fit that is not universally safe.
The theorem counts one complete first-move labeling per test, excludes
intermediate feedback, and allows disconnected witness graphs.

## Fitting and limits

The [specified learner](real-plan.md) trained on each filter alone and the
pair in both orders. Both single-filter fits failed universal transfer.
The joint fit used observation seven with (−3,−5,2,6) and the reverse fit
used (−1,−4,2,5). Both passed. They attempted 33 combinations each and
made 16,235 and 16,189 weight updates, including unsuccessful hypotheses.
The scalar labels came from exact optimization, and the vocabulary,
examples and separating strategy were deliberately designed. This is
a theorem about when sufficient supervision determines an algorithm in a
particular model class. It does not demonstrate that the neural policy
invented the observations, nor that the fitted algorithm is faster than
existing exact graph algorithms.
