# Turning local measurement traces into actual arrays

The [count-only separation](probe-layouts.md) shows how a probe that
cannot be used for storage can still reveal a useful fact. Here the
research question is how to choose such a probe. The search knows
a small **local** signature for each available sensor. A sensor may
be unresponsive after aggregation, even with many nonzero entries
in its signature. A successful prediction can remove a calibration
experiment. We give the physical realization so the signatures do
not stand in for arbitrary labels.

## Shape and information

Use $d$ binary axes followed by two more with coordinates $a,b$.
The unknown marked set $D$ has even size $m$ with $2\le m\le d-2$.
Write $T$ for its complement and $k=d-m$. All grids are anchored
at zero and charge the full volume of each occupied tile. A probe
doubles the binary axes in $A$, uses width one on $a$ and width $v$
on $b$. The six sensor widths are $3,5,7,11,13,17$. Width one on
both final axes is also available. An experiment counts tiles without
allocating them.

Each sensor $v$ has a public vector $z_v$ of $k+1$ signed local
length changes. Add a correction vector
$z_1(i)=-(-1)^i-\sum_v z_v(i)$, where the sum is over the six sensors.
The subscript one denotes a residual group of rows here. An actual
probe of width one samples every group.

## Realizing signed changes

For a trace $z$ reserve $\max(0,\max z)$ positive rows and
$\max(0,-\min z)$ negative rows. Use odd indices $b$ divisible by
its sensor width and none of the other sensor widths. For the
correction group, take odd indices divisible by none of the six.
Within each group take the earliest available indices and assign
positive rows first. These sets are disjoint. Write $R$ for the
largest used index. Let $P$ count positive rows and $\eta_b$
indicate a positive row, with value zero for unused indices.

Let $q$ be the smallest power of two at least $64(R+1)(R+d+2)$.
Take $L=q/2$ and

$$
 V=q+2Rm-L-2R(R+1)-4Rd-P+R+1.
$$

Over each binary support $X$, make row zero have length
$L+[X=\varnothing]$ on the $a$ axis. For $1\le b\le R$ give row $b$
the length $4(R+1-b+d-|X|)+\eta_b$. Rows $R+1,\ldots,V-1$ have
length one. All rows start at zero.

Make changes only if $D\subseteq X$. Set $i=|X|-m$. For each group
with $z(i)>0$, add one cell to each of its first $z(i)$ positive rows.
For $z(i)<0$, remove one cell from each of its first $-z(i)$ negative
rows. These changes respect the lower property. Row lengths decrease
by at least three before changes as $b$ increases within the central
range, and by four when adding a bit to $X$. Two unit changes cannot
reverse either ordering. The two long arms cover the endpoints.

Every changed cell has both $a,b$ odd. A dyadic coarsening on either
payload axis therefore hides every change. At width one the net
change at a modified support is $-(-1)^i$. As in the original
construction, no feasible solution can increase either payload width.
Reset all other widths to one. For $a$, widening pads at least
$V-R-1$ one-cell rows per binary point. For $b$, it pads at least
$L-4(R+d)-2$ cells of the long row. Both exceed the available
slack per binary support, less than $2Rk$. It suffices to consider
widths one or two on the binary axes.

## Exact price and diagnostic response

Put $j=|A|$. At width one the entry count is

$$
 H(A,1)=2^{d-j}(q+2R(j-k))+1-[A=T].
$$

Indeed the base area at $X$ is $q+2Rm-4R|X|+[X=\varnothing]$.
Summing over $X$ disjoint from $A$ and cancelling the changes gives
the formula. With budget $B=q2^d$ only $T$ fits among the $k$-sets.
Every smaller support fits, and none larger fits. The unique optimum
has $q2^m$ entries. Any fixed set of $k-1$ doubled axes gives the
next-best count $(2q-4R)2^m+1$.

For any sensor width $v$, the baseline is the known count obtained
without the signed changes. With $j\le k$, let $n=k-j$. The difference
from the baseline is

$$
 [A\cap D=\varnothing]\sum_{i=0}^n \binom n i z_v(i).
$$

Only rows assigned to $v$ can contribute. If the proposed pool $A$
misses every marked axis, modified supports consist of $D$ together
with any subset of the remaining $n$ free axes. The local length
change is indexed by that subset's size. Otherwise none occur.

The [learned program](cancellation.md) evaluates this sum up to
a positive scale at settings $(1,1)$. It sees the signatures and
the number of free axes. It never sees the hidden set, the count
formula, the final candidate or prices during ranking. The procedure
for bisecting a pool and the features supplied to the program are
human designs. An analytic evaluator can obtain the same answer
without learning.

## Two measurement policies

A direct search picks its most promising sensor for a new pool size.
A zero difference is read as a hit. A cancelled instrument can therefore
send the search down the wrong branch. Verify the inferred layout
once. If it fails, report the price and use the fixed $k-1$ fallback.
There is always a complete answer. A nonzero difference cannot be a
false report of an empty pool. A false hit causes removal of at most
one index per iteration, so the search still reaches $m$ removals.

A calibrated search first buys a reading on a matched reference array
with the same $d,m$ and signatures. Its marks are the first $m$ axes.
For a size $j$ test, double the next $j$ axes of that reference.
The resulting pool is disjoint from its known marks. This is an
additional resource supplied equally to all paid policies. It is not a
known disjoint pool on the hidden target. Try sensors in the proposed order until one responds.
Use it for every pool of the same size in this search. No responses
are retained across tasks. If $j=k$ the ordinary unit sensor already
tests equality with $T$. Pools with more than $k$ axes cannot be
empty of marked items. In either policy the final candidate is charged.

These are measurements under a specified interface. Because the
signature law is known to the experiment designer, a hand-coded exact
method can do without calibration. The paid policy tests the cost
of checking a prediction before committing to it. There is no claim
of a new lower bound on those calibration calls.
