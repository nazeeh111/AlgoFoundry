# How costly is the best next doubling?

Suppose the occupied cells of a two-dimensional array form a staircase.
Moving left or down from an occupied cell always leads to another
occupied cell until the axis is reached. Group the cells into identical,
aligned rectangles. An occupied rectangle uses one dictionary entry and
allocates every slot in the rectangle, including padding. How small can
the dictionary be under a hard slot limit?

Even an exact choice of the better next doubling can be very costly.
At **32,768 slots** a staircase can require **16,384** entries for
greedy and **256** for the best layout. A slight change makes the bad
first choice unique and leaves the greedy count at **16,382**. In
two dimensions we can find the optimum with only a linear number of
tests in the bit budget.

[Read the paper](../paper/tiles/tiles.pdf) ·
[Source and offline checks](../paper/tiles/) ·
[Exact search](../algofoundry/dyadic_tiles.py) ·
[Independent enumeration](../verification/dyadic_tiles.cpp) ·
[Tests](../tests/test_dyadic_tiles.py)

## Model

Let $S$ be a finite nonempty set of pairs of nonnegative integers.
For nonnegative integer exponents $a,b$ set the tile dimensions to
$u=2^a,v=2^b$. Replace each $(x,y)$ by
$(\lfloor x/u\rfloor,\lfloor y/v\rfloor)$. Let $H(u,v)$ be the
number of distinct pairs left. The slot count is $uvH(u,v)$.
The capacity $B$ is a power of two at least $|S|$.
Write $J$ for the minimum feasible $H$.

Start at $(1,1)$. At each step consider doubling the width or
height. Choose the smaller resulting $H$ if it fits, allowing any
tie, and stop only when neither fits. Since the two new tile areas
are equal, this also chooses the smaller slot count. Continue even
if the number of entries stays constant. Write $G$ for the final
count. Call a run strict if each executed step has a unique better
choice. Comparisons in these definitions are exact.

**Theorem.** For a lower set, meaning that $(x,y)\in S$ implies
$[0,x]\times[0,y]\cap\mathbb Z^2\subseteq S$, one has

$$
 \frac{G}{J}\le\max\{1,\sqrt{B/8}\}.
$$

More precisely, for $B\ge32$ write $B=2D^2$ or $B=4D^2$ with
$D$ a power of two. The first form applies to an odd number of bits,
the second to an even number. The exact largest ratios are

| Input class | Allow ties | Require a strict run |
|---|---:|---:|
| Lower set, $B=2D^2$ | $D/2$ | $D/2-1/D$ |
| Lower set, $B=4D^2$ | $D/2$ | $D/2-1/(4D)$ |
| Arbitrary set, either form | $B/2$ | $(B/2-1)/4$ |

The last row holds also at $B=16$. The lower-set bound allows an
arbitrary rule for breaking ties. Attaining the largest ratio may
require a particular tie choice. Strict examples force the decision.

The ratio concerns **one entry per occupied tile**. It need not
predict total storage, running time, cache behavior or performance
against an unrestricted encoding of a staircase. In particular a
short description of the boundary may already describe all the cells.

## First departure from an optimum

On doubling a tile dimension, two old cells of the coarse array
can merge into one. Thus $H$ cannot increase. Each occupied old tile
is contained in its occupied parent, so the allocated slot count
cannot decrease. These facts hold even for arrays with holes.

Assume $G>J$ and fix any optimal layout. Initially each greedy dimension
divides the corresponding optimal dimension. If this still holds when
greedy stops, either it has reached the optimum or a further doubling
toward that optimum is feasible. Thus there is a first step which
would leave this range. Interchange axes so that step doubles the width.

At its parent $(u,v)$, the optimal width already equals $u$. The optimal
height is $Mv$ for a power of two $M\ge2$. Work in units of this
parent tile. The current coarse array is $T$, with size $A$ and
normalized capacity $K=B/(uv)$. Its optimal descendant in question
groups $M$ vertical cells per tile. Set $L=K/M$, so $J\le L$ and
$L$ is a power of two. Let $t\ge1$ count the remaining greedy
doublings including this departure. Feasibility gives
$2^tG\le K$.

