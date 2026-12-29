# A missing comparison explains four failures

A signal of size three and two unit signals collide in a single
channel. The result could be one. A program trained only on the last
block of examples sometimes ranks that unit **below silence**. One
earlier example repairs the mistake. We can prove exactly how the
repair carries over from signed sums to arbitrary sets of symbols.

[Model and training](../model/routed.md) · [Verifier](../verification/routed.py) ·
[All 256 feature subsets](../results/routed/audit.json) ·
[Interventions](../results/routed/interventions.json)

## The task

Each of A, B and C goes to one of at least three sites. We need
the site of A. For any subset $I$ of these events, let $E_I$ be
the nonempty set of symbols it can produce at a site. The empty
subset produces just one symbol. Every routing is allowed and every
combination of local emissions is possible given a routing.
Addition and order of the symbols are unnecessary.

Number the events by 1, 2 and 4. The index of a subset is the sum
of its numbers, so $E_3$ is the set for A together with B. Let
$m_i(x)$ be one if $x$ belongs to $E_i$, zero otherwise. The learned
rule adds the following five contributions to score a symbol.

| Cause | Empty | A | B | AB | C |
|---|---:|---:|---:|---:|---:|
| Weight | −6 | 3 | −3 | 2 | −2 |

The largest score across sites wins. Overlapping memberships count
separately. A symbol in B and C but in none of the three other
selected sets scores −5.

## Exactly when recovery is possible

**Theorem.** Two conditions are necessary and sufficient for any
decoder to work on every observation. Whenever they hold, the learned
score works.

1. If $I$ contains A, $J$ does not, and the subsets are disjoint,
   then $E_I$ and $E_J$ have no common symbol.
2. At least one of $E_2\cap E_3$ and $E_4\cap E_5$ is empty.

If the first condition fails, place $I$ and $J$ at two sites and put
the remaining events at a third. The first two sites can emit the
same symbol. Interchange their roles to obtain a different correct
answer for the same observation. If both intersections in the second
condition are nonempty, the assignments $(AB,C)$ and $(B,AC)$ can
give identical observations while moving A.

To prove sufficiency, take general weights $(a,b,c,d,e)$ in the
displayed column order. The following strict inequalities suffice.

$$
 c+e>a,\qquad 0>c+d,\qquad e>c,\qquad c+d>e,\qquad b>d.
$$

They imply $a<c+e<c<e<c+d<0<d<b$. Apply the two conditions to the
actual subset at the winning site.

* **A alone.** Its score is at least $b$. Every rival has score
  at most $d$.
* **AB.** The winning score is at least $c+d$. Rivals contain
  C alone or are quiet, scoring at most $e$.
* **AC.** If its symbol cannot be emitted by C alone, the score
  is at least zero. A rival with B scores at most $c+d<0$. If the
  winning symbol can also be emitted by C, the score is at least $e$.
  Now the second condition prevents any B symbol from also coming
  from AB. Its score is at most $c<e$. Silence loses in both cases.
* **ABC.** The winning score is at least $c+e$. All other sites
  are quiet and score at most $a$.

These are all the possibilities. The learned integers give margin
at least one on every comparison.

## Five comparisons suffice and all five are needed

Give each event a fixed positive magnitude and either sign. The
observable is the sum at each site. The following three magnitude
triples produce all five inequalities. In each line move A and the
other indicated signals to the winning site. The displayed rival
uses the remaining signals or is quiet.

| Magnitudes A, B, C | Winner | Rival | Necessary comparison |
|:---|:---|:---|:---|
| 3, 1, 1 | $3-1-1=1$ | $0$ | $c+e>a$ |
| 2, 1, 4 | $2+4=6$ | $1$ | $0>c+d$ |
| 2, 4, 1 | $2-1=1$ | $4$ | $e>c$ |
| 2, 1, 4 | $2-1=1$ | $4$ | $c+d>e$ |
| 3, 1, 1 | $3$ | $1+1=2$ | $b>d$ |

Every triple satisfies the two solvability conditions. The five
left-minus-right margins form an invertible integer change of
coordinates with determinant of absolute value one. For each margin
one can set it to zero while setting all four others to one. In
the [audit](../results/routed/audit.json), `basis` expresses each
of the 41 possible projected differences as a nonzero nonnegative
integer combination of the five margins. The
[checker](../verification/routed.py) verifies both directions of
the change of coordinates exactly.

A comparison rules out one of those zero-margin witnesses only if
its difference is a positive multiple of that single margin.
Membership differences are in $\{-1,0,1\}$, so each direction must
itself occur. At least five comparisons are necessary. Inverting
the five margins also gives the unique componentwise smallest
absolute integer weights with unit or larger gaps, exactly those
learned. These statements assume this particular five-feature
linear class.

