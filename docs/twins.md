# Two yes-or-no answers identify the rule

How can a model learn which experiment to run when every vote is the
same on both options? The spelling of the question matters. The
student's 822 possible programs cast exactly the same votes on both
inputs, up to a single shared relabeling of choices. The selector sees
how the choices are connected. One two-state message rule, fitted on
another family, can use that extra information.

This pair was proposed by the [internal reviewer](../reviews/selector-review.md)
of the earlier study. We [fixed both fitting orders](https://github.com/nazeeh111/AlgoFoundry/tree/7bed8f0969a94b2a425b85b5159980c5cece6b6a)
before training on this pair. This is a separate exploratory result.
It has no role in selecting the five released prospective fits.

## The inputs

Take a chain of three internal junctions A, B and C. Each of the two
links is five edges long. Give each end two more branches and give B
one. Each branch leads to a terminal junction on an otherwise separate
cycle of length 19. Each terminal branch is five edges long, except
that two branches have one extra edge.

* In the first filter, place both longer branches at A.
* In the second, place one at A and the other at C.

Either way the graph has eight junctions, 30 ordinary internal vertices
and 90 internal vertices on terminal cycles. The scalar realization has
380 taps. [Both emitted programs](../results/twins/examples.json) have
317 additions, saving 62 over direct summation. Identical totals hide
different consequences of committing the first saving.

## Same optimum and votes, different answers

By the [contraction calculation](selector.md), the cycles supply
5 × 9 and the links supply 5 × 2 + 2 × 3 before accounting for internal
junctions. The first graph leaves the edge B–C after contraction and
terminal removal. The second leaves B alone. Both reduced graphs
contribute exactly one. The totals are therefore equal to 62.
In the first graph no junction is mandatory. In the second, B must
be selected in every optimum. The initial policy ranks the 24
degree-two neighbors of junctions first. All are safe on the first
input, and exactly the three neighbors of B are unsafe on the second.
Each of those three limits savings to 61.

The seven paths and five cycles have identical multisets of lengths.
Every junction has three degree-two neighbors. On every ordinary path
a degree-two expansion, whether partial or complete, has two distinct
exits. Match the nonjunction vertices of each terminal cycle pointwise
to another cycle in the same positions. Their expansion statistics
agree at **every radius**, including closure. This single bijection
preserves d, s and every possible boundary measurement, hence the entire
score table for all real coefficient choices in the growth grammar.
The bijection need not preserve adjacency. No observation of these
outputs alone, including the complete vote patterns, detects which
of the two cases is informative when the input order is hidden.

## Two answers are necessary and sufficient

The selector class has 768 settings, with traversal and the final OR
supplied as in the [selector study](selector.md). Define a correct
setting to be one that detects whether any proposed degree-two move
is unsafe, on every permitted tree with optional odd terminal cycles.
The two answers are complete tests of that property.

Compute the four possible readout indices, zero, one or two incoming
ones or a removed proposal, for each of the 48 possible message rules.
For a fixed message rule let N and P be the sets of indices exposed
in the first and second graphs. The negative answer forces the entire
set N to read zero. The positive answer requires a one in P minus N.
If P is contained in N this is impossible. Otherwise exactly

    2^(4−|N|) − 2^(4−|N union P|)

readouts fit. The check can be done directly by propagating a leaf
message along each link, combining at junctions in both directions,
and evaluating each of the 24 proposed moves. The
[standalone enumeration](../verification/twins.py) finds 140 settings
after the first constraint alone and 624 after the second alone.
Exactly two survive both. They are OR followed by NOT, with anchor
zero and danger readout 0010, and its relabeling AND followed by NOT,
with anchor one and readout 1000. The four digits correspond to the
four readout indices above. The [tree proof](selector.md) establishes
their correctness at every size. Necessity follows since a correct
classifier must answer these two tests correctly. Every single answer
admits a matching constant classifier, which fails on the opposite
example. Thus two connected tests suffice and one is impossible in
this language. A negative answer certifies every proposed move on
that graph, even though supervision is one global bit.

## What the optimizer did

The additional [training log](../results/twins) contains five
initializations for each condition. Each single example trained for
96 steps. Both joint orders trained for 192 steps each and both gave
five certified fits. Neither single example produced a certified
fit in any run. The same 192 updates with labels exchanged gave none.
The fitting code did not replace the decoded program with a perfect
search result. These are controlled repetitions of a deliberately
designed test. They do not imply that two arbitrary answers suffice.

The numbers for the student are different. The first full query
leaves 558 of 822 growth settings consistent and retains the wrong
preference. The second leaves 90, all universally correct. The
selector's two binary labels and the student's 128-value label vector
per full query are distinct sources of information.

Run `python3 -I verification/twins.py` at the repository root. It
reconstructs the conflicts, compares both input representations,
enumerates the 256 junction subsets, verifies the readouts, replays
the additional gradient updates and checks both addition programs.
