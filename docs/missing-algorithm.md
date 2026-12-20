# A short exact algorithm for a gap at site one

The [precision law](missing-law.md) concerns the sites
$0,2,3,\ldots,N$. With two free entries the answer can be computed
without a general integer optimizer. The solver outputs two rational
numbers, two integers and the bit depth. An independent reader can
rebuild both formulas, prove real optimality and rule out one bit
less. This is a mathematical construction, separate from the trained
single-proposal policy.

[Solver](../algofoundry/missing.py) · [Independent checker](../verification/missing.py) ·
[Small-grid tests](../tests/test_missing.py)

## Take a median instead of searching a plane

Fix $N\ge4$ and gain C. From the exact moment conditions the
augmented polynomial must be

$$
 B(z)=Cz-P(z)=(1-z)^{N-2}(v+(C+(N-2)v)z+wz^2).
$$

Conversely any pair v,w works for the moments, and integral
coefficients correspond exactly to an integral pair. The observed
numerator at site i is $-[z^i]B$. Collecting terms for $i\ge2$ gives

$$
 J(v,w)=|v|+\sum_{i=2}^N D_i|w-b_i(v)|,\qquad
 D_i=\binom{N-2}{i-2},\quad
 b_i(v)=\frac{C(N-i)}{i-1}+\frac{(N-1)(N-i)}{i}v.
$$

Here J is the numerator norm on observed sites, excluding the
missing site. For fixed v a weighted median of the roots $b_i(v)$
minimizes J. With integral w the floor and ceiling of that median
suffice, by convexity on either side. The partially minimized real
function $M_C(v)$ is convex. It is also piecewise affine.

## A rank query in constant arithmetic

Order the roots by the key $(b_i,-i)$. The second component breaks
ties in the order immediately to the right of v since slopes
strictly decrease. For $i<j$ the sign of $b_i-b_j$ equals that of

$$
 Cij+Nv(i-1)(j-1)=(i-1)(Cj+Nv(j-1))+Cj .
$$

The same test has opposite sign for $i>j$. Thus the keys up to and
including j form a **single interval** of indices. If
$u=Cj+Nv(j-1)\ge0$ this interval is $[j,N]$. Otherwise put
$t=\min(N,1+\lfloor Cj/(-u)\rfloor)$. The interval is
$[t+1,j]$ for $t<j$ and $[j,t]$ for $t\ge j$. Its mass is obtained
by subtracting two entries of the prefix sums of row $N-2$ of
Pascal's triangle.

For consecutive roots the sign is determined by
$2C+(C+Nv)(i-1)$. The keys first decrease and then increase.
The least key is at N if $C+Nv\ge0$ and otherwise at

$$
 m=\min(N,2+\lfloor 2C/(-C-Nv)\rfloor).
$$

Each of the index lists $m,m-1,\ldots,2$ and $m+1,\ldots,N$
is ordered by increasing key. Search each by bisection for the
first index whose cumulative mass is at least half the total.
Take the lesser qualifying key. A constant number of rank checks
per bisection step finds the median in $O(\log N)$ arithmetic
operations after the prefix table is built.

For the value and derivative at a median use
$D_i b_i=A_i C+B_i v$, where
$A_i=\binom{N-2}{i-1}$ and $B_i=(N-2)A_i-\binom{N-2}i$.
For each of $D,A,B$ denote twice the sum on the interval up
through the median minus its total by a tilde. At median j,

$$
 M_C(v)=|v|+\widetilde D b_j-\widetilde A C-\widetilde B v,\qquad
 M_C'(v+) = \operatorname{sign}_+(v)+
 \widetilde D (N-1)(N-j)/j-\widetilde B .
$$

The right sign is positive at zero. The tie rule is essential
in the derivative. All three sums use the same prefix table.
At arbitrary w, bisect both ordered lists for the interval with
$b_i\le w$, then use the value formula with w replacing $b_j$.

## A rational optimum and the integer search

Take $C=1$. Every possible breakpoint is zero or an intersection
$-ij/(N(i-1)(j-1))$, with denominator at most $N^3$. The convex
profile tends to infinity in both directions because of $|v|$.
All its breakpoints lie strictly between $-2$ and 1. Bisect by the
sign of the right derivative until the bracket has width less than
$N^{-6}$. It contains the leftmost minimizer. No two distinct
rational candidates can be that close. The closest rational to the
midpoint with denominator at most $N^3$ is therefore the answer.
Call the optimizing pair $(v_*,w_*)$.

For successive $C=1,2,4,\ldots$ search integral v in both directions
starting with $\lfloor Cv_*\rfloor$ and $\lfloor Cv_*\rfloor+1$.
Stop either direction when its real profile exceeds the allowed
budget. For remaining rows try the two neighboring integral w.
Return at the first success. The scaled pair minimizes the real
profile at each C, so both stopping decisions follow from convexity.

There are $O(1)$ rows to try per bit depth as $N\to\infty$.
Indeed for any **real** row within budget the norm equivalence
in the [law](missing-law.md) gives
$|C+(N-4)v|=|S|=O(C/N^{3/2})$, since $v=Q(0)$.
The allowed v lie within $O(C/N^{5/2})$ of $-C/(N-4)$.
At every searched depth $C=O(N^{5/2})$ by the uniform upper
bound. Include at most two stopping rows. This argument uses the
specific one percent tolerance. All constants may depend on it.

The arithmetic operation count is $O(N)$ for the prefix table
and $O(\log^2 N)$ for the remaining searches, including bisection
for the real optimum. The table contains $O(N)$ integers of up to
N bits. Constructing it by the usual binomial recurrence takes
$O(N^2)$ bits of storage and, with elementary arithmetic on short
factors, $O(N^2\log N)$ bit operations. Median comparisons involve
short rational indices and large prefix sums. The search uses exact
rational arithmetic. A linear arithmetic count does not imply
linear bit complexity or a speedup on short filters.

## Check the pair without trusting the median routine

The [checker](../verification/missing.py) builds the two polynomial
directions on the original samples. At the reported real vertex it
chooses a sign for every nonzero coefficient. The two zero positions
allow solving for two further signs of magnitude at most one that
annihilate both directions. For any other real row this signed sum
is constant and no larger than its norm. Equality proves optimality.
At a vertex two independent entries vanish. There can be no third
because multiplying the signed coefficients by
$N(N-1)/\binom Ni$ after removing the alternating sign gives a
quadratic polynomial in i, nonzero at the missing site.

Check the proposed integer pair by direct expansion. If the depth
is positive, repeat the outward projection search at half the gain,
sorting the rational roots directly for every visited v. Any
successful integer pair there refutes the certificate. This check
relies on convexity and the two-coefficient representation. It uses
none of the fast rank or derivative formulas. It rejects a claimed
depth over $2N+10$ outright. Indeed rounding both coordinates of a
real minimizer at gain C adds at most $2^{N-2}(N+1)/2$ to the
numerator norm by the triangle inequality. The real optimum is at
least one by exactness on constants. Thus even that loose depth
already suffices. For large N the certificate is far shorter than
the expanded numerator.
