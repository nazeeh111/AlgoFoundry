# A vanishing tolerance change can cost half the logarithm of the width

How stable is the bit depth if we hold **every observation, degree
and noise bound fixed**, and only change the allowed excess? Let
$a_N(\epsilon)$ be the least nonnegative number of fractional bits
for the [missing reading](missing-law.md) with excess at most
$\epsilon$ above the optimal real noise gain.

At $N=281474976713251$ the minimum is 102 bits for 1% excess and
121 bits for 0.9996% excess. The permitted ratio changed by just
four parts per million of the real optimum. The denominator grew
by a factor of 524,288. This comparison was prompted by an exposed
case with an inconclusive minimum. The [follow-up plan](sensitivity-plan.md)
fixed the altered tolerance before the new test. The
[original records](../results/compressed/critical-48-1.json)
and [standalone calculations](../verification/sensitivity.py)
allow both inequalities to be checked using integers. At precision
16 the earlier upper witness had far more slack than required for
the tighter test. The exclusion at 120 also holds for that test.
At precision 32, an independent exclusion at 101 and a feasible
102-bit witness certify the looser test. The first precise exclusion
does not extend to 1%.

There is an asymptotic result independent of this numerical example.
For positive sequences $\epsilon_N\le.01$ with $\epsilon_N\to.01$,
$$
 \sup_{(\epsilon_N)}\limsup_{N\to\infty}
 \frac{a_N(\epsilon_N)-a_N(.01)}{\log_2 N}=\tfrac12 .
$$
The supremum is attained by a sequence strictly below .01. A variant
with changes of order $N^{-1/4}$ attains at least $3/8$ in the same
normalization. We first derive the correction controlling the
transition itself.

## Which side of the nearest integer?

Use $h=N-4$, $e=N^{-1/2}$, $C=2^a$, $\tau=hN/(4C)$ and
$\delta=h\sqrt N(C+hv)/(2C)$ as in the
[finite comparison](wide-certificate.md). Let $J$ and R denote
the normalized augmented cost and its unconstrained real minimum.
Let $G(\alpha,t,d)$ be the corresponding absolute Gaussian moment,
$F(u)=\min_\alpha G(\alpha,u,1)$, $\alpha(u)$ its minimizing constant,
$F_0=F(0)$, and $F(t_*)=1.01 F_0$. Define
$$
 \mu=F'(t_*),\quad \nu=F(t_*)-t_*\mu,\quad
 \kappa=2\alpha(t_*)+t_*\nu/\mu .
$$
Rational enclosures give $.085636856872\le\mu\le.085636856873$,
$3.084047585082\le\kappa\le3.084047585519$ and
$.308052378889\le\mu\kappa/F_0\le.308052379000$.

For fixed signed phase $\delta=\sigma u$, with $u>0$ near $t_*$
and $\sigma\in\{-1,1\}$, let $M_\sigma(u)=\min_\alpha J(\alpha,\sigma u)$
over the **continuous** constant. Uniformly there,
$$
 M_\sigma(u)=F(u)-\sigma e A(u)+O(e^2),\qquad
 A(u)=2\alpha(u)F'(u)+u\{F(u)-uF'(u)\}.
$$
Thus the two signs have different costs at first order. Ignoring
this sign cannot give a uniformly accurate boundary at order e.

**Proof.** At the Gaussian minimum the quadratic in the normal
variable has two distinct real roots. In a neighborhood the
roots and the absolute integral are smooth by the explicit density
integral. The second derivative in the constant term is twice the
density at the median and is strictly positive. At the minimum the
derivatives of G in its last two arguments are $\sigma F'(u)$ and
$F(u)-uF'(u)$ by reflection and homogeneity. The finite identity gives
$t=\sigma u-2e\alpha$ and $d=1-e\sigma u+O(e^2)$ uniformly for
bounded $\alpha$.

