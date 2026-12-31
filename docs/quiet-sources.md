# Which arithmetic lessons change a search on unfamiliar instruments?

The [one-step solver](quiet-balance.md) identifies the strongest
challenger among programs with the best early record. This page
classifies all possible signed lessons with two or three events
and asks when a single four-event problem can force its final
preferred program.

[Exact census](../results/routed/balance-sources.json) ·
[Recompute it](../verification/balance_sources.py) ·
[Original signed fit](../bench/routed_quiet.py)

## An early lesson outside the training range

Each event has a positive real magnitude and contributes that
magnitude with either sign. The first event is marked. Every
routing and sign choice is possible. A site displays the sum
and zero is quiet. The first magnitude must not be a signed
partial sum of the others. This is precisely the solvability
criterion for real sums. For necessity put all the canceling
events at one site and exchange with an empty site. For
sufficiency collapse every other site to a single sum. If the
marked site could be different, two assignments would have a
common ordered pair of totals with opposite marked locations.
The [two-channel argument](routed-sum.md) writes the difference
between nuisance contributions as $(u+v,u-v)$ for signed partial
sums $u,v$. To match the two marked contributions, one of $u,v$
must vanish and the other must equal the marked magnitude up to
sign. This argument works over the reals.

Keep the four-event training block fixed. Allow **any finite
collection** of solvable signed two- and three-event lessons as
the earlier block. Order and repetitions are unrestricted. The
resulting greedy policy attains seven calls exactly when that
collection includes a triple proportional to at least one row
below. The two nuisances can be interchanged.

| Mark | Nuisance | Nuisance | Comparison rejecting 11344 |
|---:|---:|---:|---:|
| 2 | 1 | 4 | 280 |
| 3 | 1 | 1 | 316 |
| 4 | 2 | 3 | 388 |
| 5 | 1 | 3 | 316 |

Program 11312 passes every such early lesson. Among the other
candidates ahead of it in the late ranking, exclude the late
winner 8444 by definition of the transfer rule. Each exception
in the table rejects 11344 and both remaining rivals 14512
and 13648. In every other case 11344 remains perfect and is
first in the challenger order. Hence a single bit records
whether the earlier collection changes the outcome. The last
row lies outside the training range for triples.

**Proof of completeness.** All readings are partial sums with
coefficients $-1,0,1$. Comparisons of symbol profiles depend
only on which readings coincide, including coincidences with
zero. Every equality has a normal with entries from $-2$ to
$2$. With two positive magnitudes the only exceptional ratios
are $1/2,1,2$. With three, divide each normal by its common
factor and choose a common sign. There are 30 planes meeting
the strictly positive region. An equality pattern has rank
zero, one or two, since the magnitude vector is nonzero. For
rank two take the cross product of every pair of distinct
normals and retain the 82 distinct positive rays. Thus the
empty pattern, the 30 singletons and the 82 ray patterns cover
all possibilities.

The checker exhibits integer representatives for all 113
patterns. Exactly 84 are solvable. They induce 33 distinct
comparison sets. Every exception is on one of the isolated
rays and the full list reduces by symmetry to the table.

## An entire program forced by four comparisons

The late winner is 8444, with coefficients $(2,-2,1,-2,1,0)$.
Over all solvable signed quadruples of positive real magnitudes,
**only $(5,3,3,4)$** up to scaling and nuisance permutation has
8444 as its unique solution in the full library. This identifies
the preferred representative. The policy's first proposal on a
new instrument is a separate decision.

For this quadruple consider the following comparisons. Concatenated
letters indicate events sent to a site. A is the mark. The two
sites use disjoint causes in each row. Scores use the complete
profiles, including alternative ways to produce a reading.

| Code | Winning reading and one cause | Rival and one cause | Strict margin |
|---:|:---|:---|:---|
| 318 | 1 from ABC | 4 from D | $c+d-b-f$ |
| 352 | 8 from AB | 1 from CD | $-d-e$ |
| 368 | 4 from ABD | 3 from C | $e+f$ |
| 579 | 5 from A | 2 from BCD | $a-c-f$ |

Each margin must be at least one. Adding the middle two gives
$d\le f-2$, hence $f\ge0$ since $d\ge-2$. Adding the outer
two gives

$$
2\le a-b+d-2f\le4+(f-2)-2f=2-f .
$$

It follows that $f=0$ and equality holds throughout. This
forces $a=2,b=-2,d=-2$. The middle rows force $e=1$ and
the outer rows force $c=1$. The program passes all 22 required
comparisons. No three of those 22 isolate a single program,
as checked on every three-element subset.

## Why the four-event census covers all positive reals

There are 272 primitive normals up to sign in four dimensions.
Ignore coordinate hyperplanes and any equation that immediately
forces a marked zero. This leaves 242. Allowing arbitrary signs
on the magnitudes changes nothing since signs are already freely
chosen. We may therefore change signs and permute nuisance
coordinates to reduce the first normal to one of 17 forms.
Use the entire list of 242 for subsequent intersections.

The checker starts in four-dimensional space. Every additional
independent equality reduces the dimension by one. To intersect
a basis with a form $l$, take any basis vector $v$ with $l(v)\ne0$
and replace each other vector $u$ by $l(v)u-l(u)v$. This is a
basis of the intersection, since each new vector belongs to the
kernel and independence follows from the original coefficients of
the $u$ vectors. The six two-by-two minors of a two-vector basis,
normalized up to common scale and sign, identify its plane. Indeed
a vector lies in the plane exactly when its exterior product with
the basis pair is zero.

In each subspace take a representative avoiding every additional
equality that does not vanish identically. Starting at $x=0$ add
each integer basis vector in turn with multiplier $1+2\sum_i|x_i|$.
For any allowed normal its next nonzero integer evaluation then
overwhelms the previous partial value. Consequently a form vanishes
at the representative exactly if it vanishes on the entire basis.
Dropping a zero coordinate or marked zero at this step only prunes
subspaces whose descendants would violate the same condition.
Take absolute values, sort nuisances and divide by the common factor.
Sign changes and nuisance relabeling preserve the comparison set.

| Rank of equalities | Representatives visited | With a unique solution |
|---:|---:|---:|
| 0 | 1 | 0 |
| 1 | 17 | 0 |
| 2 | 1,123 | 0 |
| 3 | 4,496 | 35 |

The counts at rank two refer to the enumerator's normalized sample
vectors. Different choices of basis can give different sample vectors
for equivalent cases. Only the **840 distinct sets** of comparisons
are used as distinct specifications. At rank three the representative
is a ray and therefore unique up to scale after normalization.
Among the 35 rays with one solution there are six possible program
IDs. Just one ray forces 8444.

Run `python3 -IBu verification/balance_sources.py` from a checkout
with Python 3.12. No floating-point tolerance enters this census.
