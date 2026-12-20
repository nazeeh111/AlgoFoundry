# A sharp law for the number of fractional bits

The [exact table](bit-results.md) is irregular at small orders. Here
is a prediction outside that table. Keep s extra intervals beyond
derivative order k and let $n=k+s$ grow. For $2\le s\le10$, the least
number of binary fractional bits needed to get within one percent of
the best real worst-case input-noise bound satisfies
$$
 a_{\min}(n,s)=\lfloor s/2\rfloor\log_2 n+O_s(1).
$$
This counts fractional positions in the coefficients, before any
step-size adjustment. There is also a limiting optimization problem
at every transition between integer exponents. It accounts for
the fact that the first admissible integer correction is a whole
step away from zero. The proof uses binomial polynomials, the normal
limit and the integer structure of the coefficient chart.

## A common coordinate system

Let $P(z)=\sum_{i=0}^n x_i z^i=(1-z)^k Q(z)$ have integer coefficients
and $Q(1)=C=2^a$. The real comparison allows $x_i/C$ to be arbitrary
real weights with the same moments. Let $M_n(C)$ be the smallest
normalized norm $\sum |x_i|/C$ and $R_n$ its real counterpart.
The dimension s is fixed throughout. Expand
$$
  P(z)=\frac{C}{2^s}\sum_{j=0}^s c_j(1-z)^{n-j}(1+z)^j,\qquad c_s=1.
$$
Every such c describes a real formula. For integer P, write
$Q(z)=\sum_{i=0}^s u_i(1+z)^i$, with integral u. Expansion after
inserting powers of $2=(1-z)+(1+z)$ gives
$$
 Cc_j=\sum_{i=0}^j 2^i\binom{s-i}{j-i}u_i .
$$
Thus $Cc_j$ must be integral. Conversely if $a\ge s$ and every
$Cc_j$ is divisible by $2^s$, the displayed expansion of P suffices.

Let $X\sim\operatorname{Bin}(n,1/2)$ and $Z_n=(n-2X)/\sqrt n$.
Define
$$
 F_{n,j}(Z_n)=\frac{n^{j/2}}{\binom{n}{j}}
    [t^j](1-t)^X(1+t)^{n-X}.
$$
The signed coefficient of degree i of $(1-z)^{n-j}(1+z)^j$ divided
by $(-1)^i\binom ni$ equals the same unscaled coefficient ratio at
$X=i$. Both count by the size of the intersection between an
i-element and a j-element subset. With $b_j=c_j n^{(s-j)/2}$,
$$
 \frac{\|P\|_1}{C\,2^{n-s}n^{-s/2}}
   =\mathbb E\left|\sum_{j=0}^s b_j F_{n,j}(Z_n)\right|
   =: N_n(b),\qquad b_s=1 .
$$

