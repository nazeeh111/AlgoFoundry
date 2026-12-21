# A period of nine and sharp jumps between neighboring widths

The [missing sample problem](missing-law.md) has a pointwise effect
which its limiting distribution does not display. One extra sample
can change the least acceptable denominator by an unbounded factor.
Here the reproduction degree is always N minus three. Increasing the
number of observations also increases the degree.

For example the minima at widths **1,536, 1,537 and 1,538 are
27, 20 and 27 bits**. A difference of seven bits means a factor
of 128 in the common denominator. This observed triple prompted the
[new test](window-plan.md) and the following derivation. The result
is an analysis of the problem family, independent of neural training.

## Local law

Let r be an integer, $X=2^r$, $\sigma=(-1)^r$, $m=\lfloor r/2\rfloor$,
$N=3X+4+\ell$, and $b=\ell-3\sigma$.

**For every $r\ge20$ and integer $|\ell|\le\max(4,X^{1/4}/10)$**
the following table gives the exact minimum number $a_N$ of
fractional bits. Remainders modulo three are taken in $\{0,1,2\}$.

| b modulo nine | $a_N$ |
|---|---|
| 0 | $2r+2$ |
| 3 or 6 | $\lceil 5r/2\rceil+4$ |
| $\pm 2^t$ for $0\le t\le2$ | $2r+m+3+((-m-t)\bmod 3)$ |

Thus the depth is periodic with period nine on an expanding window.
Exactly one residue in nine has the smaller exponent. The statement
is local. Over all widths the smaller exponent has density zero.

**Proof.** Set $h=N-4$. For $C=X^2 2^j$, $j\ge0$, long division gives
$$
 \frac Ch=2^j\left(\frac{X-\sigma}{3}-\frac b9+\frac{\ell^2}{9h}\right).
$$
The first term in parentheses is integral. Use the [finite comparison](wide-certificate.md)
with $e=1/\sqrt N$, $\tau=hN/(4C)$ and
$\eta=h^2\sqrt N\,\operatorname{dist}(C/h,\mathbb Z)/(2C)$.

Write $p=r-2m$ and $j=m+k$. If the quadratic remainder is omitted,
the phase is $\eta_0$ times a common factor,
$$
 \eta_0=\frac{\sqrt{3\cdot2^p}}{2^{k+1}}\,
              \operatorname{dist}(2^{m+k} b,9\mathbb Z),\qquad
 \lambda=\left(\frac h{3X}\right)^2\sqrt{\frac N{3X}}.
$$
Distance to the integers is one-Lipschitz. Hence
$$
 |\eta-\lambda\eta_0|\le \frac{h\sqrt N\,\ell^2}{18X^2}<.0046 .
$$
The same absolute error bound holds for $j=2$. Indeed
$|\ell|/X\le4/2^{20}$, $\ell^2/\sqrt X\le1/64$,
$e<.000565$ and $.99999<\lambda<1.00001$.

When b is divisible by nine take $j=2$. Then
$.5624<\tau<.5626$ and $\eta<.0046$. Take v nearest $-C/h$,
$\alpha=\tau$, so $w=C+(N-3)v-1$. In the finite quadratic identity
$|t|<.0053$ and $|d-1|<.000004$. The Gaussian minimizer
$\alpha(0)$ is between .544 and .546 from the median bracket in the
[constant check](../verification/missing_constants.py). The density
of $Z^2$ is below one for $Z^2$ between .437 and .456. As in the
quadratic Taylor bound used to prove (4) in the finite comparison,
$$
 G(\tau,0,1)\le F_0+.019^2,\qquad
 G(\tau,t,d)\le F_0+.019^2+.0053+2(.000004).
$$
The last three terms plus $33/N$ sum to less than $.00857<.01 F_0$.
Using the normal error $15/N$, real lower bound $F_0-17/N$ and
$H<1/N$ proves acceptance. At the preceding gain $2\tau>1$,
which proves rejection.

When three divides b exactly once, take $k=4+p$.
The distance in $\eta_0$ is three at both this k and $k-1$.
The current ideal phase is at most $3\sqrt3/32$, the preceding
one at least $3\sqrt6/32$.

