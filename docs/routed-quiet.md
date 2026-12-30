# When can a decoder ignore the causes of silence?

A collision may look exactly like an empty site. If 64 events
light up 62 sites, we never have to ask which collisions look empty.
If they light up 61, checking individual events suffices.
In the worst case at 32 lit sites, **at least $2^{58}$ Boolean
questions** are necessary in the model below. This is a bound
on information acquired by a particular interface. It is not a
running-time estimate for physical sensors.

[Run the model](../model/routed-quiet.md) ·
[Decision code](../algofoundry/routed_quiet.py) ·
[Check the training](../verification/routed_quiet.py) ·
[Try to break the lower bound](../verification/quiet_worlds.py)

## The interface

Each of $n\ge2$ labeled events goes to exactly one of at least
$\max(3,n)$ sites. All routings are legal. A site receiving subset
$I$ can independently emit any symbol in its nonempty alphabet
$E_I$. Only one symbol, called quiet, is in $E_\varnothing$.
We want the location of event A. The instrument must be **solvable**,
meaning that no two legal histories with identical readings can
disagree on that location.

A decoder sees the legal observation, the identity of the quiet
symbol and the complete list of subsets producing each observed
nonquiet symbol. The only additional information it may obtain is
the answer to a query “Can nonempty subset $H$ emit quiet?”
One query gives one Boolean. There is no instrument-specific
preprocessing channel. Computation, visible lookups and storage
are counted separately from these queries.

Suppose $k$ readings are nonquiet. The marked site must be one.
Otherwise exchange it with an empty site, choosing a routing with
those two sites and any remaining events at a third. This would
produce identical readings with a different winner. More generally,
a possible marked cause and a disjoint unmarked cause cannot emit
the same symbol. This argument depends on solvability for all
histories.

With $k=1$ the answer is immediate. For $k\ge2$, put
$$
N=n-1,\qquad d=n-k-2,\qquad T=\sum_{h=1}^{d}\binom{N}{h},
$$
where the sum is zero for $d\le0$. The $N$ events other than A
are called nuisances.

**Result.** There is an exact decoder whose largest question has
size at most $\max(0,d)$. No smaller nonnegative cap suffices in
general. At this optimal cap, every one of the $T$ possible
nuisance subsets must be available to the decoder across instances.
The algorithm asks at most $T$ questions on one instance. Even
with unrestricted sizes and adaptive choice, the worst-case number
of questions for a deterministic exact decoder is at least $T/16$.
These statements concern three different quantities, maximum
question size, repertoire across inputs and calls on a single input.

## The three-term rule

For each nonquiet reading, let $P$ indicate that A alone can emit
it, $Q$ that some single nuisance can emit it and $R$ that A with
one nuisance can emit it. The [trained program](../model/routed-quiet.json)
assigns the score
$$
2P-Q+R .
$$
It selects the greatest score when the following certificate applies.

**Local lemma.** If the marked site and a nonquiet rival together
hold at most three events, the marked site strictly outranks it.

* If A is alone, its site scores at least two since $Q=0$.
  A rival has $P=0$ by disjointness and scores at most one.
* Otherwise the marked site has A and a nuisance B. The rival
  has a single nuisance C. The winner has $R=1$ and the rival
  has $P=0,Q=1$. A tie or reversal requires $Q=1$ at the
  winner and $R=1$ at the rival. By disjointness these alternative
  causes must be B alone and A with C. Swapping A between these
  two sites would preserve both symbols, contradicting solvability.

This proof applies to any disjoint nonquiet assignment, even before
checking whether its remaining events can be silent. The remaining
events can always be placed at other sites with some legal symbols.

**A limit on local scores.** With four events let $x$ be available
from B or ABD, $y$ from C or ABC, and $z$ from D or ACD.
Give every nonempty subset its own additional private symbol
and let only the empty set be quiet. With two nonquiet sites the
required strict comparisons are $x>y$, $y>z$, $z>x$. A mark
change between two different shared symbols would have to move
different extra nuisances, with all other sites unchanged. Two
copies of the same shared symbol would require the same nuisance
twice. Hence the book is solvable. This cycle defeats every local
scalar ranking, even one given the number of nonquiet sites.
The [signed example](routed-sum.md) also defeats context-free scores.

