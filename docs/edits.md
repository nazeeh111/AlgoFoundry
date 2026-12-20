# What a failed comparison can teach

[Try the lake experiment](https://nazeeh111.github.io/research/algofoundry/#edits) ·
[Learn the rule](../algofoundry/mini.py) · [Check it independently](../verification/mini.py)

The first learner was excellent at telling inputs apart for the wrong
reason. It picked up where the long links were. We grouped the inputs
that looked alike to that learner and trained a second model to separate
them. It found a way of passing one bit along each link. With one cost
measurement on a chain of three sites, those messages give the **exact
number of additions saved on any forest**, even after many reuses are
disabled together.

This is a controlled example of learning a transferable algorithmic
component. The numerical algorithm itself is classical tree matching.
The discovery question is why a comparison task without new source
answers can determine a recurrence that solves a different task. We can
answer that for a specific finite language. We do not have evidence of
superiority to general autonomous agents, or of a general ability to
invent arbitrary algorithms.

## Reproduce the compact version

From a checkout with the [Python dependencies](../requirements.txt),
the following learns two new source models, fits a counter for the new
task and emits a circuit with a matching lower bound.

    python3 -m algofoundry.mini --out build/small
    python3 -I verification/mini.py build/small
    python3 -m algofoundry.restrict --weights build/small/selected.json --index 21 --disable 0-1 1-2

The compact training run used 0.404 CPU seconds here. It exercises 32
actual filters, 110 comparisons in the first round and 54 in the second.
The [stored run](../results/mini/) includes all scores and learning
histories. This is a **retrospective reduction** of the full experiment.
The two source rounds optimize 26 categorical logits each. Ten transfer
unchanged to the target. Four new logits learn a binary charge for each
possible state. The checkpoints use JSON and the supplied decoders.
No foundation model or inference service is required.

## The new objective

On a forest, each vertex needs the sum of its own independent value and
those of its neighbors. A restriction forbids *sharing* a pair between
its two incident rows. Both terms must still be included. We study binary
addition without cancellation, on one feature channel. The
[mesh reduction](mesh.md#what-is-optimal) gives

    minimum additions = 2 × original edge count − maximum matching of allowed edges.

There is a useful interaction. For a five-site path one can save two
additions. Disable the first edge and the other four sites still admit
two pairs. Disable only the second edge and one can still take the first
and fourth edges. Disable both and only three consecutive sites remain
connected. One saving is lost.

On the 568 [mesh inputs](mesh.md), each individual restriction was tested
and every unordered pair was tested jointly. These are retrospective
compiler queries. A different implementation checked the results by
minimum vertex cover. The table reports losses in savings.

| Losses expected from the two individual tests | Actual joint loss | Pairs |
|---|---:|---:|
| 0 and 0 | 0 | 293,820 |
| 0 and 0 | 1 | 14,959 |
| 0 and 1 | 1 | 183,645 |
| 1 and 1 | 1 | 13,367 |
| 1 and 1 | 2 | 24,357 |

Adding the individual losses is wrong on 28,326 of 530,148 queries.
For [Lake Athabasca](../results/edit-examples/21.json) the four costs
are 6, 6, 6 and 7. For [Lago de Nicaragua](../results/edit-examples/14.json)
they are 4, 5, 5 and 5. The [interactive version](../demo/) loads
two trained models, reconstructs adjacency from triangle sides and
expands every program to verify its coefficients. These are real
outlines and synthetic sums.

## How the experiments evolved

Earlier [training with two answers](fold.md) identified a decision
program for choosing tests. Would its internal messages be useful when
the desired output was a number?

We [specified the new task](https://github.com/nazeeh111/AlgoFoundry/tree/ecde9b84539269f8a3a5dc0cc374845570e8be0d)
before fitting. The [weights and test generator](https://github.com/nazeeh111/AlgoFoundry/tree/8648bb4804098517771f9643c18083a27ce68a1f)
then fixed the evaluation. We supplied a rooted traversal and a charge
summed over every vertex. We knew a plausible recurrence analytically.

Each of 96 possible settings uses one of six associative commutative
Boolean reductions, one of four unary maps, and a two-bit table for
the charge. An ordinary vertex reduces its child bits, then applies the
unary map. Singleton folds return their input. Empty folds return the
identity, or zero if there is none. In the hard transfer condition the
two transition fields come from the earlier model. A fresh fit can
change all four fields. A committee selects inputs on which the largest
number of remaining pairs of settings disagree about total savings.
The entire new label is that one total.

| Information available at the first new count | Exact decoded programs in five fits | All possible fits exact? |
|---|---:|---|
| Initial source checkpoint, three-site path | 0 | No |
| After one earlier answer, same path | 0 | No |
| After both answers, either order, same path | 5 | Yes |
| Reversed answer meanings, same path | 5 | Yes |
| Earlier XOR control, same path | 5 | Yes |
| Scratch, same path | 2 | No |
| Scratch, free rooting of paths | 5 | No |
| Scratch, free branching | 5 | No |
| Transferred, deliberately wrong path count | 0 | No |

A frozen prior incompatible with the observed count is a failure.
The table separates the model selected by optimization from **every**
setting consistent with the observations. A finite closure test found
exactly two universally correct settings. The other 94 have explicit
failures on at most five sites. Direct enumeration of 486 rooted trees
through size nine checked those witnesses. The two exact settings were
also the only ones correct on all 2,970 predictions in the new panel,
which includes six families, repeated rootings, sparse and dense edits
and sizes 31 through 4,096. All 96 settings were evaluated for each input.
The observations are correlated by construction.

Scratch can catch up. With freely rooted paths or arbitrary branching
its second disagreement query forced the correct class. One specially
chosen branching tree of size seven already suffices. A human with the
matching rule needs no labels. Thus transfer matters under a restricted
observation interface. It does not demonstrate lower total compute.

### What the weights actually retained

Call a bit *available* when it has charge zero. In the first encoding
a leaf emits one. At any other vertex, one is emitted exactly when all
children send zero. The complementary encoding inverts both the state
names and the charge lookup. These are the same algorithm.

A vertex with positive charge has at least one available child.
Match it to any such child. The resulting edges are disjoint, since
a vertex has just one parent and cannot simultaneously be available and
charged. Every edge touches a charged vertex, because an available child
makes its parent charged. Hence the charged vertices also form a cover.
That cover has the same size as the matching, proving optimality in a
single pass. Deleting any subset of edges before running the program
leaves a forest, so the proof applies without a bound on size or degree.

For either orientation the three-site path rooted at one end produces
one state twice and the other once. The four possible charge tables give
0, 1, 2 and 3. One measurement of 1 suffices. With no source information,
six settings survive even if every endpoint-rooted path is observed.
The path contains no binary reduction. For example, negating XOR instead
of OR gives the same states on every such path and fails at a fork.

Even permitting an arbitrary root on *one* path cannot fix this ambiguity.
Only the root can have two children. One of the two constant binary
operations matches the correct charge there, while negation on singleton
messages remains unchanged. Those alternative programs fail elsewhere.
Two paths do suffice, rooted at the centers of paths on three and five
vertices. In the unrestricted pool, the full binary tree of height two
requires two savings and rules out all 94 incorrect programs by itself.
No tree through size six does that, by complete enumeration.

## Why reversing the labels worked

The two supervised filter answers eliminated all but two of the 4,608
source programs. Reversing the meanings of those answers left two
different programs. They had the same two useful transitions. Either
individual answer left all 24 transitions possible. The polarity of the
answers was not the critical information for the new task. This led to
a [further test](https://github.com/nazeeh111/AlgoFoundry/tree/911093281ce83e53ddaf9cf8bf3600915596501a)
using no optimization labels for the source objective.

The input is a tree of degree-three junctions and terminal leaves.
Each link has length five or six. At every terminal is an odd cycle
with the terminal as its only junction. The earlier [boundary detector](boundary.md)
marks these cycles. Remove their interiors and let each terminal send a
learned constant. A proposal is the first interior vertex at either end
of a link, plus the two neighboring cycle vertices at each terminal.
The readout sees the number of incoming ones at each ordinary proposal
or a fourth symbol for a marked proposal. It converts that symbol to a
bit. Another associative commutative operation combines all proposal
bits into one answer.

The designer supplies these operations, the proposals, recurrence
structure and geometry. Earlier learning helped design them. The two
comparison stages do not receive filter optima, correctness labels or
their equality. Saying that these stages are unlabeled does not erase
the cost or supervision of earlier work.

### Two successive objectives

Compare every pair with the same skeleton and total number of long
links. Reward unequal answers. All five fits chose a constant binary
operation followed by negation. These maximize the score but fail the
counting problem. We then [registered a repair](https://github.com/nazeeh111/AlgoFoundry/tree/faa3a5856b911369be04813382029a6b2a026752).
Only compare inputs with identical histograms over the four symbols
seen by the first program. The second optimizer is fresh unless stated.

| Procedure | Eligible pairs | Best separated | Exact new counters out of five |
|---|---:|---:|---:|
| First dispersion objective | 753,260 | 377,448 | 0 |
| Repeat unchanged | 753,260 | 377,448 | 0 |
| Match the previous answer only | 375,812 | 149,275 | 5 |
| Match the hidden histogram | 256,912 | 99,156 | 5 |
| Continue the first weights on those pairs | 256,912 | 99,156 | 5 |
| Match the link roles explicitly | 256,912 | 99,156 | 5 |
| Take the next distinct score from the first search | 753,260 | 299,055 | 5 |

The four controls that use the hidden histogram, the explicit role,
the previous answer and the next distinct score all select **the very
same set of 32 programs** here. Their target training histories are
identical within a seed. Repeating the first objective also repeats
its initialization. The columns do not provide independent replications.
A new scan is unnecessary if one already knows which score level to
choose. The stronger result for the hidden histogram is that **every
program separating even one retained pair has a useful transition**.
Conditioning only on the answer still allows spurious transitions with
positive score.

### How much could initialization do by itself?

A random initial histogram gave two exact fits in five. Both lucky seeds,
211 and 401, already had the very same initial encoder, the triple
(1, 5, 2) in the source code. We subsequently checked all 48 encoders,
including the anchor bit. Exactly **two** induce exclusively transferable
maximizers over the 5,288-input pool. They are (0, 0, 2) and (1, 5, 2),
the complementary encodings that the first dispersion stage selects.
Independent symmetric logits give either one with probability 1/24.
This is a probability about the objective selected by initialization.
It is not an estimate of gradient-fit success.

There is an even smaller converse for the positive-score claim. On the
two-junction skeleton defined below, the same nontransferable program
separates masks 1 and 2, and masks 15 and 30. The first pair survives
the conditioning of 40 encoders. Of the rest, six retain the second
pair. The separating program sends zero at an anchor, uses a constant
zero binary reduction followed by negation, flags symbol 2 alone and
aggregates by XOR. The two encoders left over are precisely the useful
teachers. See the [exhaustive table](../results/initializations.json)
and its [independent check](../verification/initializations.py).

The new representation is useful even when the source answers remain
wrong. For example, second-stage seed 211 missed all 3,136 individual
source choices on the earlier tree panel yet recovered the exact count
algorithm after the three-site calibration. The comparison objective
does not specify the meaning of the output.

## Why every remaining distinction transfers

For the first-stage maximizers the terminal and internal senders have
opposite bits. Recode the internal bit as zero. The unary map is negation.
An internal link of odd length contributes two readout symbols equal to
1. An even one contributes two zeros. An odd terminal link contributes
0 and 2. An even terminal link contributes two ones. In particular the
number of twos determines the number of odd terminal links. With the
total number of long links fixed, equality of the histogram is therefore
equivalent to equality of the long-link count in each role. This argument
also explains why explicitly matching the roles worked.

Consider a second program on two retained inputs. A constant unary map
ignores the lengths. The identity unary map transmits unchanged along
the links. With negation and a constant binary operation, all junction
messages are constant, and the histogram again depends only on link
roles and parities. None can separate the pair.

With XOR or its complement as the inner operation, every directed message
is the parity of the other incoming bits plus a fixed constant at its
vertex. By induction from leaves it is the parity of those constants
on its side of the cut. Thus opposite messages across any edge have
a common XOR, independent of the edge. At all degree-two probes the
two arrivals either always differ or always agree. Which case occurs
is fixed by the numbers of degree-two sites, junctions and terminals.

In the unequal case the readout sees only symbol 1 on links. In the
equal case the two probes of an odd link give one 0 and one 2, and
those of an even link give two copies of one symbol. When any odd link
is present, the support and parity of each symbol count are fixed.
Otherwise there is no length assignment to distinguish. The marked
count is unchanged. The final operation can inspect at most presence,
absence, parity and total count. Its answer must agree.

Of the six allowed binary operations only AND and OR remain. Each with
negation is precisely a useful transition up to state naming. This
argument covers arbitrary trivalent skeleton size with the stated
geometry. It does not require that the second model score well, only
that it make at least one distinction.

### Small witnesses and limits

Number the five links of the two-junction tree starting at zero. The
first link joins the two junctions. The next two go to leaves of one
junction and the last two to leaves of the other. A set bit means a
long link. Masks 6 and 10 put two long terminal links on the same side
or on opposite sides. Exactly 96 programs distinguish this pair. All
have useful transitions.

Replace the final Boolean reduction with an arbitrary function of the
counts and the conclusion fails. Masks 7 and 11 are matched in each
role. With a zero anchor, negation and XOR, the histograms are
(6, 0, 4, 8) and (8, 0, 2, 8). A threshold on the first entry tells
them apart although the transition fails to solve the target. The
[compact verifier](../verification/mini.py) checks both examples.

## Evidence and costs

The likelihood objective assigns probability to each discrete program
by multiplying softmax probabilities across its fields. Each training
round minimizes negative log mass of the best-scoring set with 96
Adam steps. Decoding takes fieldwise maxima. We check the decoded program
itself. No repair or projection follows. A direct enumerator can find
the same discrete solution without learning logits. The useful part
of this test is isolation of what is transferred and which observations
force it.

- [Charge fits](../results/edits/) used 4.57 CPU seconds for all 975
  control and training records. The [large held-out panel](../results/edit-test/)
  used 28.51 CPU seconds for all settings and 1,119.54 seconds elapsed.
- [First contrast](../results/contrast/) used 0.70 CPU seconds to fit,
  4.52 including downstream checks. The [second study](../results/second/)
  used 1.89 and 6.25 respectively. The timings include enumeration.
  The 32-input version is an alternative run and is timed separately.
- Independent code reconstructed all 285,120 large-panel predictions
  and 2,970 minimum covers. For the contrast fits, 76 flat coordinates
  initially exceeded the default numerical replay tolerance. These fields
  have zero analytic derivative. The largest difference was less than
  8.5 × 10⁻⁸. For other coordinates the maximum was below 2.3 × 10⁻¹¹.
  All decisions agreed. The [check](../verification/contrast.py) verifies
  independence of each flat row before applying a separate motion bound.
- [Joint-restriction index](index.md) explains the hand-designed compiler,
  preparation costs and timing controls. [Reproduction](reproduction.md)
  lists complete commands. [Prior work](research.md) distinguishes this
  finite transfer result from earlier contrastive and graph methods.