## Rows and columns of odd size

For a lower set each nonempty row consists of an initial interval.
Doubling width therefore adds exactly one slot per odd row. Similarly,
doubling height adds one slot per odd column.

Let $z_1\ge\cdots\ge z_w>0$ be the heights of the $w$ columns of
$T$, numbered from one. Let $g,h$ be the numbers of odd rows and
odd columns. Greedy chose width, so $g\le h$. Let $h'$ be the number
of odd columns after this width doubling. It keeps the heights
$z_1,z_3,\ldots$ and discards the even positions. Thus $h-h'$ is the
number of odd heights at even positions. Put $c=\lceil w/2\rceil$.

Now round each column up to the next multiple of $M$, allowing equality.
Write $Z_i=M\lceil z_i/M\rceil$, $e_i=Z_i-z_i$ and $E=\sum_i e_i=MJ-A$.
Let $o$ be the number of odd rows in the **optimal coarse array**, whose
column heights are $Z_i/M$. The alternating sum of column heights counts
odd rows because a row of length $k$ contributes one if $k$ is odd
and zero otherwise. Applying this twice gives the key identity

$$
 E+g=Mo+2\sum_{i\ {\rm even}}e_i
      \ \ge\ Mo+2(h-h').
$$

The inequality uses that $M$ is even. Every odd height at an even
position must absorb at least one slot of padding.

## The upper bound

Write $q=L-J$. A further width doubling at the optimum would cost
$J+o$ slots measured in units of the optimal tile. If this fits and
$o<J$, the number of entries drops to $(J+o)/2<J$, contradicting
optimality. When $o=J$ the optimal array has width one. This case
cannot arise at the departure. The parent would also have width one,
and doubling height would strictly improve on doubling width whenever
the parent has more than one cell. With just one cell $G>J$ is
impossible. We conclude $o>q$.

Since $w\ge2$, $L$ is even. The parity of $o$ is the parity of $J$
by summing the row lengths. It also equals the parity of $q$.
Consequently $o\ge q+2$. The first row already uses $w$ cells.
Each remaining odd row needs at least one cell, hence
$J\ge w+o-1$. This yields $2c\le L-2q$.

Let $s=K-A=E+qM$ denote the initial slack. Greedy spends $g$ at
departure. After that the width in coarse coordinates is at most
$c$. A height doubling at step $j$ costs at most $2^j c$ more slots
in parent units. Each later greedy choice costs at most that amount.
At the end a height doubling is unaffordable. Including this last
failed test gives the strict inequality

$$
 s < g + (2^{t+1}-2)c.
$$

Combine this inequality with the alternating sum identity and
$g\le h$. Since $h'\le c$, we obtain

$$
 (q+o)M \le s+g-2(h-h')
 < 2h'+(2^{t+1}-2)c \le 2^{t+1}c.
$$

It follows that $(q+1)M < 2^{t-1}(L-2q)$. When $q\ge1$ divide by
at least two. When $q=0$ use that both sides are powers of two and
the inequality is strict. In both cases

$$
 M\le 2^{t-2}(L-2q),\qquad
 K=ML\le 2^{t-2}(J^2-q^2)\le 2^{t-2}J^2.
$$

Finally,

$$
 \frac{G}{J\sqrt B}
 \le \frac{\sqrt K}{2^t J}
 \le 2^{-(t+2)/2}
 \le \frac1{\sqrt 8}.
$$

## Exact dependence on the bit budget

An extra useful inequality is $G\le MJ/2$. In fact the first
vertical doubling toward the optimum gives at most $MJ/2$ entries,
since every final vertical tile contains $M/2$ of those tiles.
The greedy step does at least as well. The inequality is strict
when the departure is strict. From the upper bound we also have

$$
 M^2\le 2^{t-2}K,\qquad G/J\le\sqrt K\,2^{-(t+2)/2}.
$$

**Odd number of bits.** Let $B=2D^2$. If $t\ge2$ or the departure
is away from the root, then $G/J\le\sqrt B/4<D/2-1/D$, since
$D\ge4$. Otherwise $K=B$, $t=1$, and $M\le D$. If $M<D$ then
$M\le D/2$, which suffices. For $M=D$, $L=2D$ and the inequality
$(q+1)M<L-2q$ forces $q=0$. Hence $J=2D$.

For a strict step $h-g\ge2$ because both counts have the parity of
$A$. We have $E\ge h$ and $E-h$ even. If $E-g=2$, every odd-height column
has deficit one and every even-height column has deficit zero.
Shortening the vertically rounded columns by at most one can change
only the last row in each block of $D$ rows. Hence
$g\ge o(D-1)\ge2D-2$. This implies $h\ge2D$, impossible since
$w\le L-2q-1=2D-1$. Therefore $E-g\ge4$. The horizontal
doubling leaves $G=(MJ-E+g)/2\le D^2-2$, as required.

**Even number of bits.** Let $B=4D^2$. If $M\le D$, then
$G/J\le D/2$. For a strict departure and $M=D$ the inequality
improves to $G/J\le D/2-1/J\le D/2-1/(4D)$ by integrality.
If $M<D$ the stronger $G/J\le D/4$ holds.

Suppose $M>D$. Then $M\ge2D$, so $t\ge2$. If $t\ge3$ or $K<B$
the general bound gives $G/J\le D/(2\sqrt2)$, which suffices.
Otherwise $t=2$, $K=B$, $M=L=2D$. Substituting in
$ML\le L(L-2q)$ forces $q=0$. Feasibility alone gives
$G\le D^2$. At a strict departure, the identity for $E+g$ yields

$$
 E-g\ge 2M+2(h-h')-2g\ge 2M+4-2h'\ge M+4,
$$

since $h'\le c\le L/2$. The first step thus leaves at least $M+4$
slots unused. The second spends at most $2h'\le M$, so
$G\le D^2-1$ and $G/J\le D/2-1/(2D)$. This proves the upper
estimates in both rows of the table.

**Small budgets.** For $B\le8$ the square-root bound implies
optimality. For $B=16$ a departure with $t\ge2$ or $K<B$ gives
$G/J\le1$. Otherwise $M^2\le8$ implies $M\le2$, so $G\le J$
again. All lower-set runs are optimal for these budgets.

## Matching staircases

In either construction put $e=0$ to allow a tie or $e=1$ to force
the worse direction. The following lists give column heights in order.

* For $B=2D^2$ take one column of height $2D-1$, then $2D-3$
  columns of height $D-1$, then one column of height $D-1-2e$.
* For $B=4D^2$ take one column of height $2D-e$, then $2D-2$
  columns of height $D$, then $2D$ columns of height $D-1$.

| Tile dimensions | Padded slots for $B=2D^2$ | Padded slots for $B=4D^2$ |
|---|---:|---:|
| $1$ by $1$ | $B-2D+1-2e$ | $B-2D-e$ |
| $2$ by $1$ | $B-4e$ | $B-2e$ |
| $1$ by $2$ | $B-2e$ | $B$ |
| $4$ by $1$ | $B+2D$ | $B+2D-4e$ |
| $2$ by $2$ | $B+2D-4e$ | $B+2D$ |
| $1$ by $D$ | $B$ | $B$ |
| $1$ by $2D$ | $2D(2D-1)$ | $2D(4D-1)$ |

These entries follow by rounding the row or column intervals.
Greedy can choose width in the tie version and must choose it
in the strict version. Neither subsequent doubling fits.
Monotonicity excludes every other feasible tile of width greater
than one. At width one, height $D$ gives $J=B/D$ and a greater
height is impossible. Reading $G$ from the second row gives
exactly the four claimed lower-set ratios.

## What if the input has holes?

If greedy departs from an optimum it has performed at least one
doubling, so $G\le B/2$. For equality of the ratio, place one point
in column zero at each even height from zero through $B-2$. At the
initial tie choose width. That fills the capacity. Both next choices
would exceed it. Height $B$ at width one takes a single entry.

For a strict departure, a height doubling was feasible, and width
gave strictly fewer entries. Thus $G\le B/2-1$. At least one pair
of horizontal siblings merged on this width doubling. Those same
two parent columns are still horizontal siblings on the optimal
grid, where only the height was changed. Doubling the width there
would leave at most $J-1$ entries. If $J\le3$, then
$2(J-1)\le 2^{\lceil\log_2 J\rceil}\le L$, so this would fit and
improve the optimum. Thus $J\ge4$.

For sharpness put $M=B/4\ge4$. Fill columns zero and one at heights
$0,\ldots,M-2$, and columns two and four at the even heights in this
range. Doubling the width gives $2M-1$ entries versus $2M$ for
height. From that choice, width four would cost $6M-4$ slots and
a two-by-two tile would cost $6M$. At width one, height $M$ gives
four entries. Greater heights are infeasible. This attains
$(B/2-1)/4$.

## An exact search with at most $2\log_2 B+1$ probes

Start at $a=0$ and $b=\log_2 B$. If the layout fits, retain it if
better and advance $a$ by one. Otherwise decrease $b$ by one. Stop
when an exponent is negative or exceeds $\log_2 B$.

The largest feasible $b$ cannot increase with $a$. At fixed $a$
that largest $b$ minimizes $H$. These two monotonicities prove the
search and the probe count. This is the standard staircase search
of a monotone matrix, applied here to a particular memory constraint.
It works also on arrays with holes.

If a run of equal-height columns spans the half-open interval
$[l,r)$ with height $z$, it contributes exactly

$$
 (\lceil r/u\rceil-\lceil l/u\rceil)\lceil z/v\rceil
$$

occupied tiles. Each tile column samples the height of its leftmost
cell. For a lower set that cell is tallest in its tile column. With
$m$ height runs a probe takes $O(m)$ integer operations. The entire
algorithm takes $O(m(1+\log B))$ operations and constant working
storage beyond the input. This counts operations on numbers with
$O(1+\log B)$ bits.

## Check the argument

[Finite enumeration](../results/tiles/bounds.txt) ·
[Arithmetic in Lean](../formal/Tiles.lean) ·
[Review and scope](../reviews/tile-bound.md)

The native check constructs all nonempty lower sets within ten rows
and ten columns. It tries each fitting power-of-two capacity through
256. On arbitrary subsets of a four-by-four array it tries capacities
through 32. Each reported instance is a shape and capacity together.
It checks the worst ending over every possible sequence of ties, and
tests strictness along paths without an executed tie. The field
`sharp` in the log counts only **nonoptimal lower-set instances with
equality in the square-root bound**. It does not test equality with the
separate maxima in the table. All six ratios in that table are also
checked on explicit witnesses.

Run `sh tools/check-dyadic-tiles.sh` from the repository root with a
C++17 compiler and Python 3.12. For the formal part, supply a Lean
4.19.0 executable in `LEAN`. The Lean proof checks the column-pair
identity and the numerical implication from the displayed geometric
hypotheses to $8G^2\le B J^2$. The reduction to those hypotheses,
the sharp bit-budget refinements and the examples are written arguments.

## Origin and limits

The comparison grew out of checking a quadratic development example
for a learned experiment selector. Searching all powers of two changed
some reference labels. The argument here is a mathematical follow-up.
No trained model is credited with deriving this theorem. The layouts
use one globally fixed rectangle, a fixed origin and a dense remainder
rectangle for every occupied tile. Variable tilings, separate boundary
formats and arbitrary index encodings define different objectives.