To see why at least three signed arithmetic tasks are necessary,
encode the projected signature by $\sum_{i=0}^4 2^i m_i(x)$.
The first, third and fourth comparisons above require projected
pairs $(20,1)$, $(16,4)$ and $(12,16)$, respectively. These are
their only realizations in the universal comparison graph.
Let the magnitudes be $T,B,C$. The first requires $B=C$. In the
second pair the winner must come from AC and also be a C symbol,
forcing $T=2C$. In the third pair an AB emission must be a B symbol,
forcing $T=2B$. Any two of these conditions imply $T=B+C$, allowing
A alone to mimic BC. Thus no solvable single-magnitude task covers
two of these directions. The three displayed tasks attain the bound.
They need not identify the representation itself.

## From finite training to a universal check

For a symbol $x$ its signature is the eight-bit integer
$\sum_{i=0}^7 2^i m_i(x)$. Only a pair of signatures matters for
a strict comparison. We can check every pair without enumerating
unbounded alphabets.

Take two distinct candidate symbols and place each in exactly the
sets indicated by its bits. Give every remaining empty set a private
filler symbol. Reject an inconsistent quiet set. Check all nine
placements with A at site zero against all nine with A at site one.
The two placements conflict if their corresponding sets intersect
at every site. Finally require a placement with the first candidate
at the target and the other at a rival.

A pair on any solvable book passes this test. Removing other symbols
and adding private fillers creates no new intersection between
different sets. A pair passing it is realized by the constructed book
itself. The two solvability conditions show why three sites suffice.
There are 752 directed comparisons. Each occurs on some book. For
example, pairs $(2,1)$ and $(2,5)$ cannot occur together because
they assign different signatures to the unique quiet symbol.

The arithmetic tasks generated 103 of these comparisons. The final
block alone lacks $(148,65)$. The three-event sum $3-1-1$ has
signature 148 and silence has signature 65 on that example. The
last-block weights $(-4,3,-3,2,-2)$ put the unit at −5 and silence
at −4. Replaying this example changes only the quiet coefficient,
to −6. That fixes exactly four comparisons, the Cartesian product
of winning signatures $\{148,212\}$ and losing signatures $\{1,65\}$.
All four project to $(20,1)$. The [replay study](../bench/routed_interventions.py)
deletes each task from the last fit while keeping the incoming
checkpoint fixed. It also deletes each unique comparison separately
in a fixed-mask fit from zero, and adds each earlier example alone
to the last block. The [independent replay](../verification/routed_interventions.py)
reconstructs all 130 interventions.

The pooled fit gets the same rule. So does training on the last two
blocks. The 103 comparisons already imply every required comparison
for this linear representation. A fit with all eight tests makes
nine errors beyond training. These results isolate the contribution
of a past observation and the choice of representation. They give
no blind estimate of open-ended discovery and no advantage for an
ordering of all three blocks.

## Three ways of counting tests

Project each directed pair onto a fixed feature subset. A universal
strict scoring table exists exactly when the resulting directed
graph has no cycle, including a self-loop. Its minimum number of
score levels is the number of vertices on a longest directed path.
Assign ranks starting at zero on sinks and remove them successively.
This achieves the bound.

Of 256 choices, 32 work. Eight smallest choices each use five fixed
memberships and require six levels. A sixth membership permits five
levels. No unrestricted shared score uses fewer than five. Even the
one signed task $(4,2,1)$ forces the strict chain of symbols
$4>3>2>1>0$ by routing and choosing signs. Source-only feasibility
agrees on all 256 masks, but the estimated number of levels is too
small for four of them. Compiling the source-only ranks on mask 31
makes 16 errors on the full graph.

If subsequent membership questions can depend on earlier answers,
the [compiled tree](../results/routed/interventions.json) for the
certified mask 31 uses at most four. Four are necessary. Consider
a book with a distinct private symbol for every subset. There are
four disjoint pairs of complementary causes $I,I^c$ with A in $I$.
Each pair requires different scores. On the branch answering no to
every question, three questions cannot touch all four pairs. The
two private symbols of an untouched pair give identical answers.
This lower bound concerns membership tests on one symbol at a
time. With a prepared dictionary, execution uses a lookup.

## Why three events matter

A fourth event can separate global recovery from local ranking.
Give A magnitude 10, with nuisances of magnitudes 1, 5 and 8.
Use all signs. The nuisance sums belong to
$S=\{\pm2,\pm4,\pm12,\pm14\}$. The sets $10+S$ and $-10+S$
are disjoint. The total of all sites identifies the sign of A.
Twice one site minus the total flips the signs outside that site.
It gives the same sign of A precisely at the correct site.
This is a global decoder.

A strict score of a local symbol alone cannot work. Observation
$(1,5,0)$ requires ranking 1 above 5 since $10-1-8=1$.
Observation $(1,5,8)$ requires ranking 5 above 1 since $10-5=5$.
The [tests](../tests/test_routed.py) check every placement and sign
for this example and construct a real input for each of the 752
three-event comparisons.
