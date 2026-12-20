# Why prediction changes the precision exponent

Analytic extension of the [derivative law](bit-law.md), written before
scoring the forecast and aggregation cases of the
[branching study](section-plan.md). The same Gaussian norm arises in a
different task. Each extra step of extrapolation absorbs one power of
the grid width in the required denominator. This is a **relative**
precision result. Absolute noise amplification increases rapidly.

## Setting and prediction

Samples of a polynomial f of degree at most $k=n-s$ are given at the
integer nodes 0 through n. Think of i as how many time steps ago the
reading was taken. Fix a positive integer d and nonnegative integer
multiplicities $w_1,\ldots,w_d$, with $w_d>0$. The required response
is $\sum_{j=1}^d w_j f(-j)$. It includes prediction at a single
future time and the sum of a fixed future block. All reading errors
are bounded in absolute value by one. Let $q=\lfloor s/2\rfloor$.

For fixed $2\le s\le10$ the least number a of fractional binary places
for a formula exact on these polynomials and with worst-case noise at
most 101/100 of the real optimum satisfies
$$
  a_{\min}(n)=\max(q-d+1,0)\log_2 n+O_{s,d,w}(1).
$$
If $d>q+1$, **no fractional bits are eventually necessary**. The
integer parts need not be small. These conclusions assume equal error
bounds on all the observations. They are analytic predictions for
arbitrarily large n. The finite tests have different purposes and
do not constitute a proof.

## Augmentation by the forecast

Write $C=2^a$, $P(z)=\sum_{i=0}^n x_i z^i$ for the numerator
polynomial, $H(z)=\sum_{j=1}^d w_j z^{d-j}$, and
$$
  R(z)=C H(z)-z^d P(z)=(1-z)^{k+1}Q(z).
$$
The equality to a multiple of $(1-z)^{k+1}$ is equivalent to
polynomial exactness. The exponents represent the same nodes shifted
by d. Vanishing moments through degree k are equivalent to the
stated multiplicity. The supports in the subtraction are disjoint,
so $\|R\|_1=C\|H\|_1+\|P\|_1$.

Put $N=n+d$ and $L=s+d-1$. The quotient Q has degree at most L and
is integral for integral P. Conversely, any such Q with the first d
ordinary coefficients fixed to $C a_i$ gives a legal integer P, where
$$
  a_i=[z^i]H(z)(1-z)^{-k-1},\qquad 0\le i<d.
$$
Since $H(0)=w_d$, we have
$a_i=w_d k^i/i!+O_{d,w}(k^{i-1})$ for $i>0$, and $a_0=w_d$.
Let $A_n=(-1)^{d-1} a_{d-1}/2^{d-1}$.

## The free and the forced coordinates

Express
$$
 Q(z)=\sum_{j=0}^{L} b_j(1-z)^{L-j}(1+z)^j
     =\sum_{j=0}^{L} u_j(1+z)^j.
$$
In the u basis, any integers $u_0,\ldots,u_{s-1}$ are allowed. The
d imposed coefficients determine the remaining u through the matrix
$\binom ji$ on rows $0\le i<d$ and columns $s\le j\le L$. This
matrix has determinant one. Successive forward differences of the
columns from a fixed origin give entries $\binom{s}{i-l}$ at
difference order l. These vanish for $i<l$ and equal one on the
diagonal. Thus the d forced coordinates are automatically integral.
In particular there is no parity condition on the first free u.
As in the derivative proof the triangular relation is
$$
 2^L b_j=\sum_{i=0}^j 2^i\binom{L-i}{j-i} u_i.
$$

Write $K_i(j)=[z^i](1-z)^{L-j}(1+z)^j$. As a polynomial in j
it has degree i and leading coefficient $2^i/i!$, by expanding
$(1-z)^L(1+2z/(1-z))^j$. The conditions on b are
$\sum_j K_i(j)b_j=C a_i$ for $0\le i<d$. Thus any real values
of the first s entries determine the last d by an invertible
polynomial evaluation matrix.

