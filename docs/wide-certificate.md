# A minimum-depth certificate that need not expand the filter

This note strengthens the [missing-value result](missing-law.md) for
site one, unit errors, two extra observations and one percent excess.
Use the [rank algorithm](missing-algorithm.md) when this faster test
abstains. The calculation described here can certify the exact minimum
and a two-integer representation of a filter in time polynomial in
the bit length of N on a set of widths of natural density one. The
time refers to **design in compressed form**. It excludes reading the
N observations, expanding the coefficients and applying the filter.

## A finite identity

Put $h=N-4$, $e=1/\sqrt N$, $\kappa=(N-2)/h$,
$c=\kappa N/(N-1)$, and $C=2^a$. As before use
$$
 Cz-P(z)=(1-z)^{N-2}\left(v+(C+(N-2)v)z+wz^2\right)
$$
and $S=-C-hv$. In the coordinates from the asymptotic proof,
$u_0=w-C-(N-3)v$. Use
$$
 \tau=\frac{hN}{4C},\quad \alpha=-\tau u_0,\quad
 \delta=\frac{h\sqrt N}{2C}(C+hv),\quad t=\delta-2e\alpha,\quad
 d=\frac{N+\alpha}{N-1}-ce\delta
   =\frac{N}{N-1}(1-\alpha/h)-cet .
$$
Thus $\alpha$ and $\delta$ can be chosen independently, over the
reals or over their respective integral progressions. The least
possible $|\delta|$ for integral v is
$\eta=h\sqrt N\operatorname{dist}(C,h\mathbb Z)/(2C)$.
Choose v nearest $-C/h$ to attain it.

Let W be the normalized sum of N independent uniform signs.
The augmented norm scaled by $hN/(C2^N)$ is exactly
$$
 J(\alpha,\delta)=\mathbb E|\alpha+tW+d(W^2-1)|.
$$
Indeed the first three scaled binomial polynomials are $1,W$ and
$N(W^2-1)/(N-1)$. Substituting $4b_0=u_0$,
$4b_0+2b_1=S$ and $b_2=v-b_0-b_1$ gives the identity.
Denote the real minimum of J by R and put $H=hN2^{-N}$.
The acceptance condition is precisely
$$
 J\le 1.01 R-0.01 H.
$$
The small correction matters. The noise bound for P excludes the
missing coefficient C. For $N\ge4096$, $0<H<1/N$.

## Explicit error for an absolute quadratic

Write $G(\alpha,t,d)=\mathbb E|\alpha+tZ+d(Z^2-1)|$ for Z standard
normal. For $N\ge4096$, $|\alpha|\le1$, $|t|\le2$ and
$0.96\le d\le1.04$,
$$
 |J-G|\le 15/N. \tag{1}
$$
Here and below the displayed decimals are exact rationals.

