# How much can a single counterexample buy?

A designer tries six-coefficient programs against a hidden signal
decoder. A verifier either accepts a program or points out one
comparison it fails. How many proposals suffice, even if the
verifier is free to choose an unhelpful comparison?

**Exactly seven in the worst case.** Choosing the entire list in
advance requires exactly **75**. Both results hold at every event
count $n\ge4$ in the model below. The final acceptance is paid.
The learner influences typical paths. Finite search and proof
certificates establish the worst case.

[Try the solver](../model/quiet-game.md) ·
[Upper bounds](../bench/quiet_game.py) ·
[Find hard instruments](../bench/quiet_witnesses.py) ·
[Verify both theorems](../verification/quiet_game.py) ·
[Feedback sensitivity](quiet-orders.md)

## What is hidden?

There are $n$ distinct events and at least $n$ sites. One event A
is marked. All routings are allowed. A site emits a symbol from
a set determined by its subset of events. These choices are
independent once the routing is fixed. Empty sites emit the
quiet symbol. As in the [silence problem](routed-quiet.md),
assume every observation identifies the marked site uniquely.
Here we also require each nonempty subset to have at least one
private nonquiet symbol. No other subset can emit that symbol.
There is no limit on additional shared symbols.

A reading has a binary profile
$$
x=(M_1,N_1,M_2,N_2,M_3,N_3).
$$
For example, $M_2=1$ means some pair containing A can emit
the reading. Similarly $N_2$ indicates a pair without A.
Different flags can hold together. Let $D$ consist of $x-y$
for all nonquiet readings from disjoint nonempty causes of
combined size at most four, with A at the first site. Such a
pair can be realized by sending all other events to other sites.
Any number of other readings can occur, including quiet ones.

The proposal library consists of the 14,896 nonzero integer
vectors in $[-2,2]^6$ with greatest common divisor one. A
proposal $w$ passes exactly when $w\cdot d>0$ for every $d\in D$.
One paid trial returns acceptance or any $d\in D$ with nonpositive
margin. Only these replies reveal information about the hidden
instrument. The aim is to obtain acceptance if possible, otherwise
to prove infeasibility within this library. The solver is deterministic.
It can do arbitrary computation between trials.

An accepted rule ranks the marked site correctly whenever at most
two extra events land on nonquiet sites beyond one per site. Each
rival and the winner then hold at most four events. This extends
the [hybrid decoder](routed-quiet.md) to skip assignment search
when $n-k\le2$ and to ask about silence only up to size
$\max(0,n-k-3)$, where $k$ is the number of nonquiet sites.
These stronger conclusions apply to the certified instrument.

## A fixed list of 75

The private symbols give six mandatory comparisons. Write the
weights as $(a,b,c,d,e,f)$ in profile order. We must have
$$
a>\max(b,d,f),\qquad c>\max(b,d),\qquad e>b.
$$
Exactly 644 proposals survive. Call this set $P$.

Consider a program $w\in P$. Which comparisons could occur on an
instrument where $w$ works? Build a set $F(w)$ that contains them
all. Start with all 64 binary profiles per site. The following
necessary conditions discard pairs.

1. Some marked size $i$ in $x$ and unmarked size $j$ in $y$ have
   $i+j\le4$. In particular each reading has a relevant cause.
2. If A alone could emit a symbol, no unmarked cause can emit it.
   A disjoint marked and unmarked cause sharing one symbol would
   allow their locations to be exchanged. Thus $y$ cannot have
   $M_1$ and any profile with $M_1$ has no unmarked flag.
3. Discard $x$ with $N_1$ when $y$ has $M_2$. If B alone can emit
   $x$, B must be in the actual marked cause. If A with C can
   emit $y$, C must be in the actual unmarked cause. Thus B and C
   are distinct. Sending B to the first site and AC to the second
   would require the reverse comparison on just three events.
4. Every marked size $i$ of either symbol forces it to beat each
   private unmarked size $j$ with $i+j\le4$. Similarly every
   unmarked size forces it to lose to all compatible private marked
   sizes. The necessary disjoint subsets exist because $n\ge4$.
   Finally $w$ must rank $x$ strictly above $y$.

Keep $x-y$ for each remaining pair. Some surviving pairs may be
incompatible with one another on a single instrument. This
relaxation is safe because **one successful program covers the
entire target set**. If $w$ passes, then $D\subseteq F(w)$.
Furthermore $w$ passes every comparison in its own $F(w)$.

