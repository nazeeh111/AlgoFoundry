# How much memory does optimal Rice parameter selection need?

Consider 64 unsigned 16-bit integers, arriving once. Choose the Rice
parameter with the least payload length. Break ties in favor of the
smaller parameter. The optimal worst-case retained state is **22 bits**.
The same 22 bits suffice to return both the parameter and its exact
payload length.

| Requested output | Maximum distinguishable prefixes | First position attaining it | Bits |
|---|---:|---:|---:|
| Parameter | 3,660,362 | 32 | 22 |
| Parameter and length | 3,988,872 | 32 | 22 |

Here a distinguishable prefix means a class of prefixes at the same
position that can be told apart by some common continuation. The
position, final block length, symbol width and algorithm are public.
We count information retained **between** arrivals. Program tables,
temporary calculation space, the current input and output are separate.
The profile reports the maximum over $0\le t<n$. It lists the terminal
count separately because the last transition may emit the answer
directly. For $n=b=2$, the joint counts are 1, 4 and 7. Two bits
suffice to retain the first symbol even though the last transition
has seven possible outputs. For $n=1$ no state need be retained.
An encoder still needs the residuals to emit their bits. This theorem
concerns parameter selection. A table of nearly four million rows
is unnecessary.

[Counter and ranker](../algofoundry/rice_summary.py) ·
[Independent calculation](../verification/rice_states.py) ·
[Native ranker](../src/rice_rank.hpp) ·
[One-word alternatives](../src/rice.hpp) ·
[Lean development](../formal/Rice.lean)

## From prices to observable distinctions

For $n$ unsigned $b$-bit integers $x$, let $Q_j(x)=\sum_i\lfloor
x_i/2^j\rfloor$. The Rice payload length is $L_j=n(1+j)+Q_j$.
The length difference is

$$
 L_{j+1}-L_j=n-R_j,\qquad R_j=Q_j-Q_{j+1}
     =\sum_i\left\lfloor\frac{x_i+2^j}{2^{j+1}}\right\rfloor .
$$