**Proof.** Both signed expectations equal $\alpha$. It suffices to
approximate the negative part $g(x)=(d-\alpha-tx-dx^2)_+$ and
double the error. If the quadratic has no positive part the error
vanishes. Otherwise g has two kinks and Lipschitz constant
$L=\sqrt{t^2+4d(d-\alpha)}<4$. Solve
$f'(x)-xf(x)=g(x)-\mathbb E g(Z)$ by the bounded normal Stein
solution. Use $\|f'\|_\infty\le L$, $\|f''\|_\infty\le2L$ from
[Ross, Lemma 2.5, part 2](https://arxiv.org/pdf/1109.1880#page=9).
The second bound holds almost everywhere and $f'$ is locally
absolutely continuous by the equation.

Let Y omit one summand of W, retaining the divisor $\sqrt N$.
For any function b use $T_y(b)$ for the mean of its values at
$y\pm e$ minus its average on the interval. Exchangeability gives
$$
 \mathbb E[Wf(W)]=
 \mathbb E \frac{f(Y+e)-f(Y-e)}{2e},\qquad
 \mathbb E g(W)-\mathbb E g(Z)=\mathbb E T_Y(f').
$$
For twice differentiable b with bounded second derivative, integration
by parts gives $|T_y(b)|\le e^2\sup|b''|/3$ on the interval.
The same holds for absolutely continuous first derivatives.
Since $(xf)''=2f'+xf''$ and $\mathbb E|Y|\le1$, the contribution
of $xf$ is at most $2L(2+e)e^2/3$.

For g the second derivative between kinks is either $-2d$ or zero.
Each kink contributes an upward jump L in the derivative.
The integration kernel for the second derivative at $y+u$ is
$(e^2-u^2)/(4e)$ on $[-e,e]$. Thus $T_y(g)\ge-2de^2/3$.
For a fixed kink only one possible atom of Y can give strictly
positive kernel, since the spacing is $2e$. The largest atom has
mass at most e. In fact $\binom{2m}m/4^m\le1/\sqrt{2m+1}$
by induction, and the odd case follows by multiplying by
$(2m+1)/(2m+2)$. Consequently $\mathbb E T_Y(g)\le Le^2/2$.
Adding both estimates and doubling gives (1), since
$2(8(2+1/64)/3+2)<15$.

## The price of the real optimum

Use $F(u)=\min_b G(b,u,1)$, $F_0=F(0)$ and the positive root
$F(t_*)=1.01F_0$. Let $r(u)$ give normal probability one half
to $(-r-u/2,r-u/2)$. The unique minimizing b equals
$\alpha(u)=1+u^2/4-r(u)^2$. Differentiation at the median gives
$$
 F'(u)=2\{\phi(r-u/2)-\phi(r+u/2)\}.
$$
Indeed the mass equation has strictly positive derivative in r.
In differentiating the minimized absolute moment, the derivative in b
vanishes and the roots have probability zero. For $0\le u\le1/4$,
$r(0)\le r(u)\le r(0)+u/2$ by symmetry and interval inclusion.
Both arguments of the density are in $[.54,.94]$ since
$.67<r(0)<.68$. Here $2x\phi(x)>1/4$. Integrate twice and use
convexity for larger u to get
$$
 F(u)\ge F_0+\tfrac18\min(u^2,|u|/4).
$$

For all $N\ge4096$,
$$
 F_0-17/N\le R\le F_0+17/N. \tag{2}
$$
For the upper bound take $\alpha=\alpha(0)$ and $t=0$.
Then $|d-1|\le1/(N-1)$ and $\mathbb E|Z^2-1|\le\sqrt2$,
so (1) suffices. In particular the optimum and the acceptance bound
are less than one. For any row with $J\le1$, expectation gives
$|\alpha|\le1$. Pairing W and $-W$ gives $|t|\mathbb E|W|\le1$.
Interpolation between the first and fourth absolute moments using
$\mathbb E W^2=1$, $\mathbb E W^4\le3$ gives $|t|\le\sqrt3<2$.
Consequently $0.96\le d\le1.04$.

Now $G\ge dF(t/d)$ and
$d\ge1-4/(h(N-1))-1.01 e|t|$. When $|t|\ge d/4$ the term
$|t|/32$ in the bound for $dF(t/d)$ pays the linear loss.
Otherwise completing a square costs at most
$2d(1.01 F_0)^2/N$. Together with $4F_0/(h(N-1))$ this is
less than $2/N$ as $F_0<.858$. Apply (1) to prove (2).

## Two finite rejections

For $N\ge4096$, if $\tau>1$ the only possible $\alpha$ for an
acceptable formula is zero. Reflection gives
$G\ge d\mathbb E|Z^2-1|>.96\cdot .967$.
Equations (1) and (2) rule this out.

For $N\ge65536$, a second sufficient rejection condition is
$$
 \eta\ge t_*+6e+500/N. \tag{3}
$$
Put $\mu=F'(t_*)$ and $\nu=F(t_*)-t_*\mu$.
The [rational check](../verification/wide.py) encloses
$.2000<t_*<.2001$ and $.54<\alpha(t_*)<.56$.
In particular $.67<r(t_*)<.69$. The formula for the derivative
gives $\mu\ge2\phi(\sqrt{r^2+t_*^2/4})rt_*>.08$
by $\sinh(x)\ge x$. Also $0<\nu<1$ using $0<\mu<1$.
Convexity, evenness and the finite identity give
$$
 G\ge \nu d+\mu|t|\ge \nu+(\mu-1.01e\nu)|\delta|-2e\mu.
$$
Under (3) this exceeds $F(t_*)+33/N$ because
$4\mu>1.01\nu(t_*+6e)$ and $500(\mu-1.01e\nu)>33$.
Again (1) and (2) contradict acceptance.

## A constructive finite acceptance

For $N\ge65536$ take v nearest $-C/h$. Choose $\alpha$ on the
allowed grid within $B=\tau/2+1/N$ of $\alpha(t_*)$ and set
$w=C+(N-3)v-\alpha/\tau$. It suffices that $\tau\le.08$ and
$$
 \min\{.07,t_*-\eta-1.25e\}
 \ \ge\ 25\left(B^2+.32e+38/N\right). \tag{4}
$$
Indeed $.499\le\alpha\le.601$ and $|t|\le\eta+1.25e<t_*$.
At $t_*$ the Gaussian cost for $d=1$ increases by at most $B^2$
on moving the constant term. Its first derivative in that term is
zero at the optimizer and its second derivative is twice the density
of $Z^2+t_*Z$ at $1-\alpha$. That density equals
$(\phi(r-t_*/2)+\phi(r+t_*/2))/(2r)$ with
$r=\sqrt{1-\alpha+t_*^2/4}$ and is less than one throughout.
For fixed $\alpha$ the derivative in u of $G(\alpha,u,1)$ is
$2\int_{r-u/2}^{r+u/2} x\phi(x)\,dx$ with the corresponding
$r=\sqrt{1-\alpha+u^2/4}$. On $[.12,t_*]$ the integration
limits are between .52 and .84, so $2x\phi(x)>1/3$ and
the derivative is at least $1/25$. The function is even convex.
The gain on reducing u to $|t|$ is at least the left side of (4)
divided by 25, as $t_*-.12>.07$.

Finally $|d-1|\le1.61/N+1.01e t_*$, so changing d costs at most
$2.5/N+.32e$ by Cauchy–Schwarz. Applying (1) and (4) gives
$J\le F(t_*)-20.5/N\le1.01R-.01H$ by (2). This proves acceptance
with the stated integral pair.

## The exact starting points of the two progressions

For $h=2^r,\ r\ge13$, use $C=h^2/2$, $v=-h/2$, $w=v-1$.
Then $\delta=0$, $\alpha=\tau=.5+2/h$, $|t|\le1.01e$ and
$|d-1|\le1.51/N$. The [elementary integral check](../verification/missing_constants.py)
gives $G(.5,0,1)<.85829$. At $d=1$ and fixed $\alpha$ the derivative
in u on $[0,|t|]$ is at most u by the integral formula above, since
$2x\phi(x)\le1$ for positive x. Consequently
$$
 G\le .85829+2/h+(1.01e)^2/2+1.51\sqrt2/N
 \ <\ .85829+5/N.
$$
This suffices by (1) and (2). At half the gain the step exceeds one.

For $h=3\cdot2^r,\ r\ge16$, take $a=\lceil5r/2\rceil+4$.
Here $\Delta_h(C)=h/3$. The step is below .00056, and
$$
 \eta\le (3\sqrt3/32)\sqrt{1+4/h}<.1625,\qquad
 \eta_{\text{previous}}\ge3\sqrt6/32>.2296.
$$
Since $e<.00226$, the left side of (4) exceeds .034 and its
right side is below .024. Equation (3) holds one bit earlier.
These strict margins suffice for the entire infinite tail.

For the remaining finite widths we use two independent calculations.

* For $h=2^r$ up to $r=12$ and $h=3\cdot2^r$ up to $r=12$ the
  [original width calculation](missing-algorithm.md) gives the
  integer pair, the exact real vertex and the lower proof by convex
  projection and direct sorting.
* For $h=3\cdot2^r$ at $r=12,13,14,15$ the
  [finite calculation](../algofoundry/wide_finite.py) and
  [independent checker](../verification/wide_finite.py) use just a band
  around the center. The overlap at r=12 permits cross-checking.
  The reader uses the signed coefficient
  $r_i=(-1)^i[z^i](Cz-P)$, a linear form in $C,v,w$. It starts with
  negative signs on the entire row. The total coefficients with
  these signs are $2^{N-2}(1,N-3,-1)$. Correcting signs on the central
  band can be done by a short binomial recurrence. For an **upper**
  bound it also proves the omitted signs by the quadratic
  $N(N-1)r_i/\binom Ni$. For a **lower** bound, any signs in
  $[-1,1]$ suffice. At the chosen pivot where a coefficient is zero,
  adjust the sign or signs to annihilate w. This gives an affine
  minorant in v. Two opposite slopes give a real lower bound at
  their intersection. At the preceding gain two other slopes bound
  the two half-lines on opposite sides of a unit interval in v. Its
  open interior contains no integer. All comparisons subtract C
  from the augmented norm. The positions and slopes are verified
  afresh without assuming that the proposed pivot is a median.

The finite comparisons give $a_{260}=21$ and $a_{6148}=31$, whereas
the two predicted formulas at those indices would give 15 and 32.
All subsequent covered cases agree, and the tails above complete the
proof. Hence the first r from which equality holds for all later
integers is **9** for $2^r+4$ and **12** for $3\cdot2^r+4$.

## A fast partial algorithm, with a density-one guarantee

Use an interval of width at most $1/N$ for $\alpha(t_*)$ and
a shrinking interval for $t_*$. Select the nearest grid point to
the midpoint of the former. Replace $\sqrt N$ in the upper test by
$\lfloor\sqrt N\rfloor+1$, and in the lower test by
$\lfloor\sqrt N\rfloor$. Use $1/\lfloor\sqrt N\rfloor$ as an
upper bound for e in error terms. In (4) use the lower endpoint
for $t_*$ and in (3) use the upper endpoint. These changes all
preserve the claimed directions of implication.

Doubling C cannot increase $\eta$, because a doubled nearest
multiple of h is still a multiple of h. The acceptance test thus
changes monotonically from false to true. Search by bisection up to
$a=3\,\mathrm{bitlength}(N)+2$. At this ceiling $C\ge4N^3$,
$\tau\le1/(16N)$ and the rounded upper bound on $\eta$ is at most
$(\sqrt N+1)/(16N)$. These satisfy the conservative test for
$N\ge65536$. Report a minimum only if rejection at the preceding
depth is certified as well. The progression $h=2^r,\ r\ge13$
has a separate direct answer. No abstention implies infeasibility.

**Cost of the constant certificates.** All inequalities can be
checked with integers having $O(\log N)$ bits. Use
$p=\max(12,5+\lceil .302\,\mathrm{bitlength}(N)\rceil)$ decimal
places for the phase and five additional places for the radii.
The [reader](../verification/wide.py) checks proposed brackets for
$r(0),r(t_-),r(t_+)$ by strict mass comparisons at both endpoints.
It brackets the absolute moments by integration by parts as in the
[original argument](missing-law.md), cancelling the common
normalizer. The radius increases with the shift, so substituting
opposite endpoints in $1+t^2/4-r^2$ gives an interval for the
constant term. The reader explicitly checks its width.

At scale $D=10^{p+18+g}$, with g the number of decimal digits of p, every exponential series term at
$0\le x\le1$ is obtained by multiplying the previous absolute term
by $x^2/(2j)$ and rounding both ways. Multiply by $x/(2j+1)$ for
the integral. Once the upper term is at most one unit, the
alternating remainder is at most one unit too. The ratios are at
most $1/2$, so only $O(p)$ steps are needed. The absolute term
enclosure accumulates at most four units of width, and summing the
terms and bounding the integrals loses $O(p)$ units. Machin's
formula and integer square roots enclose the common mass. No use
of a floating-point special function need be trusted.

[The implementation](../algofoundry/wide.py) uses decimal Newton
iterations to suggest endpoints. The direct alternative uses nested
integer bisections, with $O(p)$ steps in each variable. For a
formal complexity bound it is enough to use this second procedure
alone. The mass for a proposed radius has derivative bounded away
from zero on the search interval. The derivative of F is likewise
bounded below near the root. Thus increasing p narrows the phase
and radius bracketing errors geometrically. The margin of $13+g$ decimal
places between radius steps and the integer working scale supplies
$O(\log p)$ guard digits so the $O(p)$-unit errors stay below one
hundredth of a radius step. A comparison unresolved at a trial point
only requires keeping that point inside a bracket spanning a constant
number of neighboring steps. The independent tests then accept
strict brackets. This gives a constructive polynomial bound in the
bit length, irrespective of the behavior of Newton iterations.

**How often is the minimum certified?** On $h\in[X,2X)$ restrict
attention first to dyadic gains $C$ between $\epsilon X^{5/2}$ and
$KX^{5/2}$, with fixed positive $\epsilon,K$. Include the adjacent
powers on both sides. There are a bounded number. At each such gain,
$\tau=O_\epsilon(X^{-1/2})$ and all conservatism of the phase tests
vanishes uniformly. A decision can be missing only in a shrinking
interval about $t_*$. Every sequence of bands has a subsequence on
which the normalized gains converge to positive limits. By the
[joint distribution result](missing-law.md), each limiting phase has
no atom at $t_*$. A union bound over the finite set of gains makes
the exceptional fraction tend to zero. No independence of the phases
at different gains is required.

Choose K sufficiently large for universal acceptance at the top.
The fraction with a smaller true optimum than the bottom gain is
$O(\epsilon)$ by the same distribution law. Outside those exceptions
the first certified acceptance is the true minimum and one bit
earlier has a rejection. Let $\epsilon$ tend to zero and sum over
successive doubling bands to obtain natural density one. The
worst-case cost of a total solver which calls the full median
algorithm on abstention remains a separate question. This argument
does not imply polynomial expected time for that fallback policy.