For u in a small closed interval about $t_*$, taking the Gaussian
minimizing constant gives cost below one for large N. Any optimum
therefore has $|\alpha|\le1$. On that interval of constants the
finite-normal error is $O(e^2)$ and replacing t,d by $\sigma u,1$
changes G by $O(e)$. By uniqueness and compactness all minimizers
must be in the smooth neighborhood. There the unperturbed loss
above its minimum is bounded below by a positive multiple of
$(\alpha-\alpha(u))^2$. The linear perturbation changes by at most
$O(e|\alpha-\alpha(u)|)$ when moving the constant. Completing a
square costs $O(e^2)$. Evaluating at the unperturbed minimum gives
the reverse inequality. This proves the displayed formula. Rounding
$\alpha(u)$ to the nearest multiple of $\tau$ changes the upper
estimate by $O(\tau^2+e^2)$ uniformly as both parameters tend to
zero. This is the only extra restriction for a fixed integral v.

In the observed rather than augmented units the fixed-row optimum
divided by the unrestricted optimum is
$(M_\sigma(u)-H)/(R-H)$ with $H=hN/2^N$. Since $R=F_0+O(e^2)$
and H is negligible, the boundary for excess .01 satisfies
$$
 u=t_*+\sigma\kappa e+O(e^2).
$$
More precisely the allowed set of continuous signed phases is an
interval by convexity. It contains zero in its interior and is
bounded by the finite moment bounds. On both sides evaluating the
expansion at $u=t_*+\sigma\kappa e\pm B e^2$ with a sufficiently
large constant B gives opposite decisions because $\mu>0$.
An integral constant produces an additional transition uncertainty
of order $\tau^2$.

## The high-depth side of the transition

Put $X=2^r$, $m=\lfloor r/2\rfloor$, $h=X+\ell$, $N=h+4$ and
$\ell/X^{1/4}\to\sqrt{2t_*}$. At $C=X^2 2^j$ with $j\ge0$, the
integer $v=-2^j(X-\ell)$ has phase
$$
 u_N=\frac{h\sqrt N\,\ell^2}{2X^2}.
$$
This is positive and independent of j. All other phases differ by
multiples of $D_j=h^2\sqrt N/(2C)$. At $j=m$, $D_j$ is asymptotic
to $1/2$ for even r and $1/\sqrt2$ for odd r. Every other absolute
phase is eventually above .28. Such rows fail the one percent test
by the tangent argument of the finite rejection bound applied
to the individual phase. At $j=m+1$, taking the next row toward
a negative phase gives limiting magnitudes $1/4-t_*$ and
$1/(2\sqrt2)-t_*$, both strictly below $t_*$. The step $\tau$ tends
to zero. The finite comparison gives a strict margin at either
parity, including for any excess tending to .01.

Consequently, at excess .01, for a sufficiently large absolute B,
$$
 \begin{array}{ll}
 u_N>t_*+\kappa e+B e^2 &\Rightarrow a_N=2r+m+1,\\
 u_N<t_*+\kappa e-B e^2 &\Rightarrow a_N\le2r+m.
 \end{array}
$$
Indeed at $j=m$ the constant step is $O(e)$, so the rounding error
in cost is $O(e^2)$. The earlier test at just one dyadic denominator
also decides whether any lower one works. Equivalently the critical
positive offset in the polynomial equation for $u_N$ is shifted
by $\kappa X^{-1/4}/\sqrt{2t_*}+O(X^{-1/2})$ from
$\sqrt{2t_*}X^{1/4}$. This real displacement is generally much
smaller than one grid step. We make no claim about how often an
integer lies in that thin strip.

## Sharp sensitivity

Take $\ell$ to be a nearest integer to
$\sqrt{2(t_*-1/r)}X^{1/4}$ for all sufficiently large r. Then
$u_N=t_*-1/r+O(X^{-1/4})$. For the .01 test, $j=\lceil\log_2 r\rceil$
suffices eventually. The ideal gain in the normalized cost is
$\mu/r+o(1/r)$ while the error from rounding the constant and
the finite correction together are $o(1/r)$. In contrast, tighten
the tolerance by $1/r$. At $j=m$ the continuous row no longer
works because $F_0>\mu$ and the allowed cost drops by
$F_0/r+o(1/r)$. All other rows still fail. Thus for these same widths
$$
 a_N(.01-1/r)=2r+m+1,\qquad a_N(.01)\le2r+\lceil\log_2 r\rceil .