Otherwise write $b\equiv\pm2^t$ modulo nine. The distance cycles
through 1, 2 and 4 according as $m+k+t$ has remainder 0, 1 and 2
modulo three. The table takes the first $k\ge3$ giving remainder zero.
At that k the ideal phase is at most $\sqrt6/16$. One step earlier
the distance is four and the ideal phase is at least $\sqrt3/8$,
since $k\le5$.

In both nonzero cases the current $\eta_0<.1625$ and the preceding
$\eta_0>.2165$. At the proposed depth $\tau<.00028$. The two
bounds on $\lambda$ and on the phase remainder therefore imply
(4) for the proposed depth and (3) for the preceding one.
[Integer arithmetic](../verification/window.py) checks the constants,
including all six possible powers of two modulo nine. This completes
the proof.

## Exact neighboring differences

Set $N_0=3\cdot2^r+3(-1)^r+4$. The table and the
[finite certificates](central-band.md) give, for **every $r\ge9$**,
$$
 a_{N_0}=2r+2,\qquad a_{N_0-1}=a_{N_0+1}
   = 2r+3\left\lceil\frac{\lfloor r/2\rfloor}{3}\right\rceil+3 .
$$
Indeed the old observation at r=9 supplies the first triple.
The ten subsequent triples use the independently checked finite
calculations, and the theorem applies from 20 onwards. At r=8 the
actual depths are 22, 18 and 22, whereas the formula would require
25, 18 and 25. This identifies the sharp starting index for the
triple. In particular both signs of the extremal jump occur,
$$
 \limsup_{N\to\infty}\frac{a_{N+1}-a_N}{\log_2 N}=\frac12,\qquad
 \liminf_{N\to\infty}\frac{a_{N+1}-a_N}{\log_2 N}=-\frac12 .
$$
The upper bounds on the magnitudes follow from
$2\log_2N-O(1)\le a_N\le(5/2)\log_2N+O(1)$ at every width.
The three-width construction attains both bounds to leading order.

## Why a fourth root appears

The mechanism extends beyond the period-nine example. Fix a positive
odd integer D, a constant K and a margin $\varepsilon>0$. Take
$h=DX+\ell$, $|\ell|\le K X^{1/4}$, $X=2^r$, and $N=h+4$.
Call an offset aligned when $\ell\equiv DX\pmod{D^2}$, and put
$$
 u=\ell^2/(2\sqrt{D X}).
$$
Uniformly as r grows, the following statements hold away from the
transition. The implicit constants may depend on $D,K,\varepsilon$.

* Aligned offsets with $u\le t_*-\varepsilon$ have $a_N=2r+O(1)$.
* All unaligned offsets, and aligned ones with $u\ge t_*+\varepsilon$,
  have $a_N=(5/2)r+O(1)$.

Indeed
$$
 C/h=2^j\left(\frac{DX-\ell}{D^2}+\frac{\ell^2}{D^2h}\right)
 \quad\text{for } C=X^2 2^j.
$$
For aligned offsets and fixed j, the nearest integer is given by
the first summand for large r. The exact phase is then
$h\sqrt N\,\ell^2/(2D^2X^2)=u+o(1)$ uniformly.
Choose a sufficiently large fixed j to make the grid correction
in (4) smaller than the margin. The universal lower bound completes
the first claim.

For the second claim choose $j=\lfloor r/2\rfloor-L$ for a large
fixed integer L. The remainder term after multiplication by $2^j$
is at most $O_{D,K}(2^{-L})$. For aligned offsets keep this below
one half and apply (3) to the same phase as before. For unaligned
offsets the first summand remains at distance at least $1/D^2$
from an integer since D is odd. Keep the remainder below
$1/(2D^2)$. The phase is then bounded below by a positive constant
depending only on D times $2^L$. Increase L if necessary and apply
(3). The universal upper bound proves the second claim. No
classification at exact equality with $t_*$ is asserted.

Even at D=1 the window of uniformly cheap offsets cannot be enlarged
to arbitrary constant multiples of $X^{1/4}$. Take $r=4j$,
$\ell=2^j$. At $C=X^{5/2}$ the remainder in the last display,
including its power-of-two multiplier, is $X/h\to1$. At half this
gain it tends to one half. Thus the current phase tends to zero and
the previous phase tends to one half. Since the step tends to zero,
(3) and (4) give $a_{X+2^j+4}=10j$ for all sufficiently large j.
