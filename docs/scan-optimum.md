# Proving when a smaller module is impossible

The [frozen inverse search](scan-target-plan.md) bounded both width and
the coefficients of a latent array. Here we remove the second bound.
The [audit plan](scan-bound-plan.md) was added after seeing the first
six orders. The new method is an analytic response to that test.
Its outputs are separate from those of the trained programs.

## Feasible objects

We use the [balanced graph construction](scan-graphs.md). An integer
histogram difference $x_0,\ldots,x_r$ has generating polynomial $P(z)$.
We require a root of **exact** order $k$ at one and, for each $i$,
$r\mid i x_i$. Its minimal module size is
$$
 2r+\sum_i |x_i|+
 2\left|\frac{\sum_i i|x_i|}{r}-\frac12\sum_i|x_i|\right|.
$$
This includes the padding that avoids degree leakage. A size at most
$B$ implies $\sum|x_i|\le M=B-2r$. These conditions concern module
size. The two terminal vertices and the first r vertices are extra,
so a size claim for a module need not minimize total order for a
fixed number of modules.

## Express all candidates, with no coefficient box

The divisibility condition means $P'$ has every coefficient divisible
by $r$. The variable change $Y=1-z$ is invertible over the integers
and preserves that condition up to sign. Thus all possibilities of
multiplicity at least $k$ are exactly the integer combinations of
$$
 V_j(z)=\frac{r}{\gcd(r,k+j)}(1-z)^{k+j},\qquad 0\le j\le r-k.
$$
The first coordinate of $P$ in this basis must be nonzero for exact
order $k$. In particular $r\ge k$ is necessary. Let $s=r-k$.

For $0\le l\le s$ take the following scalar tests for a candidate.
Here $T_l$ is the first-kind Chebyshev polynomial.
$$
 H_l(P)=\sum_{i=0}^r (-1)^i r^l T_l(2i/r-1)\,x_i.
$$
They cost no new graph measurements. Their values are integers by the
recurrence for the scaled polynomials, initialized by $1,2i-r$ and
then using $U_{l+1}=2(2i-r)U_l-r^2U_{l-1}$. On a feasible bounded
candidate $|H_l(P)|\le M r^l$, since $|T_l(u)|\le1$ on $[-1,1]$.

The tests separate the candidate space. If all vanish then so do
the corresponding alternating sums weighted by each $\binom{i}{l}$,
as these are related by an invertible triangular map over the reals.
This forces a root of order at least $s+1$ at minus one. The root
at one already has multiplicity at least $k$. Their sum is greater
than the degree bound $r$, so $P=0$.

## An exact certificate by short intervals

Use only exchanges, sign changes and integer column additions to
make the test matrix $H_i(V_j)$ lower triangular with positive
diagonal. The Euclidean algorithm on one row at a time suffices.
Apply the same changes to the coefficient columns and the identity.
The transformed columns still parametrize every admissible difference
uniquely over the integers. This is important. Real row reduction
alone would not show that the resulting integer enumeration is complete.

Fixing the previous coordinates leaves the next test in the form
$a+bt$ with $b>0$ and $t$ the next integer coefficient. Enumerate
precisely
$$
 \left\lceil\frac{-M r^l-a}{b}\right\rceil\le t\le
 \left\lfloor\frac{M r^l-a}{b}\right\rfloor.
$$
Choose the first nonzero coefficient positive since exchanging the two
signs preserves cost. Every admissible candidate of cost at most $B$
appears up to that sign. At each leaf discard higher multiplicities and
check the exact padded cost. A multiple of a smaller feasible difference
cannot improve the minimum. The direct computation normalizes each
success to its smallest allowed scale. This retains the optimum.

Take $B$ equal to the best achieved frozen module size for each $k$.
No optimizer needs to be trusted for this ceiling. A separately verified
example of that size is sufficient. For the seven widths from $k$ to
$k+6$ at each $k=2,\ldots,14$, the search examined 54,653 terminal
integer choices. The [certificate](../results/scan-bound.json) includes
all column changes and traversal counts. The [standalone checker](../verification/scan_bound.py)
recovers the test weights from the real part of a complex power, checks
the integer determinant of every change is plus or minus one and
replays the intervals. The CPU cost of this follow-up is reported
[separately](../results/scan-bound-cost.json). Supplying a good ceiling
can substantially reduce proof work.

## Two corrections to the best observed scores

At $k=10$ the best frozen result used 810 vertices per module.
The certificate gives a minimum of **592** at $r=16$ in the tested
width range. Its generating polynomial is
$$
 (1-z)^{10}(1+z)^4(3+2z+3z^2).
$$
The latent vector is $(3,14,29,36,29,14,3)$. Its coefficient of 36
exceeds both the exhaustive inverse range of three and the adaptive
method's range of 32. The vector is primitive, so scaling cannot
restore it to those boxes. The two populations have 280 vertices each.
The first nonzero moment is $128\cdot10!$. In a three-module graph on
1,794 vertices, the first distinguishing tree has order 2,445 and
needs degree 11. The [record](../results/scan-certified/10-exact-3.json)
contains digests of the graphs and counts.

At $k=14$ the best frozen result used 14,780 vertices per module.
The exact search found **13,196** at $r=20$ in the same width range.
Its latent coefficients are $(9,46,105,140,115,54,11)$. This example
requires 598 extra vertices in each population for degree balance.
Without charging that padding the result would understate the cost by
1,196 and the proof would not apply. See the [example](../results/scan-certified/14-exact-3.json).
The other eleven minima match the best frozen scores. Neither claim
extends to other widths or to arbitrary simple graphs.

## Removing the width limit for the first six orders

If two equally large populations of $g$ integers agree on their first
$g$ power sums, Newton's identities give equal elementary symmetric
functions and hence identical multisets. Thus $g\ge k$ is necessary.
This explains the small-width skip in the certificate above. It also
gives an absolute bound $r\le B/2-k$ when the binomial control of
size $B=2^k+2k$ is available.

Under the divisibility and centering conditions, each population has
even size $2h$. In fact $r$ divides its total type sum $gr/2$.
For interior bin $j$, insert copies in units of $r/\gcd(r,j)$.
Each unit consumes a pair of endpoint budgets
$$
  a_j=j/\gcd(r,j),\qquad b_j=(r-j)/\gcd(r,j).
$$
Their sums must each be at most $h$, and the missing amounts specify
the endpoint counts uniquely. Enumerate the nonnegative unit choices
up to $h_{\max}=\lfloor(B-2r)/4\rfloor$, storing the minimum possible
$h$ for each interior. At a common height the normalized moment
of degree $l$ differs from the all-endpoints profile by
$$
 \sum_{j=1}^{r-1}c_j a_j(j^{l-1}-r^{l-1}),
$$
after division by $r$, where $c_j$ is the number of units. Thus two
rows match up to degree $k-1$ if their entries for $l=2,\ldots,k-1$
agree. Their degree-$k$ entries must differ. Sort by the earlier
entries and then by height. Comparing the lowest row in each group
to the first with a different last entry gives the smallest feasible
common height. Any pair differing in that entry has at least one
member differing from the lowest row.

This [second enumeration](../tests/module_rows.cpp) checked 875,935
interior populations across every possible width for $2\le k\le7$.
A [budget recurrence](../verification/module_rows.py) separately
verified each row count. The exact minima in this construction are
8, 14, 24, 42, 76 and 142, each achieved by the binomial example.
All [population counts](../results/scan-populations.json) are available.
We make no claim of width-unrestricted optimality above seven.
