# Three binary answers teach a rule for choosing experiments

A committee can disagree just as much on two problems when only one
of them exposes a mistake. Even its complete vote table can miss the
distinction. We trained a selector to predict whether a proposed test
would rule out the student's current program. It received one yes-or-no
answer per training filter. On new trees, the learned rule classified
individual choices correctly even though its supervision was about
whole filters.

This is a restricted form of cumulative discovery. The student has
already learned from 225 filters. A separate teacher uses a structural
observation from the earlier [growth study](boundary.md). We ask how
to teach a fresh copy of the student under a one-query interface. Sharing
the already known exact solution would cost no queries. A hand algorithm
also solves the selection problem. The point of the experiment is to
measure what can be learned from weak feedback and what is lost when
selecting by disagreement.

## What was fixed

We published the [protocol](https://github.com/nazeeh111/AlgoFoundry/tree/08fd3b7f27d1fac9bb81aaf316c39200d82ca35f)
after an analytical pilot on four stars. The training set, architecture,
tie policy, graph families, controls and expected effect were specified
there. The [weights and generator](https://github.com/nazeeh111/AlgoFoundry/tree/fb9fef391ac8df1895841f891354f07dbb5621eb)
were then frozen. The full revision identifier seeds the new tests.
The original neural policy and earlier growth results were unchanged.
The families, including their potential failure mechanism, were known
by design. Only the new instances and model outcomes were held out.

There are 822 growth settings consistent with the source filters.
The first under the frozen preference order scores a reuse by
−2d + s + s[d = 1], where d is degree and s the sum of neighboring
degrees. A query exposes all attainable savings conditional on a
first move. Reject a setting if any of its maximizers loses a saving.
The student picks the earliest survivor. It succeeds if this new
program has the previously established universal guarantee on cactus
conflicts of degree at most four.

## The selector and its supervision

Let a terminal cycle be a cycle meeting the remaining graph at a single
junction. Use the previously learned one-outside-neighbor program to
mark its degree-two vertices. Removing those vertices leaves a tree in
each connected component of the following domain. Start with any
subquartic tree. At any subset of its leaves attach a single odd cycle
through the leaf. The old leaf is now a junction of degree three. It
is called an anchor in the remaining tree. Unmodified trees are included.

The selector is given the graph and a nonempty set of proposed degree-two
choices. Its task is to report whether **some** proposal belongs to
**no** maximum independent set. It need never observe which one.
The proposals need not be compatible with one another. The question
concerns each as an individual first choice.

A program has the following seven categorical parameters.

* A constant bit sent by an anchor.
* An associative commutative binary operator on bits, chosen among
  all six such operators. A singleton reduces to itself. The empty
  case uses the identity or zero for a constant operator.
* Any of four unary truth tables.
* Three bits for the cases of zero, one or two positive incoming
  messages at an ordinary proposal, and one bit for removed proposals.

Send one bit in each direction along every residual edge. An ordinary
sender folds its incoming messages except that of the recipient and
applies the unary table. The root readout gives the danger prediction
for a proposal. Combine the results for a set of proposals by logical OR.
The traversal, bit width and readout grammar are supplied. The meaning
of the messages is latent. There is no shortest-path, parity or matching
primitive. An inward and outward pass suffices. With bounded degree
the traversal and evaluation use linear time and space.

The training filters are [scalar lifts](transfer.md) of three-spoke
stars. Give the outer tip of each spoke a cycle of length seven.
Make j of the spokes five edges long and the others six. Propose all
maximizers of the student's initial program. The only optimality
supervision is the binary answer above. The designer considered j from
zero to three in the pilot, then trained in order 1,2,3. The bit labels
are 0,0,1.

| Training evidence | Number of consistent programs |
|---|---:|
| None | 768 |
| j = 1 | 150 |
| j = 1,2 | 136 |
| j = 1,2,3 | 2 |
| j = 0,1,2,3 | 2 |

The count follows by direct enumeration. The six operator tables in
order of input sum 0,1,2 are 000,001,010,011,101,111. Enumerate each
anchor bit and unary table. On a spoke of length p, transmit the anchor
bit through p−1 unary applications to the center. To send back along it,
combine the other two arrivals and apply the unary table once. For
either proposed endpoint of the internal path, count this outgoing bit
and the anchor bit, applying p−2 unary steps to whichever one is farther
from that endpoint. Include the removed endpoint type. Filter all
16 possible readouts by the three global labels. This leaves exactly

| Anchor | Combine | Unary | Ordinary danger, in count order | Removed danger |
|---:|---|---|---|---:|
| 0 | OR | NOT | 001 | 0 |
| 1 | AND | NOT | 100 | 0 |

The programs differ only by swapping the names of the two states.
No pair of the four pilot inputs leaves just this equivalent pair.
This is a statement about the four considered inputs, with no general
lower bound of three. In particular a disjoint union can combine
negative examples under the OR readout.

## Learning real weights

The [training code](../algofoundry/train_selector.py) represents each
categorical choice by a softmax, with 20 real logits in total. A setting
h has probability p(h) equal to the product of the seven probabilities.
With V the set consistent so far, minimize −log ∑ over h in V of p(h).
The gradient of a logit is its ordinary softmax probability minus its
marginal probability conditional on V. This follows by differentiating
the finite sum. All 768 settings enter exact marginalization. This is
a small, fully enumerable learning problem. It is possible to solve
it without gradient descent.

After each new bit we took 96 full-batch Adam updates, retaining the
previous moments. The deployed code comes from the maximum logit in
each group, without checking or repairing its predictions. Seed 101
was chosen before training. All five seeds reached one of the two
solutions. The archive includes [all checkpoints](../results/selector)
and [released logits](../model/selector.json). Each of five repeat
runs used the first observation three times. The other five controls
shifted the positive answer to j = 2. The verifier recomputes gradients
from the archived starts by explicitly multiplying probabilities.

## Why the algorithm transfers

**Theorem 1.** Either consistent program decides the safety of every
individual degree-two proposal on every graph in the domain above.
Consequently it also decides the question for any set of such proposals.

Use the first encoding. Cut an edge of the tree. Compare the best
contribution on the sender side with the sender free versus forbidden.
The difference is zero or one. If the sender is an anchor the difference
is zero. The cycle contributes its full independence number even when
the junction is forbidden. For any other vertex, taking it instead of
excluding it gains one minus the sum of the incoming differences from
its other neighbors. The positive part is one exactly when all those
messages are zero. This is NOT after OR, including the empty fold at
an ordinary leaf. At a degree-two proposal, requiring inclusion costs
a saving precisely when both incoming messages are one. Every vertex
of an odd terminal cycle other than the junction can participate in a
maximum set avoiding that junction. To see this, delete the junction.
The remaining path has even order. Both alternating sets are maximum
and together cover the path. Thus all removed proposals are safe.
These cases agree with the learned readouts. Induction over the two
components of each cut proves the claim at arbitrary size. The proof
does not extend the removed-vertex assertion to even cycles.

This is the familiar independent-set dynamic program in two-state form.
The result of interest is that three weak labels determine it, up to
state naming, within the specified grammar. The learner does not see
an edge trace, a recurrence or a label on any individual proposal.
The new program can be used on ordinary trees with no cycle information.

## Which experiment improves the student?

For this question the skeleton is a tree of internal junctions with
enough terminal branches added to make all internal degrees three.
Each terminal junction has an odd cycle of length at least 19.
Subdivide every skeleton link to length at least five. Every junction
now has degree three. Possible action types are

| d | s | Terminal interior or endpoint on a cycle? |
|---:|---:|---|
| 3 | 6 | no |
| 2 | 4 or 5 | no |
| 2 | 4 or 5 | yes |

The student's first program proposes exactly the degree-two vertices
with s = 5. For a junction v and a neighbor along one of its links,
that neighbor is unsafe precisely when v belongs to **every** optimum.
One implication follows from conflict. For the converse, use an
optimum avoiding v and optimize the link with the other endpoint
fixed. There is always a maximum remaining path solution taking
the first vertex. A junction on a terminal cycle is never mandatory.

**Theorem 2.** One query makes the student select a universally exact
program if and only if the selector reports danger. In that case it
leaves exactly the 90 certified settings.

If no proposal is unsafe, the initial program survives and remains
first. It has a known counterexample. Otherwise there is a mandatory
junction. Along a link from such a junction, its first neighbor is
forbidden. Its second neighbor is mandatory, and so on in alternation.
Indeed these are ordinary degree-two interiors. If both neighbors are
forbidden a vertex must be taken. If the previous vertex is forbidden
and the next one can also be absent, the current vertex might be
optional in principle. Here the stronger conclusion follows directly
from the messages. A mandatory vertex sends one and receives zeros.
The next vertex sends zero back, so its other incoming message must be
one. The following vertex therefore sends one toward it and receives
zero from it. Its other incoming messages are zero. This gives induction
up to the next junction. Thus an even link reaches another mandatory
junction. A finite tree of mandatory junctions must have an outgoing
link to a nonmandatory junction, hence an odd link. On that odd link
both positions one and three are forbidden. At the far junction the
incoming bit is one, and its return bit is zero. At an ordinary
junction this means some other incoming bit is one, so it is forbidden.
At a terminal junction its own inclusion brings no gain and the
incoming one likewise forbids it.

Therefore the unmarked types (2,5), (2,4) and (3,6) all have unsafe
representatives. Both marked types are safe. Every finite probe of
the student reaches at most 17 consecutive degree-two vertices. On
a terminal path this cannot cover the required 18 or more. Both exits
are distinct for every such probe. At convergence, distinct exits
characterize ordinary paths. A degree-three probe sees a singleton.
Thus every one of the 822 settings scores by the five types alone,
with exactly the same winning-type sets and hazards as on U(9).
The earlier finite computation and proof for U(9) give the claimed
90 survivors. The winning program is 241438. This argument uses the
student's actual initial priority, available observations, and order
of preference. It is not a guarantee for a different student.

## A second test by matching

**Theorem 3.** Contract the even-length links in the skeleton. Discard
any resulting component containing a terminal junction. Keep odd links
between remaining components. The selector reports danger exactly when
this forest lacks a perfect matching. The empty forest has a perfect
matching.

To prove this, one may always omit the terminal junctions. Replacing
a cycle solution with one avoiding its junction never loses a saving.
For fixed chosen internal junctions S, the total independent-set size,
up to a constant, is

    |S| − number of even links touching S − number of odd links within S.

A length 2m link contributes m internal vertices unless at least one
endpoint is taken. A length 2m+1 link contributes m unless both endpoints
are taken. In either exceptional case the contribution drops by one.
These counts follow by deleting the prohibited ends of a path.

Each connected piece of S along even links contributes one minus
its number of outgoing even links, before odd penalties. Only complete
even components disjoint from the terminal junctions can contribute
positively. Discard the other pieces without decreasing the score.
Among the full components, delete at most one vertex of the contracted
graph per remaining odd conflict to obtain an independent set of at
least the original score. Conversely any such independent set attains
its cardinality. This proves equality of optima. Moreover the reduction
only removes selected junctions. If an optimum omits a particular
junction, a maximum independent set of the contracted graph can omit
its component too. Hence a mandatory junction exists precisely when
some vertex of that forest is in every maximum independent set.

For any bipartite graph with a perfect matching, both color classes
are maximum independent sets. No vertex is mandatory. If a maximum
matching leaves a vertex unmatched, every minimum cover uses exactly
one endpoint of each matched edge by König's theorem and contains no
unmatched vertex. The unmatched vertex belongs to every maximum
independent set. This proves the criterion. See the
[related work on graph cores](https://arxiv.org/abs/1102.1141).

## An information limit for vote-based policies

Within each registered pool all four candidates have the same skeleton,
multiset of link lengths and multiset of terminal lengths. Each has
the same number of vertices of every type. Permuting the vertices
within types makes the **entire** 822-by-choices binary maximizer table
identical. A policy receiving only these tables up to independent column
permutations and the sizes has no identifying information. With a uniform
hidden ordering and one successful option its success probability is 1/4,
regardless of training or internal randomization independent of that
ordering. This is a distributional bound for candidates presented
exchangeably. Fixed identifiers, access to the generator or adjacency,
or an informative prior on the order can invalidate it. The learned
selector uses the graph. This is not an impossibility result for other
agents that can inspect structure.

The structured pools make all internal links odd. At undesignated
junctions an even terminal link removes that junction on contraction.
The comparison thus depends only on the designated forest. Runs of
3 and 3 have no perfect matching. Runs of 2 and 4 do. A branched star
of paths has a perfect matching precisely when one arm has odd length,
as the center must match that arm. For two adjacent branch points,
each with two arms, the centers either match each other with all
arms even, or each matches one odd arm on its own side. The paired
arrangements in the protocol therefore leave exactly one informative
member in every group of four. The length assignments in the other
24 pools were shuffled without conditioning on the outcome.

## Outcome and cost

There were eight pools per regime for each of three held-out skeletons,
192 matrices in total. Entries are exact probabilities averaged over
uniform tie choices, with one full label query per pool. All five final
runs give the same rates. Every earlier checkpoint under the registered
preference for tied queries gives the uniform rates.

| Procedure | Structured | Random length assignments |
|---|---:|---:|
| Uniform, largest or vote disagreement | 1/4 | 27/32 |
| Distinct-profile disagreement | 1/4 | 27/32 |
| Earlier checkpoints, repeat or misplaced feedback | 1/4 | 27/32 |
| Count junctions with all links odd | 1/4 | 47/48 |
| Learned selector, any final seed | 1 | 1 |
| Discrete fit, contraction and matching, oracle | 1 | 1 |

On the random panel 81 of the 96 candidates were already useful.
Every pool included at least one success. The 24 structured groups
are variations of three deliberately chosen constructions. They
do not give 24 independent estimates of performance on arbitrary
scientific tasks. The structured comparison isolates information
absent from the votes. It does not show a gain over a structural
algorithm with that information.

On the separate 128 ordinary trees of orders 32 to 159, all five final
models made zero errors on 3,136 individual degree-two choices. Earlier
checkpoints after one and two lessons and all repeat controls missed
733 moves. The misplaced-feedback runs missed 1,135. The ordinary-tree
result needs no earlier cycle predictions. The two distinct training
effects are learning the meaning of a link message and learning whether
an experiment eliminates the current program. The learned recurrence
solves both within the stated conditions.

The original fit, including generation of the four example labels,
the enumeration and all 15 runs, took 0.46 parent CPU seconds.
The recorded evaluation took 12.17 CPU seconds and 360.35 seconds
elapsed under shared load. Across 192 candidates the committee stage
including the vote fingerprint took 6.809 CPU seconds. The selector
stage, including observation and input checks, took 0.608 seconds,
given the proposal set. The specialized matching baseline took 0.016
seconds with direct access to the link descriptions. Computing the
conditional optimum labels offline took 0.397 seconds. These are
instrumented stage totals with different inputs, not a matched speed
contest. Even one full labeling is cheap here. The experiment isolates
the number and content of queries, with **no net compute saving**.
The cost of the earlier filter archive and discovery of the structural
observation is additional.

## Evidence

- [Model](../model/selector.json), [decoder](../algofoundry/selector.py),
  [optimizer](../algofoundry/train_selector.py) and [audit of all updates](../verification/selector.py)
- [Outcomes](../results/selector-test), [timing](../results/selector-timing.json),
  [raw matrices](../results/selector-matrices.json.gz) and
  [independent replay](../verification/queries.py)
- [Generator](../algofoundry/selector_pools.py), [evaluation](../algofoundry/selector_eval.py),
  [protocol](selector-plan.md) and [literature context](research.md)

The [matched pair](twins.md) extends this analysis to two connected teaching examples. It came from a later review and was evaluated separately.
