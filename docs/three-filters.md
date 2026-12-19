# Three scalar filters teach a universal sharing priority

[Plan before fitting](compression-plan.md) · [Frozen fits](https://github.com/nazeeh111/AlgoFoundry/commit/cd993cc4d5e014ad5a3e442fe880f046f9cb5465) · [Scalar supports](../results/composition/teaching.json)

## What was learned

An exact risk minimizer saw only optimal savings conditional on a first
reuse. No subsequent states were labeled. Its input was 225 one-dimensional
filters with 2,863 labeled choices. It selected the rule

    score = −degree + bit × sum of neighboring degrees.

The bit marks a degree-two vertex on a cycle with just one junction in
the current conflict graph. Every live maximum must be safe. The full
vocabulary of observations was supplied following a theoretical investigation.
Whether this procedure could learn a sufficient rule from the restricted
data was still an empirical question. These are filters constructed by a
[reduction](transfer.md), deliberately sharing structure with the target.
The claim concerns learning a priority from exact examples. It does not
extend the blinded scope of the primary experiment.

## An exact teaching result

Let d be a vertex's degree and s the sum of its neighbors' degrees.
Consider scores

    A d + B s + b(C d + D s).

The bit b is selected once per model. The alternatives are zero, membership
in a cycle, odd cycle length, and the six tests of whether a cycle contains
zero, one, or at least two vertices with degree equal to two or above two.
Every bit is zero off cycles and on vertices of degree other than two.
All four weights are integers in [-2,2]. This gives 5,625 parameter settings,
some functionally identical.

**Theorem.** The following three scalar filters suffice for this entire
parameter class. Passing means that *every* maximizing first reuse can
extend to an optimal program. Passing the three tests is equivalent to
universal exactness, under arbitrary ties and repeated rescoring, on
finite cacti of maximum degree four. Exactly 30 settings pass.

Use the listed 10-, 22- and 43-tap supports. Their conflict graphs are
paths of orders three and seven, then a chain of three four-cycles. In
the chain the connectors have lengths two and three and meet adjacent
vertices of the middle cycle. These graphs and their forced savings
are reproducible from tap positions alone by equal pair sums. The last
example is a graph with 15 vertices, four of degree three. The three
tests have 25 first-step labels in total.

1. On the three-vertex path the middle choice loses. Hence
   A + 2B > 2A + 2B, or A < 0.
2. On the seven-vertex path only the alternating set containing both
   endpoints is optimal. Both (d,s)=(2,3) and (2,4) include unsafe
   choices. Therefore −A > 2B. Since A is at least −2 and B is integral,
   B is nonpositive.
3. The chain has independence number eight. Its choice types are below.
   A mixed type has both safe and unsafe members. Each loss is one unit.
   One can check the entire table by inspecting 32,768 subsets.

| Location | d | s | Count | Status |
|---|---:|---:|---:|---|
| End cycle, next to junction | 2 | 5 | 4 | safe |
| End cycle, opposite junction | 2 | 4 | 2 | unsafe |
| Middle cycle, nonjunction | 2 | 5 | 2 | mixed |
| Interior of short connector | 2 | 6 | 1 | safe |
| Interior of long connector | 2 | 5 | 2 | mixed |
| Outer junctions | 3 | 6 | 2 | unsafe |
| Middle junctions | 3 | 7 | 2 | mixed |

The mixed long connector ties or beats the short connector because B is
nonpositive. Thus the only possible winning type is an end-cycle neighbor.
Its bit must distinguish it from **both** the long connector and the middle
nonjunctions. Only the bit for exactly one junction does so. Beating the
opposite vertex then requires B + D > 0.

These conditions suffice. For every k=2,3,4 a leaf next to degree k has
score A + kB. An unmarked nonleaf next to a leaf of its own sees a neighbor
sum at least its degree k, so scores at most k(A+B). Every other unmarked
nonleaf scores at most 2A + 4B. Both bounds are strictly smaller than
the relevant leaf score. The lower-scoring of the two possible end-cycle
neighbor types has value 2(A+C) + 5(B+D), exceeding 2A + 4B by
2C + B + 5D. This is positive because C is at least −2, D at least one,
and B + D at least one. Each end-cycle neighbor also beats [2,2]* since
B + D > 0. All [191 inequalities](cutoff.md) follow. There are two options
for A, three for (B,D), namely (0,1), (0,2), (−1,2), and five for C.

## How the tests were found and what can go wrong

The complete 225-example training loss was recomputed in a second
implementation, with first moves labeled by enumerating independent subsets.
A bit in a task's error mask indicates that a parameter setting permits
an unsafe maximizer. There are 81 distinct masks. Removing any mask
contained in another leaves three incomparable masks. None is covered by
the other two. Their union therefore requires at least three source tasks.
The order of the chosen tests leaves 2,250, then 1,350, then 30 settings.
The minimum is over this corpus. Combining tests in a richer language or
searching other scalar filters could give different counts. The three
examples were identified after fitting. The actual training cost includes
all 225 examples and the exact solver calls, plus analysis to find the subset.

Increasing the range permits a concrete failure. The online perceptron
learned (−3,1,0,0), with no bit. It has zero errors over the complete source
corpus and solves all 75 ordinary mixed tests with the fixed tie rule.
It fails on [the anonymous obstruction](cycles.md). The implication
from −A > 2B to B ≤ 0 no longer holds. This explains why the small domain
assumption matters here. It does not imply that smaller models generally
transfer better.

| Integer bound | Settings | Fit every source | Universally safe |
|---:|---:|---:|---:|
| 1 | 729 | 3 | 3 |
| 2 | 5,625 | 30 | 30 |
| 3 | 21,609 | 490 | 123 |
| 4 | 59,049 | 1,562 | 352 |
| 5 | 131,769 | 4,418 | 800 |

The count is over parameter settings. It is neither a probability over
trained networks nor a count of distinct algorithms. The integer range,
the choice of features and the enforced tie criterion are inductive biases.
In particular, the selected bit represents nonlocal computation performed
by the feature extractor. End-block methods were already known. What
transferred here is the choice and combination of features under a fixed
feedback and capacity constraint.

## Audit notes

The permutation controls use exactly the collected labels. The repetition
control matches task count. It offers 1,474 labels and has 158 tasks with
an unsafe choice, compared with 2,863 and 111 in the joint fit. It should
not be interpreted as matching the number of exact solver operations.
Adding empirical losses is order-independent. The result identifies
complementary information in the two phases, with no demonstrated benefit
of their order. The perceptron changes both the optimizer and the effective
range. Enlarging the box alone need not change the minimum-norm selection.

One description in the plan needs correction. The nine settings include
a redundant observation. The test for no degree-two vertices on a cycle
cannot hold at a degree-two vertex, so it duplicates the zero bit. Both
counts use the prespecified enumeration, including this duplicate.

A reviewer supplied an independent finite falsification for the last
table. Join a vertex to two degree-four neighbors, each with three paths
of length two hanging from it. The central vertex loses one saving if
forced. Its score exceeds a leaf's by A + 6B, a degree-two intermediate's
by 3B and a hub's by −2A. For A < 0, B > 0 and integer bounds up to five
all these differences are positive. No bit fires. At B ≤ 0 the chain still
forces the single-junction feature. The verifier checks that the survivors
of this fourth test and the three filters are exactly the settings that
pass the inequalities, over all five parameter boxes. Thus each excluded
setting has an independent counterexample even when it uses a different
bit.
