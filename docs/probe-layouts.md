# An experiment that no legal output can replace

A layout can be a bad way to store an array and an excellent way to
measure it. We construct finite lower sets on which testing layouts with
power-of-two sides is equivalent to guessing one hidden subset. Allow
**one side of length three** during measurement and the same task becomes
ordinary noiseless group testing. The final layout still uses only ones
and twos.

This is a statement about a count interface. Someone with the array, its
generating formula or the ability to inspect individual cells has more
information. Probes here return only the number of occupied tiles. They
may exceed the slot budget and never allocate the tiles. The dimensions,
construction and budget are known. The instance is hidden.

[Constructor and pooled search](../algofoundry/probe_layouts.py) ·
[Geometric verification](../verification/probe_layouts.py)

A single vector $w$ of positive integer widths partitions the nonnegative
lattice, with tile labels $(\lfloor x_i/w_i\rfloor)_i$ and tile origins
$(w_i z_i)_i$ for nonnegative integer $z_i$. The grid is anchored at
zero on every axis for both probes and outputs. Translations are
excluded except in the explicit test of this assumption below.
If $H(w)$ labels occur, the bill is $H(w)\prod_i w_i$ slots. This
charges for all padding, including cells beyond the array extents.
A dyadic width is a power of two, including one.

## Result

Fix integers $d,m$ with $m$ even and $2\le m\le d-2$. Let $k=d-m$
and $N=\binom d m$. Choose a power of two $q\ge32d$. The $N$ possible
arrays have $d+2$ axes, the same extents, the same number of occupied
cells and a slot budget $B=q2^d$. A candidate must minimize directory
entries under that budget. Write $D$ for the hidden set of $m$ indices
from the first $d$. The unique optimum doubles exactly its complement
$T$ and has $q2^m$ entries.

* With dyadic probes, the deterministic worst case is **$N-1$ queries**
  followed by a free final guess. With a uniform hidden set, success
  after at most $s$ probes and a guess is at most $\min(1,(s+1)/N)$.
  This includes randomized strategies and prior experience independent
  of the current hidden set. The same bounds hold for any approximation
  factor strictly below $2-3/q+1/(q2^m)$.
* With arbitrary integer probes the exact identification problem is
  equivalent to adaptive noiseless group testing for $m$ marked indices.
  The number of binary answers required is at least $\lceil\log_2 N\rceil$.
  The algorithm below needs at most
  $m\lceil\log_2\lceil d/m\rceil\rceil+2m-1$. It uses only widths
  one, two and three.
* If at most $r$ non-dyadic and $s$ dyadic probes may be interleaved,
  the uniform success probability is at most
  $\min(1,2^r(s+1)/N)$.

For $d=40$ and $m=20$ this separates 137,846,528,819 worst-case
guesses with feedback from at most 59 pooled probes. The information
bound for the latter is 38. The gap is exponential in $d$ for
$m=d/2$ with $d$ divisible by four.

## A concrete array

Coordinates are $(x,a,b)$ where $x$ is a binary vector. Identify $x$
with its set $X$ of one positions. All indices start at zero. Define

$$
 L=q/2,\qquad V=L+3m/2+2-6d,\qquad
 h_D(X)=6d-3|X|+[X=\varnothing]-[D\subseteq X](-1)^{|X|}.
$$

Brackets are zero or one according as the condition fails or holds.
For every $X$ the cross section has $V$ rows. Row zero has length $L$,
row one has length $h_D(X)$ and all other rows have length one.
Every row starts at $a=0$. The row lengths decrease weakly with $b$
because $1<h_D(X)<L$. Adding a bit to $X$ decreases the second length
by at least one, even with the alternating perturbation. Thus the
array is lower in every coordinate.

Let $H$ count occupied tiles. Lower closure means that only tile
origins have to be counted. In the first $d$ coordinates, any width
greater than one forces the origin coordinate to be zero. Write $A$
for these indices, $j=|A|$, and $u,v$ for the last two widths.
Let $H_0$ denote the corresponding count after omitting the last term
of $h_D$.