Scale the augmented norm by $C |A_n| 2^N N^{-s/2}$ and put
$\beta_j=N^{(s-j)/2}b_j/(C A_n)$. The binomial identity in the
[derivative proof](bit-law.md) gives exactly
$\mathbb E|\sum_{j=0}^L \beta_j F_{N,j}(Z_N)|$. The finite-dimensional
norm convergence there applies also with dimension L+1. It forces
all $\beta_j$ bounded on any sequence of bounded scaled norms.
In particular $b_j/(CA_n)\to0$ for $j<s$.

Conversely, if the first s scaled coordinates are bounded, the
forced equations imply
$$
  b_{s+l}/(CA_n)\ \longrightarrow\ (-1)^l\binom{d-1}{l},
   \qquad 0\le l<d.
$$
Indeed these values solve the limiting system. The alternating sum
of $K_i(s+l)$ with these coefficients vanishes for $i<d-1$ and
equals $(-1)^{d-1}2^{d-1}$ at $i=d-1$ by forward differences.
Uniqueness gives the assertion, including $d=1$. Consequently
$\beta_s\to1$ and $\beta_j\to0$ for $j>s$. The scaled real
minimum converges to the same $D_q$ as for differentiation.
Removing the contribution of H does not affect this limit since
$\|H\|_1/(|A_n|2^N N^{-s/2})\to0$. In particular the leading
real minimum before scaling is asymptotic to
$$
  \frac{w_d\,2^{n+1}}{(d-1)!}\,n^{d-1-s/2}D_q.
$$

## Activation at each scale

Fix $1\le m\le q$, and put $j_0=s-2m$.

* If $C/n^{m-d+1}\to0$, bounded scaled norm forces
  $b_j\to0$ for $j\le j_0$ since $C|A_n|=o(n^m)$. These b
  belong to $2^{-L}\mathbb Z$ and hence eventually equal zero.
  The lower limit of the scaled minimum is at least $D_{m-1}$.
* If $C/n^{m-d+1}\to\infty$, approximate the desired bounded
  coefficients giving $D_m$. Set the earlier u entries to zero,
  then round $u_{j_0}$ and subsequent free u entries in order by
  the triangular relation. At index j the error in $b_j$ is at
  most $2^{j-L-1}$, so every scaled rounding error tends to zero.
  The automatic integer completion gives upper limit at most $D_m$.
* Along any sequence of pairs $(n,C)$ for which $n\to\infty$
  and $C/n^{m-d+1}\to\gamma\in(0,\infty)$, the limit is the
  minimum Gaussian norm with the same higher corrections as in
  the [critical-scale derivative formula](bit-law.md), but with
  coefficient of $H_{j_0}$ restricted to
  $$
    \frac{(d-1)!}{4^m\,w_d\,\gamma}\,\mathbb Z .
  $$
  In fact $b_j=0$ eventually below $j_0$, forcing the earlier
  u entries to zero. Thus $b_{j_0}=2^{j_0-L}u_{j_0}$. Multiplying
  by $N^m/(C A_n)$ gives the stated spacing up to an irrelevant
  sign. The integer is bounded and becomes constant on a
  subsequence. For attainability, choose that integer and round
  the higher free u entries in order. Their scaled errors vanish.
  Opposite parity terms can be removed in the limiting minimum by
  reflection. When the exponent is zero only limits along actual
  dyadic gains apply. A negative exponent admits no finite positive
  critical ratio for $C\ge1$.

At $m=q$ the [rational gap certificates](../results/gaussian-bounds.json)
supply the strict 101/100 separation for $2\le s\le10$. The same
contradiction by doubling or halving gains yields the stated exponent
if $q-d+1>0$. If it is zero an unbounded sequence of least gains
would make the preceding infeasible gains tend to infinity, violating
the upper bound. If it is negative already $C=1$ meets the upper
limit. The real minimum is a lower bound at every gain. This proves
the prediction.

A one-step forecast has the same exponent as a derivative, but the
critical gain scales differ by an exact factor $2^{s+1}$ for unit
forecast weight. For the same m the derivative spacing is
$2^{s-2m+1}/\gamma$ and the forecast spacing is $2^{-2m}/\gamma$.
This is a statement about limiting optimization problems, not a
guarantee of a fixed bit difference on every finite grid.
