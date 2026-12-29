# What changes when a fourth signal arrives?

With [three events](routed.md), a score of each channel by itself
suffices whenever any decoder works. With four, even an arbitrary
local score can fail. For additive signals, the sum of all channels
supplies enough context for **any number of events**. If each event
has one magnitude and either sign, a single table of subset sums
suffices. A second possible half of zero matters at even periods.

[Decoder](../algofoundry/routed_sum.py) ·
[Direct enumeration](../verification/routed_sum.py) ·
[Counterexamples](../tests/test_routed_sum.py)

```python
from algofoundry.routed_sum import signed

decoder = signed([10, 1, 5, 8])
assert decoder.select([1, 5, 0]) == 0
assert decoder.select([1, 5, 8]) == 1
```

The first history puts $10-1-8$ at the first channel and 5 at the
second. In the next history the first receives 1 and the second
receives $10-5$. The opposite required orderings of 1 and 5 rule out
a strict score of each local value. The tests below prove that the
marked channel can always be recovered for these four magnitudes.

## Collapse the rest of the array

Each event chooses one channel and one amplitude from its nonempty
finite set. Every choice is possible independently. There are at
least two channels. Add the amplitudes received at each, either
over the integers or modulo an integer $m\ge2$. Event zero is marked.
The other events are called nuisances.

Let $D$ contain the possible pairs of readings on two channels with
the marked event on the first. Begin with $(h,0)$ for every marked
amplitude $h$. For each nuisance add its possible amplitudes to either
coordinate, retaining every distinct result. The compiler `folded`
returns a decoder exactly when $D$ is disjoint from its transpose.

**Proof.** A common pair gives two legal histories with identical
readings and different answers. Add zero channels to obtain any
larger array. Conversely let $q$ be the sum of the array. For each
reading $x$, the pair $(x,q-x)$ belongs to $D$ if its channel is
marked, and to the transpose otherwise. Merging the other channels
produces a legal two-channel history. Thus disjointness suffices.

The table needs at most $m^2$ entries modulo $m$. The work of one
update after reading the event is proportional to the current pair
count times the number of distinct residues, assuming constant-time
set operations. The implementation reduces the amplitudes as it reads them.
These bounds count group operations and entries, excluding the input.

## One table when only the signs vary

Write $\pm t$ for the marked amplitudes and $\pm b_i$ for those
of nuisance $i$. Let $B=\sum_i b_i$ and let $A$ be the set of all
subset sums of the nuisance magnitudes, including zero. Put
$K=A-A$. This is the set of sums obtained by giving each nuisance
a coefficient in $\{-1,0,1\}$.

**Criterion.** The problem is ambiguous exactly when some $r$
satisfies all three conditions
$$
2r=0,\qquad r\in K,\qquad t-r\in K.
$$

Over integers or at odd periods the only candidate is zero. The
example above is solvable since 10 cannot be formed with 1, 5 and
8 using those coefficients. Modulo ten consider instead $t=2$ and
nuisances 1 and 4. Here $2\notin K$ but $5=1+4$ and $2-5=1-4$
belong to $K$. The readings $(1,6)$ can be $(2-1,-4)$ or $(1,2+4)$.

**Proof.** The differences of two possible contributions of one
nuisance on two channels are precisely $(u+v,u-v)$ with
$u,v\in\{-b_i,0,b_i\}$ chosen independently. On the same channel
the difference is zero or a signed double. On distinct channels
each coordinate can have either sign. This gives all nine choices,
which may coincide after reduction.
Adding the differences gives the same description with $u,v\in K$.
After swapping the marked location, ambiguity requires a difference
$(\sigma t,-\tau t)$ for signs $\sigma,\tau$. Negating if needed,
take $\sigma=1$. Either $2u=0$ or $2v=0$, so one gives the required
$r$ and the other gives $t-r$. Conversely $u=r,v=t-r$ gives
$(t,-t)$ and thus a collision. This argument never divides by two.

**Execution.** The possible pairs in $D$ are exactly
$$
 (h+B-k-l,\;l-k),\qquad h\in\{t,-t\},\qquad k,l\in A.
$$
For each nuisance independently, excluding its magnitude from both
sums puts $+b_i$ on the left. Including it in both puts $-b_i$
there. Including it in just one gives either sign on the right.
The same description holds when different subsets give equal sums.

Given a total $q$, solve $2k=h+B-q$ for each $h$. Keep all solutions
in $A$. There are at most four across the two signs, even if $m$
is even. A reading $x$ wins precisely when $k+q-x$ also belongs to
$A$ for some retained $k$. The criterion at compilation guarantees
exactly one winner on legal inputs. Illegal arrays can pass unnoticed.
Both halves can matter. For magnitudes $(1,2,4)$ modulo 12 the
readings $(5,2,0)$ and $(11,8,0)$ both have total seven. Identifying
their first channel requires $k=0$ and $k=6$, respectively.

With $s=|A|$, `signed` builds $A$ using $O(s)$ entries and $O(ns)$
expected set operations for $n$ events. Testing $v\in K$ needs just
one scan for $a,a+v\in A$. Thus no difference table is stored.
Modulo $m$, $s\le m$. Over the integers $s$ can grow exponentially.
The implementation buffers a stream of readings. Given an indexable
sequence it needs only constant extra state to validate, sum and scan
its channels. Arithmetic on large integers can cost more than one
machine operation.

## When the size difference is quadratic

At an odd period, the map $(x,y)\mapsto(x+y,x-y)$ is invertible.
For a fixed sign $h$ it sends the pair set to the Cartesian square
of $h+B-2A$, of size $s^2$. For solvable instances the two signs
give disjoint sets of totals, since an overlap would give $t\in K$.
Thus the explicit pair table has exactly $2s^2$ entries.

For each positive integer $s$, take modulus $2s+1$, target $s$
and $s-1$ unit nuisances. Then $A=\{0,\ldots,s-1\}$ and
$s\notin K$. The pair table reaches $2s^2$ entries while the sum
table holds $s$. At 64 events this gives 8,192 versus 64.
This compares two particular representations. It gives no space
lower bound for every decoder.

```sh
sh tools/check-routed-sum.sh
```

The oracle forms complete observations directly from the routing
and amplitudes. It generates 150,360 histories with fixed magnitudes
and 204,204 with other amplitude sets, then evaluates each at several
periods including ordinary integer addition. Of 1,696 signed cases
(1,504,800 history and period combinations), 1,307 are ambiguous.
Of 480 other cases (816,816 combinations), 461 are ambiguous.
Both methods agree with the oracle on their domains.
These analytic extensions use the additive structure. The original
three-event theorem permits arbitrary symbols, and the learned
weights did not derive the extensions.