Write $H_j$ for the probabilists' Hermite polynomials and Z for a
standard normal variable. For fixed j the polynomial $F_{n,j}$
converges coefficientwise to $H_j$. Substitute $t=u/\sqrt n$ in
the generating function. Its logarithm is
$Z_n u-u^2/2+O(n^{-1})$ coefficientwise through any fixed degree
when treating $Z_n$ as a formal variable. Use
$n^j/\binom nj\to j!$ to recover the Hermite generating function.
This is the classical Krawtchouk limit. See
[Minabutdinov](https://arxiv.org/abs/1508.07421) for sharper expansions.

The central limit theorem gives weak convergence of $Z_n$. Its
exponential moments satisfy
$\mathbb E e^{tZ_n}=\cosh(t/\sqrt n)^n\le e^{t^2/2}$, ensuring
uniform integrability at every fixed polynomial degree. Thus
$N_n(b)\to N(b)=\mathbb E|\sum b_jH_j(Z)|$. This convergence
is uniform on bounded b by a finite net and the uniformly bounded
individual expected absolute values. The limit is a norm on a
fixed finite-dimensional space, so its minimum on the unit sphere
is positive. Consequently any sequence with bounded $N_n$ has
bounded b for all sufficiently large n. This compactness step is
what permits taking limits of **optimal** formulas.

## The hierarchy of corrections

For $0\le m\le q=\lfloor s/2\rfloor$ put
$$
  D_m=\min_{\alpha\in\mathbb R^m}
  \mathbb E\left|H_s(Z)+\sum_{i=1}^m\alpha_i H_{s-2i}(Z)\right|.
$$
Averaging a polynomial with its reflection multiplied by $(-1)^s$
removes the opposite parity without raising the norm. Therefore the
scaled real minimum tends to $D_q$, which is positive.

For $1\le m\le q$, consider any sequence of powers of two C.

* If $C=o(n^m)$, the scaled integer minimum has lower limit at least
  $D_{m-1}$. Along a bounded subsequence $b_j$ is bounded, and if
  $j\le s-2m$, then $Cc_j=C b_j n^{-(s-j)/2}\to0$. Integrality
  forces every such coordinate to vanish eventually. Pass to the
  limit and remove the opposite parity. If there is no bounded
  subsequence, the bound holds as well.
* If $C/n^m\to\infty$, the upper limit is at most $D_m$.
  Choose a minimizer defining $D_m$ and round its nonzero free
  coefficients $c_j$ to multiples of $2^s/C$. Each b changes by
  at most $2^{s-1} n^m/C$. All zero entries stay zero.
* For $n^m\ll C\ll n^{m+1}$ in the sense that both successive
  ratios tend to zero, the scaled minimum tends to $D_m$.
  At $m=0$ the binomial product with $c_s=1$ alone suffices for
  $C\ge2^s$, and at $m=q$ the real lower bound suffices.

In particular, suppose $D_{m-1}>(1+\epsilon)D_q$ and
$D_m<(1+\epsilon)D_q$. The least feasible C is $\Theta_{s,\epsilon}(n^m)$.
Otherwise a subsequence of feasible gains would be $o(n^m)$, or a
subsequence of the largest infeasible gains would be superlinear in
$n^m$ in the ratio sense. The second sequence exists in the latter
case by dividing the least feasible gain by two. The two bounds
exclude both possibilities. For $m=q$ only the first strict
inequality needs certification.

## The critical scale, including a factor of two

Fix $m\ge1$ with $m\le q$ and put $j_0=s-2m$. Consider any
sequence of pairs $(n_r,C_r)$ with $n_r\to\infty$, $C_r=2^{a_r}$
and $C_r/n_r^m\to\gamma$ strictly between zero and infinity. Such
pairs exist for every positive $\gamma$ by taking the nearest width
to $(2^r/\gamma)^{1/m}$ with $a_r=r$. We suppress the subscript r
in the argument below. The scaled integer minimum
converges to
$$
 \min_{\ell\in\mathbb Z,\ \alpha\in\mathbb R^{m-1}}
 \mathbb E\left|H_s(Z)+
 \frac{2^{j_0+1}\ell}{\gamma} H_{j_0}(Z)+
 \sum_{i=1}^{m-1}\alpha_i H_{s-2i}(Z)\right|.
$$
Just keeping the constraint $Cc_{j_0}\in\mathbb Z$ gives the wrong
spacing. On any bounded subsequence all $c_j$ below $j_0$ vanish
eventually by the same argument as above. Triangularity forces
$u_0,\ldots,u_{j_0-1}=0$. In $C=\sum 2^i u_i$ the first possible
$u_{j_0}$ must be even, since $2^{j_0+1}$ divides C for large n.
Thus $Cc_{j_0}=2^{j_0+1}\ell$. The integer $\ell$ is bounded on
this subsequence. Extract a constant subsequence, then use
compactness and parity as before.

For attainability, set $u_{j_0}=2\ell$ with lower entries zero.
The remaining gain, divided by $2^{j_0+1}$, is an integer. At each
higher index j below s, choose $u_j$ of the same parity as that
remaining quotient, nearest the real value that would give the
desired $Cc_j$ in the triangular equation. The error in $Cc_j$ is
at most $2^j$. Subtract $u_j$ from the quotient and halve it. At s
set $u_s$ equal to the final quotient. The gain is exact. For
$j>j_0$ the error in $b_j$ is $O_s(n^{(s-j)/2}/C)=o(1)$.
The limit objective is coercive, so a minimum exists. This proves
the matching upper bound.

## Certifying the one percent exponent

For $2\le s\le10$ we use the following rational lower bounds on
$D_{q-1}/D_q$, rounded down. Each entry suffices to show that one
cannot dispense with the last correction at the one percent target.

| s | Bound | Exponent q |
|---:|---:|---:|
| 2 | 1.128926 | 1 |
| 3 | 1.365165 | 1 |
| 4 | 1.079466 | 2 |
| 5 | 1.205285 | 2 |
| 6 | 1.059343 | 3 |
| 7 | 1.148058 | 3 |
| 8 | 1.048155 | 4 |
| 9 | 1.117831 | 4 |
| 10 | 1.040937 | 5 |

Use the common unnormalized half-line measure
$d\mu=e^{-x^2/2}\,dx$ on $x>0$. For the upper bound on the full
minimum choose a monic polynomial $x^{s\bmod 2}\prod(x^2-r_i^2)$
with q positive rational roots and integrate its absolute value
against this measure. For the restricted lower bound use a separate
sign function g taking values $\pm1$ with q rational switches and
positive final sign. Put $I_j=\int H_jg\,d\mu$. For
$U=\int|Q|\,d\mu$ where $Q=H_s+\sum_{j\in J}b_j H_j$ and
$J=\{s-2,s-4,\ldots,2+(s\bmod2)\}$, one has
$$
  U\ge I_s-\sum_{j\in J}|b_j|\,|I_j|.
$$
The set J is empty when q is one. To bound the other coefficients,
write $b_s=1$ and $b=2+(s\bmod2)$. The identity
$\mathbb E[H_j(Z)e^{itZ}]=(it)^je^{-t^2/2}$ follows by the generating
function. Hence $|\sum b_j(it)^j|\le e^{t^2/2} U$ since
$\mathbb E|Q(Z)|=\sqrt{2/\pi}\,U$. Divide by $(it)^b$. The result
is a degree q−1 polynomial in $-t^2$. Lagrange interpolation at
$t=1,\ldots,q$ supplies explicit bounds $|b_j|\le M_j U$ using
$e<3$ and absolute values of the cardinal coefficients. Therefore
$U\ge I_s/(1+\sum_{j\in J}M_j|I_j|)$. This includes all errors in
the near-orthogonality of the proposed sign function.

The [witnesses](../results/gaussian-witnesses.json) were found by
floating-point root searches. The [verifier](../verification/gaussian.py)
uses exact rational arithmetic on their recorded decimals. It evaluates
each integral by the antiderivative $-H_{j-1}(x)e^{-x^2/2}$ for
$j\ge1$, with Taylor enclosures for the exponential and the area
when $j=0$. It uses Machin's identity and integer square roots
for the total mass. No true optimizing root needs to be located.
The [bounds](../results/gaussian-bounds.json) are one-sided.
Some higher-degree exploratory root fits did not converge. No
one percent exponent is claimed beyond the certified range. The
hierarchy and critical-scale formula apply at any fixed s.
