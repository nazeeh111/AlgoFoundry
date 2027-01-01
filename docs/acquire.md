# Learn from every program without submitting every program

A verifier accepts a candidate or returns one comparison it fails.
What if we want to update the training weights for **all** the
candidates? On the [private-symbol problem](quiet-game.md), the
entire set of successful programs can be recovered in at most
**16 calls**. Some instruments require at least **nine**. The
exact optimum within that interval is open.

[Acquisition policy](../algofoundry/quiet_acquire.py) ·
[Compiled choices](../model/quiet-acquire.zlib) ·
[Independent proof](../verification/acquire.py) ·
[New trained weights](../model/quiet-active.md)

The [seven-call solver](quiet-guard.md) finds one program or proves
none exists. During training the verifier remains available after
a success. This permits learning a whole vector of rewards. Every
submission counts, including repeated acceptances. The oracle still
returns only one failed comparison on a rejection. The number of
available calls and the correct stopping condition depend on the goal.

## A general way to use acceptance

Let $i$ index proposals and $d$ index possible counterexamples.
The hidden instance specifies a set $D$. The verifier accepts $i$
if it passes every test in $D$. Write $B_{id}=1$ when proposal $i$
fails test $d$. The learner knows $B$ but cannot inspect $D$.

Suppose we can give an envelope $F_i$ for each proposal such that

* $i$ passes every test in $F_i$.
* If $i$ is correct on the instance, then $D\subseteq F_i$.

These two implications give the exact identity

$$
       i\text{ is correct}\quad\Longleftrightarrow\quad D\subseteq F_i .
$$

A rejection $d$ eliminates every proposal whose envelope excludes
$d$. Some of these proposals even pass the revealed comparison.
An acceptance restricts all future relevant tests to the accepted
envelope. Proposals with identical envelopes always have identical
labels. The construction can be used for any finite problem with
such necessary envelopes.

### Why this problem has useful envelopes