### What the count can reveal

For $v>1$ no origin visits row one, so $H=H_0$. Changing the last
term of $h_D$ affects precisely one cell in each modified row.
Its $a$ coordinate is odd. Indeed for even $|X|$ one removes the last
cell of an even length, and for odd $|X|$ one adds the next cell to
an odd length. The special empty-set row is never modified.
Thus $H=H_0$ also whenever $u$ is even.

When $u=v=1$ the perturbation contributes

$$
 -\sum_{D\subseteq X\subseteq [d]\setminus A}(-1)^{|X|}
    =-[A=T].
$$

If $A$ meets $D$ the interval is empty. Otherwise the alternating
sum cancels over every free bit until there are none, and $m$ is even.
This proves that **every dyadic query can test only one candidate**.
For this formula and throughout, $[d]$ denotes the set of the first
$d$ axis labels.

What if $u=3$ and $v=1$? Baseline lengths of the modified rows are
multiples of three. Removing one cell does not change the ceiling after
division by three. Adding one increases the ceiling by one. For $j<k$,

$$
 H-H_0=2^{k-j-1}[A\cap D=\varnothing].
$$

Exactly half the choices of the nonempty collection of free bits have
odd weight. Thus one reading tests whether a proposed pool contains
a marked coordinate. For $j=k$ use $u=1$. For $j>k$ intersection is
certain, without measurement. Conversely, for **any** positive $u,v$,
the changed count is zero if $A$ meets $D$. Otherwise its value is
fixed by $j,u,v$ and the public parameters, since among modified rows the
number of extra one bits has multiplicities $\binom{k-j}{i}$.
A single group test therefore simulates the entire integer count oracle.

### A fixed shift removes the lower bound

Alignment is essential even if the available widths do not change.
Allow a measurement grid with a breakpoint at
$s=6d-3m-1$ on axis $a$, repeated at any dyadic period $u>6d+1$.
Put the initial cells below $s$ in the first intersecting tile.
Keep row width $v=1$ and the binary axes aligned as before.
For $X=D$ the baseline length of row one is $s+1$. Removing its
last point leaves length $s$, so one fewer tile is counted.
For all other modified rows both lengths are at most $s$.
The other rows do not change. Grouping the binary axes still
samples their least corners by lower closure. The price difference
is therefore $-[A\cap D=\varnothing]$. This **one fixed shift**
implements every pool test while keeping the output grid aligned.

A small witness suggested in review uses $d=4,m=2$, one doubled
binary axis and starts at $1$ modulo $4$ on axis $a$. When that pool
misses $D$, the changed rows lose cell 17 and gain cell 15.
Only the first changes a tile count. The measurement distinguishes
three hidden sets from the other three.

### Why identification is necessary

At $u=v=1$, summing the baseline lengths by Hamming weight gives

$$
 H(A,1,1)=2^{d-j}\big(q+3(j-k)/2\big)+1-[A=T].
$$

In particular $|S|=B-3k2^{d-1}+1$. No feasible layout can have $u>1$.
For every original $x$ each of the $V-2$ one-cell rows then spends at
least one extra slot. For $v>1$ the unused cells above the tail of row
zero cost at least $L-6d-1$ extra slots per $x$. Each lower bound
exceeds $3k/2$ per $x$ by $q\ge32d$. Resetting all other widths to
one cannot increase allocated slots, so these exclusions apply to
all layouts. Widths above two on binary axes can be reduced to two
without changing $H$.

At $j=k$ only $A=T$ fits, exactly. All larger $j$ fail. At $j<k$ all
unit-or-double choices fit, and their counts strictly decrease with $j$
by the displayed formula. The next best feasible count is
$(2q-3)2^m+1$. A larger width on a binary axis of the optimum strictly
increases its already tight bill. The optimum is therefore unique even
if arbitrary positive integer output sides are permitted.

### Cost of learning the hidden set

