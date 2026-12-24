# A short objective for every filter at once

One-percent recovery at site one normally uses an entire binomial row.
The [phase method](wide-certificate.md) proves exact depths for a set
of widths of density one, with potentially inconclusive bounds elsewhere.
Here is a uniform alternative. Its precision parameter specifies an
uncertainty in the noise allowance. The [test plan](compressed-plan.md)
preceded the new computations.

**Guarantee.** For every width $N\ge4$ and integer $p\ge8$ the
[algorithm](../algofoundry/compressed.py) returns a depth a and a
pair of integers giving a valid filter within one percent of the
optimal real noise gain. At every lower depth even the best formula
exceeds the real minimum times $1.01-2^{-p}$. If the separate lower
test at $1.01$ also passes, the answer is exact and `minimum` is a.
Otherwise `minimum` is null. The algorithm and its
[independent reader](../verification/compressed.py) take time and
space polynomial in p and the bit length of N. The guarantee is
uniform in N and concerns the compressed design only.

This is a gap in **tolerance**, not in the number of bits. With
$p=16$ it separates 1% from approximately 0.998474% allowed excess.
A very small adjustment in tolerance can change the required depth
substantially. A partial solver that returns a sufficient depth alone
provides no comparable exclusion.

## Common coordinates and a uniform error bound

Use the [two-parameter chart](missing-algorithm.md) and let
$B=Cz-P(z)=(1-z)^{N-2}(v+(C+(N-2)v)z+wz^2)$.
With $i=0,\ldots,N$, set
$$
 Q_i=i(i-1)w-i(N-i)C-(N-1)(N-i)(i-1)v.
$$
Then $(-1)^i[z^i]B=\binom Ni Q_i/(N(N-1))$. If I is binomial
with parameters $(N,1/2)$, the observed numerator norm is a positive
constant times $T=\mathbb E[\mathbf1_{I\ne1}|Q_I|]$. Since $B(1)=0$,
the contribution at 1 is at most the sum of all the others. Thus
$\mathbb E|Q_I|\le2T$. This also covers arbitrary real coefficients
with $C=0$. We seek the same approximation for the entire family,
including every partial real minimum queried by a search.

For a polynomial f of degree at most d in independent uniform signs,
$\|f\|_4^2\le3^d\|f\|_2^2$. Here is the elementary fourth-moment
argument. Reduce squares of signs to one. Write $f=g+\xi h$ using the
last sign, so h has degree at most $d-1$. Taking the fourth moment
over that sign gives $g^4+6g^2h^2+h^4$. By Cauchy–Schwarz,
$\|f\|_4^2\le\|g\|_4^2+3\|h\|_4^2$. Induct on the number of signs,
using $\|g\|_2^2+\|h\|_2^2=\|f\|_2^2$ and the constant case.
Interpolation yields $\|f\|_2\le3^d\|f\|_1$. In particular
$\|Q_I\|_2\le18T$. This is an application of classical Boolean
hypercontractivity.

Write $N=2m+q$ with $q=0$ or 1. Group the two positions
$i=m-k,m+q+k$ by distance k from the nearest central site, counting
the central entry just once for even N. Let
$$
 L=p+9,\quad K=\min(m,\lfloor\sqrt{7NL/10}\rfloor),\quad
 D=16(L+1)(\lfloor\sqrt L\rfloor+2).
$$
Retain only $k\le K$. If any site is omitted it satisfies
$|2i-N|>2\sqrt{.7NL}$. The moment generating function of the
sum of N independent signs is $(\cosh t)^N\le\exp(Nt^2/2)$,
by the power series. Markov's inequality in each direction with
$t=2\sqrt{.7L/N}$ bounds the omitted probability by
$2e^{-1.4L}$. Its contribution to T is at most
$18\sqrt2\,2^{-L}T$ by Cauchy–Schwarz and $\log 2<.7$.

Inside the band let $W=(2I-N)/\sqrt N$. The basis
$1,W,W^2-1$ is orthogonal with squared norms $1,1,2-2/N$.
Therefore $|Q_i|\le(2+|W|+W^2)\|Q_I\|_2$ at each site. Since
$|W|\le2\sqrt L+1$, this is at most $8(L+1)\|Q_I\|_2$.
The central probability $u=2^{-N}\binom Nm$ is at most $1/\sqrt N$
by induction on the even central ratio and the odd multiplier
$(2m+1)/(2m+2)$. Thus the number of retained sites times u
is at most $2(\lfloor\sqrt L\rfloor+2)$.

## A positive polynomial requiring no normalizing constant

Let $x=2i-N$ and $z=k(k+q)=(x^2-q^2)/4$. The central ratio is
$$
 R_k=\frac{\binom N{m-k}}{\binom Nm}=
 \sum_{j=0}^{k}(-1)^j
 \prod_{b=0}^{j-1}\frac{z-b(b+q)}{(b+1)(m+q+1+b)} .