There are 14,896 primitive vectors in the six-term library. Only
644 pass all private comparisons. For each of these, compute the
[possible differences](quiet-balance.md#the-problem-and-the-algorithm)
from the allowed binary profiles. Enforce every implied comparison
with a private opponent and require the proposed vector to pass the
difference. The [original proof](../paper/seven/seven.pdf) shows that
every true requirement of an instrument solved by a vector belongs
to its envelope.

There are 347 distinct envelopes, with 197 differences in their union.
Keep even the nonmaximal envelopes. A candidate associated with a
smaller set can fail on an instrument where a larger set's candidate
succeeds. Group proposals only by equality. The representative of
each group is its earliest program in the common order. Labels outside
the 644 are always negative.

## The two shrinking sets

Maintain a set $T$ of unresolved representatives and a set $U$ of
relevant columns. Start with all representatives and their union
of envelopes. There are two kinds of deletion.

1. A representative passing every column still relevant to it is
   correct. Mark its group positive, remove the representative and
   intersect $U$ with its envelope. Repeat until this no longer
   applies. Drop columns failed by no remaining representative.
2. Query any remaining representative $i$. On acceptance intersect
   $U$ with $F_i$ and repeat step one. On a failed reply $d$, retain
   only rows in $T\cap K_d$ where $K_d=\{j:d\in F_j\}$. Mark the
   removed groups negative. Stop when there are no unresolved rows.

There is one qualification before any acceptance. A real instrument
can have a requirement outside the initial union, in which case the
library is infeasible. Each initial representative fails at least
one test in that union, as the verifier checks. Deleting columns all
surviving rows pass cannot make a remaining row have no failures.
Thus no positive is inferred before the first actual acceptance.
An outside reply empties the whole surviving set. Once an acceptance
is observed, any actual failure of a remaining row lies in $U$. Each
previously removed column either is absent from $D$ or passes every
remaining row. The positive inference in step one is now exact.

### Enlarging a child safely

For a fixed query consider all nonempty possible children
$T\cap K_r$ for columns $r\in U$ that it fails. It suffices to
certify the inclusion-maximal children. For a negative answer
with nonempty child, choose a maximal child containing it,
preferring the greatest size and then the smallest row mask.
Keep the larger set and its existing columns. This may retain
some false proposals. Every removed proposal was certainly false.
All later calls are genuine paid calls on the same instrument.
The alternative reply was used only to choose a superset. It
is never recorded as an observation.

The enlarged state can never retain the just-rejected program
because that program also fails the alternative column. This
makes the method useful even when a verifier returns different
truthful failures across calls.

### The binary rank certificate

Let $M=B[T,U]$ be the remaining failure matrix over the field with
two elements. Its rank is an upper bound on further paid calls.
Suppose a queried row has a nonzero entry. On acceptance, the
retained columns all have a zero in that row. They lie in a
proper subspace of the old column span. On rejection, the retained
rows have a zero in the covering reply's column, where the
queried row has a one. This gives a proper subspace of the old
row span. If the child is empty we are done. Additional deletions
cannot increase rank. Therefore **each paid query reduces rank
by at least one**, even with enlargement. In particular any
choice of a remaining nonconstant row suffices when the remaining
budget is at least the rank.

The initial rank is 175. The useful part of this argument is
that a computation can stop expanding branches as soon as the
remaining rank fits the budget. The theorem also works over any
field since the strict decrease uses a single nonzero coordinate.

## Finding a sixteen-call policy

The [compiler](../bench/acquire_compile.py) scores each choice by
how many distinct nonzero failure patterns can remain. For an
acceptance, count the patterns restricted to the new columns.
For a rejection, count the patterns surviving the exact child
before further simplification, taking the maximum over possible
rejections. Maximizing over all exact children includes the covering
ones. Minimize first the larger count, then their sum, then
representative index.

Explore up to five candidates within two of the best first score.
Keep a choice when the positive successor and all maximal negative
successors are solvable within one fewer call, using the rank
shortcut above. There is no completeness claim for this shortlist.
Retain only reachable exceptions to the first choice. At most
16 calls suffice with **168 exceptions** in a 3,325-byte file.
An unsuccessful exploratory search with a smaller cap would not
give a lower bound.

The [independent checker](../verification/acquire.py) builds the
envelopes separately, uses column elimination with the opposite
pivot order and constructs maximal children by strict containment.
Its proof traversal visits 75,108 state and budget combinations,
including 20,452 explicit expansions, 54,651 rank cutoffs and
five empty states. Later runtime states below the cutoffs are
covered by the rank argument. Empty negative children stop
immediately and need no further traversal. The expanded states have 94,929 maximal
negative edges. The checker also confirms that every stored
exception is reached. All checks are integer computations.

## Why eight calls cannot suffice

Use four events numbered from zero, with the mark at bit zero.
Encode a subset by its binary mask. Give every nonempty subset a
private symbol and let only the empty subset be quiet. Add the
following six shared symbols, each specified by the list of
masks that can emit it.

| Shared causes | Comparisons lost by removing this symbol |
|:---|:---|
| 7, 14 | 287, 603 |
| 3, 14 | 311, 383, 579 |
| 3, 7, 14 | 314, 386, 576 |
| 3, 6 | 319, 355, 391, 571 |
| 3, 6, 11, 14 | 323, 351, 395, 567 |
| 3, 10, 13 | 322, 352, 394, 568 |

Seven programs succeed. Removing any one row strictly enlarges
the solution set. Fix a verifier order on the original instrument.
To distinguish a deletion the learner must observe a failure
that disappears in that deletion. Otherwise restricting the order
to the remaining tests preserves every response. The six sets
on the right are disjoint. At least six failures are required.

Now consider adding one symbol to the original instrument in
each of three ways.

| Additional causes | Formerly successful programs lost |
|:---|:---|
| 9, 13, 14 | 8433 |
| 3, 10, 14 | 11345, 14514 |
| 10, 13 | 1081, 5174, 11313 |

Order all new requirements after the old ones. Every rejection
is preserved. Only a success from the affected set can distinguish
an addition. Those sets are disjoint, requiring three acceptances.
Thus at least nine calls are necessary on the original instrument
for a deterministic exact learner, even with a fixed order.

All ten instruments have a feasible program. At four events that
already proves they are solvable on every array. The checker
enumerates site assignments independently. The same examples
extend to any larger size by giving subsets involving new events
only private symbols, as in the seven-call theorem. This leaves
the comparison sets unchanged.

## What this changes for training

[The learned checkpoint](../model/quiet-active.md) uses 35
earlier instruments in a sequence chosen retrospectively.
Obtaining the full set of labels took 325 calls, including 186
acceptances. This yields exactly the weights from exhaustive
labeling. The model has 2,745 positive updates across 22,540
possible entries. The fourth block raises the cumulative counts
to 381 calls and 2,986 hits across 42 instruments.

The experiment reuses exposed cases to verify exact recovery.
The new bound and fit do not retroactively give the earlier
registered experiment an active training protocol. Neither does
a reduction in calls imply faster end-to-end training.

Run `sh tools/check-acquire.sh` to regenerate the choices, prove
the bounds, repeat training, and verify all acquired labels.
The [verifier](../verification/acquire_labels.py) reconstructs
labels using the actual replies and the complete success
implications without ever enlarging a child. It compares them with
full library enumeration and checks each checkpoint digest.

### Stronger controls and time costs

The [cost comparison](../results/routed/acquire-cost.json) checks
the same complete labels with six independent strategies in
[one harness](../bench/acquire_cost.py). Each call searches all
the comparisons of its instrument. The second method skips programs
ruled out by earlier replies. The last four all learn from both
success and failure. The three direct controls take the exact
negative child and have no stored exceptions. They choose the
first unresolved representative, the smallest original envelope
or the default priority of the sixteen-call procedure.

| Method | 35 training tasks | 288 exposed tasks | Reversed orders |
|:---|---:|---:|---:|
| Sweep 644 programs | 22,540 | 185,472 | 185,472 |
| Rejection filtering | 2,931 | 12,318 | 12,306 |
| First unresolved | 336 | 2,377 | 2,361 |
| Smallest envelope | 238 | 2,301 | 2,293 |
| Direct greedy | 315 | 2,271 | 2,286 |
| Certified sixteen-call policy | 325 | 2,411 | 2,431 |

The direct choices can be cheaper. The cap of sixteen is proved for
the compiled policy only. All six procedures obtained the same labels.
In particular the exposed verification probes recover all 10,373
positive labels in each order, including the programs for previously
held-out examples. No evaluation probe changes the released weights.

On one Python 3.12 run the 288 original-order cases took approximately
1,075, 70, 69, 115, 313 and 157 process milliseconds respectively in
table order. The 35 training cases took approximately 110, 10, 12,
11, 154 and 37 milliseconds. The shared initialization cost was 257
milliseconds. These illustrative times include the in-memory verifier,
exclude prior offline synthesis and depend on cache order. Methods
rotate between cases. Deterministic grammar calculations use bounded
caches shared by the direct and certified strategies. No response
or instrument label is cached across episodes. Small changes to
verifier cost or cache sharing can change the fastest method.

Related work on [constraint acquisition](https://ijcai.org/proceedings/2013/78)
asks about partial assignments. Here each query names a complete
score and the response can expose one violated inequality. The
aim is to identify every successful score, even when many hidden
comparison sets give exactly the same answer.