Over the 644 programs there are 347 distinct sets with 197
different differences in their union. Exactly 75 sets are maximal
under inclusion. One representative of each suffices, because
every feasible target lies inside one of the maximal sets.
These counts can be [reconstructed from the definitions](../verification/quiet_game.py).

**Necessity.** The [lower certificate](../results/routed/game-witnesses.zlib)
gives 75 genuine four-event instruments with pairwise disjoint
nonempty sets of passing programs. On 74 instruments the solution
is unique. One has two solutions. Every fixed list needs an entry
for each instrument. This proves optimality even if the list can
stop as soon as it obtains acceptance.

## A decision procedure with seven submissions

Number the maximal sets $F_j$ and let $S$ initially contain all
75 indices. For a reply $d$, keep just the indices in
$$
V_d=\{j:d\in F_j\}.
$$
The new state is $S\cap V_d$. An empty state proves infeasibility
by the covering argument. A reply outside the 197 possibilities
has empty support and proves the same thing.

At a nonempty state and with budget $b>0$, a safe proposal must
pass every difference for which the reduced state cannot be
handled in $b-1$ trials. Any other rejection leaves a safe
continuation. Use this recurrence with the empty state always
resolved and a nonempty state unresolved at budget zero. It is
exact for a relaxed problem in which each maximal set itself
may be the hidden target. Induction on the remaining budget
proves the upper bound on actual instruments.

At budget seven the relaxed game permits 44 initial proposals.
At each state choose the [highest valued](../model/quiet-rank.md)
program among moves attaining the minimum remaining depth.
The compiler also emits a frequency-based variant and one with
a fixed simplicity order. The independent verifier checks all
reachable nonempty reply transitions. The stored budget must
decrease on every one. This proves termination without trusting
either the optimization or the weights.

## Why six adaptive trials can fail

Failure in the relaxed game alone would leave a gap. We need an
adversary using real instruments. Give each subset its private
reading, make silence exclusive to the empty set, and add shared
symbols. These symbols are specified by lists of masks from 1 to
15, with event bits A, B, C and D. For example, a list $(3,6)$
allows AB and BC to emit the same symbol.

The search constructs symbols in two groups. In feature order
the possible causes on the left are B, AB, BC, ABD and BCD,
omitting A alone. On the right they are C, AC, CD, ABC and BCD.
Choosing different sublists gives different profiles. All causes
on the left contain B, all on the right contain C. Either omit B
alone on the left or omit AC on the right. This prevents a
disjoint comparison with the mark on the right and a rival on
the left. Two score cutoffs on the right help the constructor
assemble compatible sublists for each program. It retains 212
distinct inclusion-maximal requirement sets among these examples.

For the fixed-list lower bound the search needs four further
instruments. It enumerates possible shared symbols with at most
one cause per flag. Two symbols are compatible for a candidate
if it passes all cross-comparisons. A clique of compatible
symbols can be added together. The search continues until it
isolates a required solution set. Neither generative procedure
needs to be exhaustive. The checker directly verifies each
resulting instrument.

**Proof certificate.** A leaf represents a feasible instrument.
A branch lists several possible replies with a child for each.
Each reply occurs in **every** instrument under its child.
No proposal in $P$ passes all the replies at a branch. For any
proposal, therefore, the adversary can give a failed comparison
and move to the corresponding child. The certificate has 314
branch nodes and 2,573 root-to-leaf paths, each permitting six
failures. Proposals outside $P$ can always be rejected on a
private comparison shared by every instrument.

This argument also works when the verifier uses one fixed but
unknown priority order. If a proposal fails an earlier reply,
return the earliest such one and stay at the same node.
Otherwise append a new failed reply to the order and move to
the selected child, or stay put on a mandatory private comparison.
Every reply already given is common to the remaining instruments.
After six failures, choose a descendant leaf and append its
other comparisons to the order. Because the designer is
deterministic this one fixed instrument and order reproduce
the interaction from the start. A seventh submission is needed
for paid acceptance.

All witnesses extend to $n>4$ by giving subsets involving any
added event only private symbols. The additional relevant
comparisons with private symbols already occur on four events.
The original shared comparisons remain possible. With no
nonempty quiet causes a move of the mark between two shared
sites can use only original events, so the same disjointness
argument excludes it. A private symbol cannot change its cause.
Hence the witnesses remain solvable and have unchanged tests.

## Scope

The theorem compares two ways to search a specified finite
program library with a specific oracle. It does not price access
to a full codebook, count primitive CPU operations or lower-bound
the cost of locating a signal in an arbitrary sensor model.
The three tie rules have the same guarantee. The [feedback
study](quiet-orders.md) measures how their typical behavior differs.
