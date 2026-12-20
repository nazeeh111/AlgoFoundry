# Finding two tests that also teach the last operation

A selector answers a yes-or-no question. Among the first moves
proposed by a student, is any move unsafe? An unsafe move cannot
start an optimal addition program when its reuse is committed.
In the first [message experiment](selector.md) the last OR operation
was supplied. A reviewer pointed out that this gave the learner
part of its algorithm. We removed it.

This exposes a failure invisible to testing individual moves. A
26-logit model trained on the earlier [matched pair](twins.md) in
the forward order gave the correct answer on all 3,136 single moves
from ordinary trees. It nevertheless failed on **65 of the 128 trees**
when asked about all proposed moves together. The new search found
two equally sized tests that distinguish the missing operation.

## A five-vertex counterexample

On the path 0–1–2–3–4 the only maximum independent set is {0,2,4}.
Moves 1 and 3 are both unsafe. The first model predicts true for each
alone. It learned to combine warnings by XOR, so the pair of warnings
cancels. The model trained on the new pair combines by OR. Both final
operations, like the hidden message rules, were selected from the same
grammar. Run the two published weight files directly.

    python3 -m algofoundry.advise --graph examples/five.json --moves 1 3
    python3 -m algofoundry.advise --graph examples/five.json --moves 1 3 --weights model/parity-control.json

The warning concerns the risk of making **one** move in the set.
It does not mean that all safe proposals can be used simultaneously.

## What the search could change

Use the tree domain of the [selector proof](selector.md), with optional
odd terminal cycles at leaves. The earlier learned expansion locates
terminal runs. An anchor is a leaf of the remaining tree that touched
one. The traversal sends one bit on each oriented edge, excluding
the recipient when combining incoming messages. A degree-two proposal
gets a bit from the number of its incoming ones, or a fourth readout
bit if it was on a removed run.

First test a language on subcubic trees whose leaves are all anchors.
Allow two choices for the anchor message, all four unary tables on
a link, all eight symmetric truth tables at branches with two inputs
and all 16 readout tables. Finally fold the nonempty set of proposal
bits by **any** associative commutative Boolean binary operator.
These six operators are constant zero, AND, XOR, OR, equivalence
and constant one. A singleton returns its only bit. There is no
subsequent output map. This gives 6,144 settings.

Train a second class in which the node update, as before, uses
one of the six associative folds followed by the unary map. This
shares a parameterized operation across arities. Empty folds at
ordinary leaves use the identity, or zero for the constant tables.
An independent six-way choice now determines the final fold. The
4,608 programs are represented by eight categorical groups totaling
26 logits. The proof covers all degree-two queries on subquartic
trees with optional odd terminal cycles in this shared class.

## Search and scope