$$
This is the terminating Chu–Vandermonde identity. Write $(a)_j$ for the rising factorial, $c=m+q+1$
and $b=k+q$. The identity
$$
 \sum_{j=0}^k(-1)^j\binom kj\frac{(b)_j}{(c)_j}
 =\frac{(c-b)_k}{(c)_k}
$$
follows by integrating $(1-t)^k$ against the probability density
proportional to $t^{b-1}(1-t)^{c-b-1}$ on $[0,1]$. Integrate
monomials by parts. Here $0<b<c$ unless $k=q=0$, which is immediate.
Cancelling the factorials gives the stated ratio.

For the first odd j such that the absolute term at K is at most
$2^{-L}/D$ and $K(K+q)\le(j+1)(m+q+j+1)$, retain the terms through
$J=j-1$. If no such j occurs through K, retain $J=K$.
All factors up to the terminating index are nonnegative and
nondecreasing in k. Beyond the first omitted term the absolute terms
decrease, by the ratio test just imposed. Terms after the first zero
vanish. The resulting polynomial U in $x^2$ satisfies
$$
 R_k\le U(x^2)\le R_k+2^{-L}/D\qquad(0\le k\le K).
$$
In particular the new weights are strictly positive at the retained
integer sites. Their degree is bounded independently of N. Indeed
$K(K+q)/(m+q+1)\le1.4L+1\le1.5L$, so the term of index j is at most
$(1.5L)^j/j!\le(1.5eL/j)^j$. At $j=16L-1$ this is at most
$3^{-j}<2^{-L}/D$ for $L\ge17$, with the ratio test also satisfied.
Thus $J<16L$.

Define the surrogate $\widehat T=u\sum_{k\le K,\ i\ne1} U(x^2)|Q_i|$,
where the sum visits each site once. The retained excess from the
pointwise bound is at most $18\cdot 2^{-L}T$, by the site and mass
bounds above. The omitted tail contributes only in the other
direction. Consequently, with $\delta=2^{-p-4}$,
$$
 (1-\delta)T\le\widehat T\le(1+\delta)T .
$$
Take $\delta=0$ if $J=K=m$. The same inequality holds between the
two real minima by taking infima. The unknown central mass u cancels
from ratios.

## The two tests

Let $\widehat R$ be the surrogate real minimum at gain one, in the
same units as the surrogate costs. Set
$$
 \theta_-=1.01(1-\delta)/(1+\delta),\qquad
 \theta_+=1.01(1+\delta)/(1-\delta).
$$
Find the first dyadic gain C such that some integer pair has
surrogate cost at most $C\theta_-\widehat R$. The true ratio is at
most 1.01. At the preceding gain every true ratio strictly exceeds
$$
 \theta_-(1-\delta)/(1+\delta)\ge1.01-2^{-p},
$$
because the error below 1.01 is $4.04\delta/(1+\delta)^2$.
If every preceding surrogate ratio also exceeds $\theta_+$, every
true ratio there exceeds 1.01. Doubling preserves both true and
surrogate feasibility, so each exclusion covers every smaller depth.
At unit gain there is nothing to exclude.

## Computing the surrogate without visiting the band

The three functions of interest are $U(x^2)x^a$ for $a=0,1,2$.
Find a polynomial $P_a$ of the opposite parity satisfying
$$
 P_a(x+1)-P_a(x-1)=U(x^2)x^a .
$$
The difference of $x^d$ has leading term $2dx^{d-1}$. Cancel
successive leading terms. Because x advances by two over consecutive
indices, a whole interval is priced by the two endpoints. The common
denominator consists of $4^J J!(m+q+1)_J$ for U and a factor
$2^{2J+3}(2J+3)!$ for these primitive polynomials. The arithmetic
therefore uses integers of polynomial bit length. For example the
triangular elimination has $O(J)$ steps with multipliers of at most
$O(J)$ bits each.

In the [rank algorithm](missing-algorithm.md) retain the same
breakpoints and their tie order. Use weights $U(x^2)i(i-1)$ at
retained sites $i\ge2$. Site zero, if retained, has cost
$U(N^2)N(N-1)|v|$. The signed profile sums use the functions above,
and the same rational bisections find its real minimum. At least two
different roots with distinct slopes have positive weight, so the
profile is coercive even when site zero is absent. Every breakpoint
has the original denominator bound.