## From a local score to an algorithm

Take the highest scoring visible site as the default, breaking ties
by position. Enumerate disjoint causes of the nonquiet readings,
retaining one representative per union. With an equal union,
all possible quiet completions are identical. Different marked
locations on such representatives would therefore preclude a
legal completion. A union without A cannot be completed.

For each prospective winner different from the default, let $H$
be the set of remaining events. Check only $|H|\le d$. If $H$ is
empty the assignment already works. Otherwise test whether $H$
partitions into groups that can emit quiet. It is enough to try
each part containing one fixed element, then solve the remaining
subproblem. Cache every Boolean answer and subproblem.
There are enough quiet sites even for singleton parts. A successful
completion proves which site wins. If none succeeds, use the default.

**Proof.** Any actual assignment skipped because it leaves more
than $d$ events in quiet sites has at most $k+1$ events on the
$k$ nonquiet sites. Each nonquiet site needs at least one event.
The winner and any one rival therefore hold at most three together.
The local lemma forces the default to be correct. If $d<0$, the
whole disjoint-assignment search can be skipped. At $d=0$, only
an assignment with no events left over can overturn the default.
Every query concerns a subset of one of the tested remainders.

**Computation.** If nonquiet site $i$ lists $a_i$ causes and there
are $p_i$ distinct unions entering that step, the dynamic program
tries $\sum_i p_i a_i$ disjoint unions. It can have $2^n$ states.
The silence subproblems together try at most
$\sum_{h=1}^d \binom{N}{h}2^{h-1}$ candidate parts. These are set
operations, excluding bit widths and the cost of the oracle.
The fast path reads the nonquiet lists and computes three flags
per site. A separate symbolic control pays for the union search
and takes any disjoint visible assignment containing A and at most
$k+1$ events as its default. If none exists the search covers every
legal possibility. The same lemma proves this control has the same
query cap. The query bound does not require the weights to have been
learned.

## Every small question can be indispensable

Assume $d\ge1$. Choose any nonempty nuisance set $H$ with
$|H|\le d$. Extend it to a set $L$ of size $d+1$ and put
$S=L\setminus H$. Outside $L$ there are exactly $k$ nuisances.
Call two B and C. Each of the other $k-2$ has a private singleton
reading. Make $x$ available from B or from A, B and all of $S$.
Make $y$ available from C or from A and C.

Every nonempty subset always has its private symbol. In one
instrument the only nonempty cause of quiet is $H$. In the other
it is $L$. In both, observe $x,y$, the $k-2$ private singleton
readings, then quiet everywhere else. With $H$ the winner is $x$.
With $L$ it is $y$.

Both instruments are solvable on every routing. A possible change
of winner must exchange $x$ and $y$ roles, requiring the events
of $S$ to enter or leave quiet sites. Only one nonempty quiet
group can occur, since events cannot repeat. Neither $H$ nor $L$
equals $S$. A private symbol fixes its subset and cannot supply
the difference. Thus two instruments with the same visible
information disagree only on the answers at $H$ and $L$.
A decoder restricted to size $d$ must ask about $H$ on this
input. Taking $|H|=d$ proves the size lower bound.

## Many questions on a single input

Still take $d\ge1$. Reserve B and C. Divide the other nuisances
into $U,V,F$ with $|U|=|V|=t$ and $|F|=N-2-2t$, where
$1\le t\le \lfloor k/2\rfloor$. Use the following shared symbols
in addition to private symbols. Omit unused types.

| Symbol | Possible causes | Occurrences in the observation |
|:---|:---|---:|
| $x$ | B alone, or A and B with one member of $U$ and any subset of $F$ | 1 |
| $y$ | C alone, or A and C with one member of $V$ and any subset of $F$ | 1 |
| $p$ | One member of $U$ | $t-1$ |
| $q$ | One member of $V$ | $t-1$ |
| $r$ | One member of $F$ | $k-2t$ |

The only nonempty cause of quiet is **one** secret set. It
consists of one member of $V$ or of $U$, plus at most $d-1$
members of $F$. The former makes $x$ the winner, the latter $y$.
For example, on the $V$ side use the other $t-1$ members of $V$
for $q$. Place one member of $U$ at $x$ and the rest at $p$.
After reserving the silent members of $F$, enough remain for $r$
because $|F|-(k-2t)=d-1$. Put all spare members of $F$ at $x$.