$$
Extend the tolerances to other widths with any strictly smaller
positive values approaching .01. The uniform bounds
$2\log_2 N-O(1)\le a_N(\epsilon_N)\le(5/2)\log_2 N+O(1)$
follow from the .01 lower bound and the uniform .005 construction
in the [compressed-objective proof](compressed-objective.md).
These give the upper limit $1/2$ for every such sequence.

For the power-scale variant let
$\ell=\lfloor\sqrt{2t_*}X^{1/4}\rfloor-1$. Then
$t_*-u_N$ is bounded above and below by positive constants times
$X^{-1/4}$, with upper constant 2 eventually. Taking
$j=\lceil r/8\rceil+B'$ for sufficiently large fixed $B'$ makes the
rounding cost smaller than the resulting gain. Tightening by
$2X^{-1/4}$ excludes the continuous optimum at $j=m$ because
$F_0>\mu$. Thus the asymptotic normalized difference is at least
$1/2-1/8=3/8$ along this sequence. This comparison does not prove
optimality of the latter constant under the faster rate.

## Frozen sign test

We compared two real profiles with **opposite** signed phases of
the same magnitude. These are continuous diagnostic problems. The
specified v need not be integral. With $N=2^r+17$ the table gives
bounds on $\sqrt N(M_- - M_+)/(2(R-H))$ in augmented units.
Equivalently it is the scaled difference in original observed norms
divided by twice their unrestricted real optimum. The magnitude is
$d/\sqrt N$, with d defined by the [plan](sensitivity-plan.md).
Every row uses p = 48 and independent signed verification. Endpoints
are rounded outwards.

| r | Lower | Upper |
|---:|---:|---:|
| 12 | .287589136656 | .287589136657 |
| 16 | .306999516679 | .306999516680 |
| 20 | .306672188234 | .306672188236 |
| 24 | .307855012599 | .307855012603 |
| 32 | .308048867935 | .308048867995 |
| 40 | .308051019808 | .308051020749 |
| 48 | .308052325341 | .308052340393 |
| 56 | .308052256854 | .308052497658 |

The direction agrees in eight of eight cases. The scaled differences
are not monotone. The phase magnitude is itself rounded down, and
multiplication by the square root of N eventually amplifies the
fixed-precision interval width. Expansion of the entire binomial row
and independent direct sorting at $r=12$ give the same printed
interval. For the analytic limit use
$d_N=\lfloor\sqrt N t_*\rfloor$. The uniform expansion and
$d_N/\sqrt N\to t_*$ give $A(t_*)/F_0$. For all eight measured
widths the decimal in the plan gives exactly the same integer as
both certified endpoints of $t_*$. The [review](../reviews/phase-review.md)
observed that the substitution cannot be extended indefinitely.
At exponent 120 the decimal gives 230672020574359138 while both
endpoints give 230672020574359139. The reader checks all nine
comparisons. Continuing the finite selection constant q instead
would give $A(q)/F_0$. No inference about the frequency of an
integer phase in the narrow transition region follows from this test.

[Generation](../bench/sensitivity.py) cost 9.15 process seconds
for setup and 28.23 for solving the profiles. Their combined
elapsed time was 563.37 seconds. The [verification](../verification/sensitivity.py)
took another 3.44 process seconds, 46.39 elapsed, including the
constants, the fixed-width contrast and the direct expansion.
The [records](../results/sensitivity-verified.json) encode interval
bounds in trillionths. Read each endpoint as an integer divided by
$10^{12}$. Recheck from the root with only the Python standard library.

```sh
python3 -I verification/sensitivity.py --out build/sensitivity-verified.json
cmp results/sensitivity-verified.json build/sensitivity-verified.json
```