We explored link parities and then [specified the audit and fitting trial](https://github.com/nazeeh111/AlgoFoundry/tree/f52160bcb3113474869754abfb62c102c77c54b6).
The selected inputs were known when the trial was written. The results
on the earlier panel are retrospective. No training answer in this
extension comes from that panel.

Take an unlabelled tree shape on m internal junctions, and fill all
missing ports up to degree three with links to terminal junctions.
The outer cycles have length 19. Give each link either five or six
edges. Test **all placements** on a fixed ordering of each shape,
including symmetric placements. The first program of the student
proposes all degree-two neighbors of junctions. The target answer
is obtained from exact optimization of the internal junctions and
path contributions. Count opposite-answer pairs on the same shape
having the same number of long links and the same optimum. Retain
pairs leaving only the correct two relabelings among all 6,144 settings.

| Internal junctions | Shape | Placements | Opposite matched pairs | Identifying pairs |
|---:|---|---:|---:|---:|
| 1 | Singleton | 8 | 0 | 0 |
| 2 | Edge | 32 | 0 | 0 |
| 3 | Chain | 128 | 38 | 0 |
| 4 | Chain | 512 | 1,244 | 0 |
| 4 | Fork | 512 | 1,341 | 0 |
| 5 | Chain | 2,048 | 26,840 | 156 |
| 5 | Fork | 2,048 | 28,677 | 278 |
| | **Total** | **5,288** | **58,140** | **434** |

Trees of maximum degree three on at most five internal junctions
have exactly these shapes. The five-junction fork is a three-arm star
with one edge subdivided. The minimum is five for the 6,144-setting class and four for the
shared 4,608-setting class, both **within this search space**. The counts include
different placements of equivalent options. They are not counts up
to graph isomorphism. The [search](../algofoundry/aggregate.py) ranks
qualifying pairs first by m, then chain before fork, then number
of long links, then the two placement masks. It recovers the pilot's
five-junction pair as the first one.

### A smaller pair if the inner rule is shared

A post hoc [repeat of the search](../algofoundry/sharing.py) for
the shared class found 2,508 identifying pairs. There were none with
three or fewer internal junctions, 48 on a four-junction chain and none
on its fork. The two five-junction shapes yielded 1,186 and 1,274.
The [independent count](../verification/sharing.py) exploits a
simplification. For a fixed skeleton only a negating unary map can
distinguish these placements. Its branch table must then complement
one of the six associative tables. This excludes 001 and 011.

For a four-junction chain A–B–C–D the first shared example pair has
masks 25 and 44. Order internal links left to right, then the terminal
links by attachment point, starting with the least significant bit.
Lengthen A–B and both terminal links of A for the first input. In the
second lengthen C–D, one terminal link of A and the terminal link
of B. Both optima are 76. The second has six unsafe proposals and
the first has none. The pair leaves two shared settings but twelve
unrestricted settings. The [post hoc census](../results/sharing.json)
is separate from training, which still uses the five-junction pair.

## The two witnesses

Take A–B–C–D–E as the internal chain. Attach two terminal branches
at each end and one at each interior junction. All links have length
five except for two of length six.

* The negative input lengthens the two terminal links at A.
* The positive input lengthens the links A–B and B–C.

Each graph has 12 junctions, 46 internal vertices on ordinary links,
and 126 internal vertices on terminal cycles, hence 184 choices in
total. There are 36 proposed first moves. Both scalar lifts have
546 taps and an optimal program of 456 additions. The 89 available
savings are 7 × 9 from terminal cycles, 9 × 2 + 2 × 3 from link
interiors up to their penalties, and two from the reduced forest.
In the negative case the [even-link contraction](selector.md)
leaves the path B–C–D–E. There is a perfect matching. In the positive
case it leaves a three-vertex path on ABC, D and E. The two endpoints
are mandatory. Exactly 12 proposals lose one saving, namely the
three neighbors of each of A, B, C and E.

The two inputs have identical score and vote tables up to a single
column permutation for all the student's growth probes. The
[earlier proof](twins.md) uses only the identical lengths and degree
types. After a full student query the negative example leaves 558
of the 822 settings. The positive example leaves only the 90 with
a universal guarantee.

    python3 -m algofoundry.advise --rows examples/query-1.json --student
    python3 -m algofoundry.advise --rows examples/query-2.json --student

The selector never needs to see the 184 conditional labels to make
its prediction. It uses its own weights, the earlier boundary program,
the graph and the proposed choices.

## A direct two-bit proof

**Theorem.** In either stated language a setting answers every allowed
query correctly if and only if it answers the two tests correctly.
One binary test is insufficient.

Relabel the states so that an anchor sends zero. This changes the
internal tables and permutes the readout entries, with no change to
the answers. The unary map must negate. A constant map removes
length information on these links. The identity map passes every
message through regardless of length. In both cases all branch
messages and all proposal counts agree between the inputs.

For a negating unary map, write the branch table in order of zero,
one and two incoming ones. Each entry below gives the numbers of
ordinary proposals with zero, one and two incoming ones. Both inputs
also have 14 removed proposals. The entries are short to compute.
On a link of length p the sending junction's bit crosses p−1
negations before reaching the other junction. At a proposed neighbor,
the two incoming bits are the near junction's bit and the far one's
after p−2 negations. Traverse the chain in both directions.

| Branch | Negative counts | Positive counts |
|---|---|---|
| 000 | 4,18,0 | 4,18,0 |
| 001 | 5,16,1 | 5,16,1 |
| 010 | 0,22,0 | 0,22,0 |
| 011 | 9,4,9 | 1,20,1 |
| **100** | **4,18,0** | **8,2,12** |
| 101 | 13,0,9 | 9,0,13 |
| 110 | 8,10,4 | 6,6,10 |
| 111 | 5,12,5 | 7,4,11 |

The parity of every count is unchanged in each row. Thus every
candidate readout gives the same parity in both inputs. XOR and
equivalence cannot separate them. Neither can a constant. In each
row every type present in the negative example occurs in the
positive one. AND cannot be true only on the positive example.
OR can work only for row 100, the only row gaining a type. That
row forces the readout 0010. Thus an ordinary vertex sends one
precisely when no other neighbor sends one, and the final answer
is the OR of warnings. Reversing the state names gives the other
encoding. In the shared language the negating unary map and row
100 force the internal binary fold to be OR, so the same proof
covers unseen arities. The [induction on cut edges](selector.md)
then proves correctness. A matching constant answer always passes
one test and fails its opposite. This establishes the minimum in
number of examples. It does not identify a unique real logit vector.

## Fits and attempts at falsification

The earlier 128-choice pair leaves 42 fits in the larger truth-table
language and 24 in the shared one. Its negative and positive examples
have zero and three unsafe proposals. XOR agrees with OR on those
counts. The new positive count of twelve deliberately challenges this
ambiguity. Negative and positive outcomes both constrain a program
through a single bit. Each negative answer implies many individual
safeties under the intended task semantics.

We trained five seeds with 192 Adam updates each per condition. Every
condition fit the labels it was trained on. The table reports errors
**per seed**. All five runs within each row produced these counts.
Each ordinary tree was tested using each move separately, consecutive
groups of up to four, and one query containing all proposed moves.

| Training data, in order | 192 matrix queries | 3,136 singles | 834 small groups | 128 whole trees |
|---|---:|---:|---:|---:|
| New pair, either order | 0 | 0 | 0 | 0 |
| Negative twice | 105 | 733 | 502 | 122 |
| Positive twice | 87 | 2,403 | 332 | 6 |
| Swapped answers | 192 | 3,136 | 834 | 128 |
| Earlier pair, negative first | 51 | 0 | 131 | 65 |
| Earlier pair, positive first | 114 | 2,493 | 638 | 125 |

The earlier-pair comparison exchanges the two symmetric terminal
branches at the right endpoint relative to the archived 128-choice
drawing. This relabeling leaves the labels and rule scores unchanged.
The full search, extra training and retrospective replay took
6.67 parent CPU seconds on the reference machine. This excludes
the earlier study, the pilot and independent checks.

## Verification

The [records](../results/aggregate) contain both programs and the
complete fit histories. The [verifier](../verification/aggregate.py)
uses the independent matching reduction for target labels in the
search, a different bitset count for the separating programs and
literal edge-by-edge propagation on the chosen examples. It also
checks the scalar programs, replay of 6,720 additional gradient
updates and the retrospective results. The decoder has no archive
or optimizer in its execution path.

    python3 -I verification/aggregate.py