On the path where all proposed single guesses miss, each dyadic
measurement eliminates at most one candidate. This proves both the
deterministic lower bound and the uniform bound including the final
guess, by first fixing any random tape. Trying distinct candidates
attains both. A binary non-dyadic answer can at most double the number
of candidates that a strategy can identify. More formally, induct on
the remaining budgets. A dyadic root can succeed on at most
$1+2^r s\le2^r(s+1)$ candidates. A non-dyadic root can succeed on at
most $2\cdot2^{r-1}(s+1)$. With no queries just one guess remains.
Average this deterministic bound over any random tape.

For the upper bound with pooled probes, form at most $m$ disjoint
pools of size at most $\lceil d/m\rceil$. Test each for intersection.
On a hit, bisect a known positive pool, testing one half and retaining
a positive half until one marked index is known. Remove it from the
original pool and retest the remainder as needed. Stop as soon as $m$
indices are found. There are at most $m$ initial tests, $m-1$ retests
and at most $\lceil\log_2\lceil d/m\rceil\rceil$ bisections per marked
item. The numerical group-testing bounds are classical. The specific
step here is the reduction between two physical measurement languages.
See [Aldridge, Johnson and Scarlett](https://arxiv.org/abs/1902.06002).

## How brittle is the example?

An extra $2^k$ slots makes every size-$k$ guess feasible, within one
entry of the optimum. This relative slack is only $1/(q2^m)$.
With that augmented budget, the original near-factor-two lower bound
against other choices disappears. The problem deliberately magnifies
a small price difference at a hard feasibility threshold.

There is a constraint on **any** isolated discrepancy. Consider two
finite lower sets and $d$ designated axes. Let $H(A)$ use width two on
$A$ and one elsewhere, including all undesignated axes. Suppose these
tables differ by an integer $\delta>0$ just at one nonempty $T$ of size
$k$, with the second table larger there. Write $m=d-k$. Then their
common cell count and the larger of the two disputed entries obey

$$
 |S|\ge\delta\left(2^{d-1}(k+2)-2^{k-1}\right),\qquad
 H_{\rm large}(T)\ge \delta\,2^m(k+1).
$$

Both bounds are sharp simultaneously for this table of binary queries.
This sharpness statement concerns the two tables. It does not require
a common power-of-two budget or agreement on additional probe types.

**Proof.** Let $f(X),g(X)$ count points whose odd designated coordinates
are precisely $X$. Each is nonincreasing under inclusion. Subtracting
one on an odd coordinate injects that parity class into the class
with this bit removed. The binary price sums these counts over
$X\subseteq [d]\setminus A$. Inverting this subset sum by inclusion
and exclusion gives

$$
 g(X)-f(X)=\delta [D\subseteq X](-1)^{|X\cap T|},
 \qquad D=[d]\setminus T.
$$

At a support containing $D$, the larger value is at least
$\delta(k-|X\cap T|+1)$. Start at the full support, where the larger
is at least $\delta$. Each step removing a bit of $T$ reverses which
table is larger. Its smaller value must cover the previous larger one
by monotonicity. At a support missing any part of $D$, both values
are equal and must cover the larger value at $X\cup D$. Summing over
$X$ subtracts $\delta$ at exactly $2^{k-1}$ supports for each table.
Summing over $X\subseteq D$ proves the second bound.

Take equality pointwise in this argument. The resulting nonnegative
integer tables decrease under inclusion. Realize each as heights over
a binary cube, using one further unit-spaced coordinate. This proves
sharpness. In particular the relative difference at an isolated price
cannot exceed $1/(2^m(k+1))$ of the larger value.

## Scope

The experiment is idealized. Reading an array to compute a probe may
be expensive. Cost here counts answers, including failed probes, with
no claim about bandwidth. The construction was deduced while analyzing
the search language. The learned reduction is evaluated separately.
The binary counting argument is an instance of subset inversion.
Work on [adaptive sparse Möbius transforms](https://arxiv.org/abs/2602.06246)
also studies query access to coefficients on a Boolean lattice. We do
not claim a new group-testing or subset-inversion algorithm.