Changing which of $x,y$ carries A would change the counts of
events from $U,V$ at those sites in opposite directions. Each
other nonquiet symbol fixes those counts. Quiet can change at
most one of the two counts in a given instrument. Two $x$ sites
cannot coexist since both would need B, and similarly for $y$.
Thus every instrument is solvable.

There are
$$
L(t)=t\sum_{j=0}^{d-1}\binom{N-2-2t}{j}
$$
possible secrets for each answer and the same public input
throughout. Until at least $L(t)$ questions have been asked,
an all-negative transcript remains compatible with both winners.
This applies to every adaptive deterministic strategy, even one
allowed to ask about larger sets. Under the uniform distribution
on these $2L(t)$ cases, a deterministic strategy with at most $q$
questions can succeed on at most $L(t)+q$ cases. Fix its all-negative
path and count the cases it can hit plus the remaining guesses.
Averaging over random seeds gives $q\ge(1-2\epsilon)L(t)$ also
for randomized decoders with worst-case error at most $\epsilon$
and a hard cap of $q$ queries for every input and seed. Expected
cost can be smaller. On this family alone, choose a side uniformly,
try its secrets in random order and return the other side if all
fail. On each input this uses $(3L(t)+1)/4$ queries in expectation
and never errs.

**Compact visible data.** For even $n=2k\ge6$, take $t=1$.
Remove the optional members of $F$ at $x,y$, and allow $r$ to
come from one or two members of $F$. The remaining $k-2$ sites
of type $r$ can accommodate between $k-2$ and $2k-5$ events.
The same $U,V$ argument holds. There are only quadratically
many visible cause entries across distinct observed symbols,
and $L(1)=\sum_{j=0}^{k-3}\binom{2k-5}{j}=2^{n-6}$.
The full collection of private symbols need never be supplied
to the decoder.

## The factor of sixteen

Write $A_j(m)=\sum_{i=0}^{j}\binom{m}{i}$ and take negative
indices as zero. If $12d\ge N-3$, set $t=1$ and $m=N-4$.
Expanding four times by Pascal's identity gives
$$
A_d(N)-16A_{d-1}(m)=
\binom{m}{d}-11\binom{m}{d-1}-5\binom{m}{d-2}-\binom{m}{d-3}.
$$
The first term is at most eleven times the second binomial
coefficient by the assumption on $d$. Thus $T\le16L(1)$.

If $12d<N-3$, take $t=\lfloor N/(4d)\rfloor$. This is at least
three and $2t\le k=N-d-1$. Relative to $\binom Nd$, the single
term $t\binom{N-2-2t}{d-1}$ equals $td/N$ times the probability
that a uniform $(d-1)$-subset of $N-1$ items avoids $1+2t$
specified items. Here $td/N\ge3/16$. By a union bound the
probability is at least
$$
1-\frac{(d-1)(1+2t)}{N-1}\ge1-\frac1{12}-\frac12=\frac5{12}.
$$
Consecutive descending binomial coefficients have ratio at most
$d/(N-d+1)<1/11$, so $\binom Nd/T\ge10/11$. The product
$(3/16)(5/12)(10/11)$ exceeds $1/16$, proving the claim.

## Checks and scope

The [finite checker](../verification/quiet_worlds.py) constructs
1,608 instruments for the address argument, 214 for the count
argument and ten compact instances through nine events. It tests
whether a pair of marked placements can be completed to a
collision. The [deployment tests](../tests/test_routed_quiet.py)
exercise all three decoders on those observations. A separate
test checks the shared partition routine on all 32,768 families
of possible silent groups on four elements. The general
claims rely on the arguments above. These finite checks are there
to expose mistakes in the proof or implementation.

This is an exploratory extension of the signed collision study.
The score follows a supplied feature search and the reduction
from missed comparisons to silent groups was developed analytically.
Solvability, independent emissions and the query interface are
essential. Known additive structure can make silence predictable,
as in the [subset-sum decoder](routed-sum.md).