For a single letter the summand is half its shifted quotient rounded
up. Thus $R_j$ decreases weakly with $j$. The least optimum $K$ is the
first $j$ with $R_j\le n$. In particular $K\le b-1$. This convexity
and the fact that a known mean restricts the optimum to at most three
candidates were established by [Kiely (2004)](https://tda.jpl.nasa.gov/progress_report/42-159/159E.pdf).
Our question concerns the state needed before the mean is known.

Fix the prefix length $t$. On a suffix of $n-t$ letters, the possible
increments to $R_j$ are **all integers** from 0 through
$M_j=(n-t)2^{b-j-1}$. Indeed a single letter contributes zero or any
integer $v$ from 1 through $2^{b-j-1}$ by taking $x=(2v-1)2^j$.
Split the desired increment over the remaining letters. Different
coordinates need not be controllable simultaneously.

For $0\le j<b-1$ retain the clipped prefix values

$$
 s_j=\min\left(n+1,\ \max\left(n-M_j,R_j\right)\right).
$$

**Proposition 1.** Two prefixes produce the same $K$ on every common
suffix if and only if all $s_j$ agree. For the joint output $(K,L_K)$
they must also agree on $Q_l$, where $l$ is the optimal shift with
zero padding.

*Proof.* Equal clipped values give the same truth value for every
comparison $R_j+u>n$ with $0\le u\le M_j$. For unequal clipped values at
$j$, use $u=n+1-\max(s_j,s'_j)$. It is attainable and flips exactly
one of the two decisions $K>j$. Hence different states really must
be distinguished, including by an implementation with arbitrary
internal operations.

Zero padding makes $Q_l$ observable in the joint answer. Put
$B_j=n-M_j$ and let $h$ be the optimal shift with maximal padding.
Then $l$ is the first $j$ with prefix $R_j\le n$ and $h$ the first
with $R_j\le B_j$. Both exist at or before $b-1$. On $l\le j<h$,
$B_j<R_j\le n$, so $s_j=R_j$. Starting from $Q_l$, successively
subtract these differences to recover every $Q_j$ through $Q_h$.
The eventual optimum is in $[l,h]$. Adding the suffix quotient at
that index therefore recovers its true cost. $\square$

The proof gives a merge operation. A summary consists of
$(l,h,Q_l,\ldots,Q_h)$. Intersect the live intervals of two disjoint
blocks for the same announced $n$. The final shift belongs to both
intervals for every common completion. Add the quotient totals on
the intersection, then trim its ends using the new zero and maximal
completions. A prefix with the same clipped differences may use
another representative of its equivalence class in index-only mode.
All results remain equivalent under common extensions. This makes
the operation associative on classes. The equivalence argument is
a finite-layer application of standard automaton minimization.

## Counting without enumerating the alphabet

Let $c_j$ be the number of set bits in column $j$ of a prefix.
For any choice $0\le c_j\le t$ independently, set each bit in the
first $c_j$ letters. This realizes all columns simultaneously. The
identity $Q_j=2Q_{j+1}+c_j$ reduces reachability to intervals.

**Proposition 2.** The following rules generate the joint states
exactly once.

1. Choose the top $h$ with $B_h\ge0$. If $h=b-1$, start with
   $0\le Q_h\le t$. Otherwise start with $0\le Q_h\le2B_h$.
2. At level $j>0$ with value $q=Q_j$, descend to $Q_{j-1}=u$ in

$$
 \max(2q,q+B_{j-1}+1)\ \le u\le\ \min(2q+t,q+n).
$$

3. Stop at $j=0$, or at any $j>0$ with $q>n-t$.

*Proof.* At the top, $Q_h\le2R_h\le2B_h$. When another column is
available, use $c_h=Q_h\bmod 2$ and $c_{h+1}=\lfloor Q_h/2\rfloor$,
with higher columns zero. Both counts are at most $t$ because
$B_h\le t$ and the only case $t=0$ permits $Q_h=0$.
This attains $R_h=\lceil Q_h/2\rceil$. The interior interval
expresses $0\le u-2q\le t$ and $B_{j-1}<u-q\le n$.
To stop above zero, some $c_{j-1}\le t$ must make $q+c_{j-1}>n$.
This is exactly the last rule. Choose that column and set all
remaining lower columns to zero. The monotonicity conditions give the
specified endpoints. Conversely each joint state must satisfy every
one of these conditions. $\square$

For the index alone, two paths with the same endpoints are equivalent
exactly when their quotient lists differ by an additive constant.
Subtract one from every $Q$ to try the next lower representative.
This increases every interior $c_j$ by one. The candidate is feasible
unless $Q_h=0$, an interior column is already full, or the bottom
above zero is tight at $Q_l=n+1-t$. Thus count just those paths
meeting at least one of the three conditions. Repeated subtraction
gives the unique lowest member. The same operation can subtract the
whole available slack at once.

**Dynamic program.** At each position $j$ count the ways to finish
from $q=0,\ldots,2n$. A free path can stop if rule 3 holds. A path
still needing a tight constraint can stop only at a tight bottom.
Sum child counts over the interval in rule 2. The last child
$u=2q+t$, when present, changes a path needing a tight constraint
into a free one. Start every joint path free. Start an index path free
only at $Q_h=0$. Prefix sums make each child sum constant work.
Each layer $t$ needs $O(nb)$ arithmetic operations and $O(n)$
integer cells. Retaining all rows for ranking uses $O(nb)$ cells.
These are arithmetic counts. The integer widths depend on the answer.

Order the possible beginnings by $h$ and then $Q_h$, stop before
continuing, and order children by increasing $u$. Summing counts of
earlier alternatives ranks a state. Subtracting the same counts
unranks it. An ID passes between updates. The position-specific tables
are reusable. This proves the upper bound matching the distinguishable
prefix lower bound, with the ceiling of the base-two logarithm for
fixed-width memory. The independent counter instead propagates
intervals of possible quotient totals for words of clipped differences.

## Increasing alphabet width

Write $W_t(b)$ for either count at fixed $n$. Put $m=\lfloor\log_2
n\rfloor+1$. For $t<n$ and $b\ge 2m+1$, increasing the symbol width
by one adds **the same number of states** to both counters. The
increment is

$$
 S_t=\#\left\{(c_i)_{i\ge0}:\
 0\le c_i\le t,\quad
 n-t<\sum_{i\ge0}2^ic_i,\quad
 c_0+\sum_{i\ge1}2^{i-1}c_i\le n\right\}.
$$

The counts are integral and have finite support. At $t=n$ the index
count is $b$ and the joint count is $(2b-1)n+1$, directly from the
stopping rule.

*Proof.* Let $H$ be the first possible top, the least $j$ with
$B_j\ge0$. It is at least $b-m\ge m+1$ and rises by one with $b$.
Once a path reaches a positive quotient, at most $m$ further
descents are possible, since the quotient doubles and cannot exceed
$2n$. For paths starting above $H$, even a zero start must become
positive on the first descent. Those paths, and paths starting
positive at $H$, are transported bijectively by shifting every
index up by one. None can reach zero as a shift. Tight constraints
are preserved.

For a zero start at $H$, insert a new top zero and leave all other
indices unchanged. Below the old top all $B_j$ are negative, so the
effective transition intervals do not change. This accounts precisely
for the new zero starts with $Q_H=0$. The additional paths have a zero
at $H+1$ and a positive value at $H$. They must stop at $l>0$.
Read the bit counts beginning at their bottom as $c_0,c_1,\ldots$.
The conditions in the formula are exactly the stopping rule and
$R_l\le n$. All other comparisons follow by monotonicity and the
negative thresholds. Conversely every such vector has a unique
placement, with its highest nonzero digit at $H$. The inequality
$\sum_i2^ic_i\le2n$ ensures enough room. The zero start already
selects the lowest representative, so both counters gain the same
paths. $\square$

The digits give a restricted binary partition recurrence. Let $p_t(r)$
count expansions of $r$ in powers of two with each multiplicity at
most $t$. Then $p_t(0)=1$ and for $r>0$, sum $p_t(u)$ over
$\max(0,\lceil(r-t)/2\rceil)\le u\le\lfloor r/2\rfloor$.
Split off the low digit in the last inequality defining $S_t$ and
subtract the expansions with total at most $n-t$. Prefix sums
evaluate this for every $r\le n$ in $O(n)$ operations. Consequently
a count at symbol width $b$ takes $O(n\min(b,\log(n+1)))$ arithmetic
operations, including arbitrarily wide symbols.

For $n\ge3$, even including the output layer the eventual peak is
at $t=n-1$ for both outputs.
Indeed $S_t$ increases strictly with $t$ until then. The ordinary
binary expansion of $n-t$ enters at $t+1$. At $n-1$ the increment is

$$
 S_{n-1}=\sum_{r=0}^{n}(n-r+1)p(r)-4,
$$

where $p(r)$ counts unrestricted binary partitions. The two forbidden
multiplicities of $n$ and the two expansions of 0 and 1 explain the
subtraction. This exceeds the final layer's slope $2n$ for $n\ge3$,
already by $p(r)\ge1$ and $p(2)=2$. Finite intercept differences
cannot prevent the largest slope from eventually winning.
Binary partitions themselves are classical. See [de Bruijn's work
on Mahler's partition problem](https://pure.tue.nl/ws/files/4342300/597482.pdf).

## Reproduce

Run `python3 -m algofoundry.rice_summary 64 16`. To check a saved
JSON report, use `python3 -I verification/rice_states.py --tiny report.json`.
The tiny check evaluates every continuation multiset and every
prefix multiset for the small shapes. Permutations have identical
prices. The native implementations include a direct reference, an
enumerative ID, four paired fields and bytewise addition of marginal
costs. The Python and C++ public readouts both give $(K,L_K)$, for example
$(1,3)$ on the one-symbol block containing 3. The ID uses a public table of 545,220 bytes on the tested ABI.
This space is separate from the 22 retained bits per active stream.

This result emerged from analysis while designing a transfer test.
The learned controller did not prove the propositions. The count by
itself gives no evidence of a faster encoder, a compression ratio
advantage or transfer of learned weights.