The number of bit depths and rows tried is controlled uniformly
in p. For large N a dyadic $C$ comparable to $A N^{5/2}$ for a
sufficiently large absolute constant A gives a true ratio below
1.005. In the [finite identity](wide-certificate.md), round v nearest
$-C/h$ and choose the nearest allowed constant to $\alpha(0)$.
The step tends to zero and the phase has magnitude at most $1/(4A)$.
The normal approximation, continuity and the bound on the real
minimum suffice. This ratio passes the smaller surrogate threshold
even at $p=8$. For bounded N, rounding both real coordinates gives
a uniform gain bound because the true minimum is positive. Wherever
the larger surrogate threshold holds, the true ratio is below 1.02.
For large N this implies augmented cost below one in the finite
identity, hence $|\alpha|\le1$, $|t|\le2$ and
$|v+C/h|=O(C/N^{5/2})$. Thus only a bounded number of integral v
are visited per depth, including the two stops. The rank search uses
$O(\log^2 N)$ interval queries in addition to construction. This
proves the claimed polynomial bound.

## A second calculation for the proof reader

For each side of the center use falling factorials
$x^{\underline j}=x(x-1)\cdots(x-j+1)$. The unscaled numerator
of the central-ratio term is
$$
 \prod_{b<j}(k-b)(k+q+b)=
 \begin{cases}
 (k+j)^{\underline{2j}},&q=1,\\
 ((k+j)^{\underline{2j}}+(k+j-1)^{\underline{2j}})/2,&q=0 .
 \end{cases}
$$
The even case at $j=0$ counts the central term by two halves.
For each shift $s=0,1$ let $u=k-j-s$. Multiplication of
$(k+j-s)^{\underline{2j}}$ by u and $u(u-1)$ gives the falling
factorials of orders $2j+1$ and $2j+2$. Expand 1, k and its square
in these three terms. Each sum up to k equal to h uses
$(h+j-s+1)^{\underline{d+1}}/(d+1)$ for the corresponding order d,
starting at $k=j+s$. Restore the missing central half when $j=0$
and $s=1$ on the even row. This gives the three interval moments
by a different algorithm.

The reader partitions each retained interval by the sign of the
quadratic $Q_i$ using monotone bisections on either side of its
vertex. At the proposed real vertex the other signs are fixed.
It checks the two remaining sign magnitudes needed to annihilate
both free directions, proving optimality. At the previous gain the
certificate lists a median site for each visited row. The checker
tests the w subgradient, both adjacent integers whenever the row
might work, and the two stopping inequalities. Convexity of the
partial minimum excludes all farther rows. The certificate includes
no table of weights.

## Scope beyond two parameters

The argument for simultaneous relative error extends to any fixed
degree d in place of the quadratic. To bound values on the retained
band, put $X=\sum_{i=1}^N\xi_i$ for the signs and let $E_j$ be the
elementary symmetric sum of order j. These are orthogonal with
squared norms $\binom Nj$. Counting whether a sign occurs twice gives
$(j+1)E_{j+1}=XE_j-(N-j+1)E_{j-1}$. Induction gives
$|E_j|/\sqrt{\binom Nj}=O_d((1+\sqrt L)^j)$ in the band for $j\le d$,
using $N\ge2d$ and handling smaller N by a full sum. The same bound
with exponent d times the second norm holds for any polynomial in X
of degree at most d, by expansion in these polynomials.

Choose $L=p+O_d(1)$ to cover the factor $3^d$ and increase D to a
polynomial in L depending on d. The same truncation requires $O_d(p)$
terms and the same uniform conclusion holds for the full absolute
moment. It also holds after excluding a term whose cost is bounded
by the remaining cost, as for a single missing reading. To price
a given polynomial, partition its signs on the integers recursively
by the signs of its first finite difference, of one lower degree.
Bisection on the monotone intervals then suffices. Sum the d plus one
moments using their discrete primitives. This gives a compressed
objective oracle, with cost polynomial in p, the bit length of N and
the input coefficients for fixed d. The implemented search and
certificate above are specific to the two-parameter case.

## Size limits before checking a certificate

The polynomial cost bound above is in **numeric p**, the bit length
of N and the length of the certificate. For untrusted files the
command-line reader sets an additional adjustable work limit of 256
on p. It accepts only integer and integer-ratio text for the real
pair. The v breakpoint has denominator at most $N^3$ and magnitude
below two. Substitution in $b_i$ at unit gain gives w with denominator
at most $N^5$ and numerator of magnitude at most $4N^6$.

Here is an explicit safe depth cap. At site one, $|Q_1|=(N-1)C$.
The orthogonal expansion above gives
$|Q_1|\le(N+\sqrt N+2)18T$, so $T\ge C/48$ for $N\ge4$.
The real observed numerator cost is therefore at least
$2^N C/(48N(N-1))$. Rounding both coordinates of a real optimum
adds at most $2^{N-2}(N+1)/2$ by the binomial expansion. For
$C\ge 2^{11}N^3$ the relative surcharge is less than .003.
Even after both surrogate errors at $p=8$ this passes the smaller
test. The [earlier cap](missing-algorithm.md) of $2N+10$ bits
also leaves sufficient margin, since the real unit optimum is at
least one. The reader checks the smaller of that cap and three times
the bit length of N plus eleven before constructing the gain.
