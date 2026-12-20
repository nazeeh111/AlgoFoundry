# Losing the second sample breaks a uniform precision law

This is an analytic prediction for the [one-proposal project](rounding-plan.md).
It was derived while designing the missing-sample task, before running
either new family beyond the small component fixtures. The trained
policies did not derive it. Earlier results cover [differentiation](bit-law.md)
and [predicting exterior values](forecast-law.md) on complete grids.

## Two exact answers at large widths

Observe a polynomial on the sites $0,2,3,\ldots,N$ and recover its
value at 1. Require exactness through degree $k=N-1-s$, leaving s
free coefficients. Each observation has independent unknown error
bounded in absolute value by one. Write $R_N$ for the least possible
sum of absolute coefficients over all real formulas. Let $a_N$ be
the least $a\in\mathbb Z_{\ge0}$ permitting an integer numerator over
$C=2^a$ with noise at most $1.01R_N$.

With **two extra observations** ($s=2$), for all sufficiently large
integer r,

$$
 \boxed{a_{2^r+4}=2r-1,\qquad
        a_{3\cdot 2^r+4}=\lceil 5r/2\rceil+4.}
$$

The lower and upper limits of $a_N/\log_2 N$ are 2 and $5/2$.
The ratio $a_N/\log_2 N$ tends to $5/2$ on a set of natural density one.
We give the full limiting fraction of widths meeting a specified bit
budget. The assertions are asymptotic and the integer part of a
coefficient can be large. The real optimum itself grows exponentially.

For three extra observations the same lower and upper exponents,
and the density-one exponent, apply. For $4\le s\le10$ every width
obeys a single law,

$$
 a_N=(1+\lfloor s/2\rfloor)\log_2 N+O_s(1).
$$

We assume equal absolute error bounds throughout this calculation.
There is no claim here for missing positions other than site 1.

## A coefficient tied to the denominator

Let $P(z)$ be the integer prediction numerator, with coefficient at
site 1 equal to zero. Use the augmented polynomial

$$
 B(z)=Cz-P(z)=(1-z)^{N-s}Q(z).
$$

The factorization expresses the vanishing of binomial moments through
degree k. We have $\deg Q\le s$, $[z]B=C$ and
$\|B\|_1=C+\|P\|_1$, where the norm sums absolute coefficients.
Division by the monic factor up to sign preserves integrality, so any
integral Q satisfying the displayed coefficient restriction suffices.
The real problem allows real Q. The real solution can be approximated
by dyadic formulas at each fixed N, since the coefficient of $[z]Q$
in $[z]B$ is one and the remaining entries can be rounded freely.

Write

$$
 Q(z)=\sum_{i=0}^s u_i(1+z)^i
     =\sum_{j=0}^s b_j(1-z)^{s-j}(1+z)^j .
$$

The u coordinates are integers for integer Q and
$2^s b_j=\sum_{i\le j}2^i\binom{s-i}{j-i}u_i$. Put $h=N-2s>0$
and $A=-C/h$. Differentiating at zero gives

$$
 -C=hQ(0)+S,\qquad
 S=\sum_{i<s}(s-i)u_i=2\sum_{j<s}(s-j)b_j.
$$

This follows also from $S=sQ(0)-Q'(0)$. The integer S must be
congruent to $-C$ modulo h. More strongly, one can choose
$u_0,\ldots,u_{s-2}$ and **any** such S independently. The coefficient
of $u_{s-1}$ in S is one, and the coefficient of $u_s$ in $Q(0)$
is one. Both remaining coordinates are then integral and unique.

## Scaling and compactness

Use the binomial-polynomial identity and norm convergence proved
in the [derivative law](bit-law.md) with N in place of n. Define

$$
 \beta_j=N^{(s-j)/2}b_j/A,\qquad
 \frac{\|B\|_1}{|A|2^N N^{-s/2}}
   =\mathbb E\left|\sum_j\beta_j F_{N,j}(Z_N)\right|.
$$

The norms converge uniformly on bounded coefficient sets to
$\mathbb E|\sum_j\beta_j H_j(Z)|$, with Z standard normal and H
the probabilists' Hermite polynomials. Bounded normalized cost implies
bounded coefficients. Conversely, for any bounded first s scaled
entries, the equation
$b_s=A-\sum_{j<s}(1+2(s-j)/h)b_j$ forces $\beta_s\to1$.
Averaging by parity in the limit gives
$R_N\sim 2^N N^{-s/2}D_q/h$, where $q=\lfloor s/2\rfloor$ and
$D_q$ is the minimum Gaussian norm with leading term $H_s$.
The subtracted C in the augmented norm is negligible after scaling.

For any sequence meeting the one percent tolerance, bounded cost
requires $C=\Omega_s(N^{q+1})$ when $2\le s\le10$. Otherwise, on a
subsequence with $C=o(N^{q+1})$, all $b_j$ for $j\le s-2q$ tend
to zero. They belong to $2^{-s}\mathbb Z$ and hence eventually
vanish. The limiting norm is at least $D_{q-1}$ by parity, violating
the [certified strict gap](../results/gaussian-bounds.json).
There is a second necessary condition. Write
$\Delta_h(C)=\min_{m\in\mathbb Z}|C-hm|$. The equation for S gives

$$
 \Delta_h(C)\le|S|=O_s(C/(h\sqrt N)).
$$

In particular $h=3\cdot 2^r$ and growing feasible dyadic gains
force $\Delta_h(C)=h/3$ for all sufficiently large r, giving the
additional lower bound $\Omega_s(N^{5/2})$.

For an upper bound, choose Gaussian minimizing coefficients of the
same parity as s. Set all $u_i$ below $s-2q$ to zero and round
successive $u_i$ through $s-2$ to the nearest integer giving the
desired $b_i$. The triangular equation incurs at most $2^{i-s-1}$
error in each $b_i$, or $O_s(hN^q/C)$ in scaled units. Choose S of
least absolute value in its required class. Whenever the earlier
scaled entries are bounded,

$$
 \beta_{s-1}=-\frac{h\sqrt N}{2C}S+O_s(N^{-1/2}).
$$

Choose $C$ the first dyadic gain at least
$K\max(N^{q+1},N^{5/2})$. For large fixed K all coefficient errors
are $O_s(1/K)+o(1)$ because $\Delta_h(C)\le h/2$. By continuity
and the positive one percent margin, this suffices. When $h=2^r$
one can use the first dyadic gain at least $KN^{q+1}$ since S can
be zero. Together these estimates give the stated uniform law and
the two exponents for $s=2,3$.

## A two-parameter limit for two free coefficients

Specialize to $s=2$ and define

$$
 \tau_N=\frac{hN}{4C},\qquad
 \eta_N=\frac{h\sqrt N}{2C}\Delta_h(C).
$$

Suppose $(\tau_N,\eta_N)\to(\tau,\eta)$ with both limits finite.
Put $G_\tau=\tau\mathbb Z$ if $\tau>0$ and $G_0=\mathbb R$.
The least normalized augmented cost converges to

$$
 L(\tau,\eta)=\min_{a\in G_\tau}
 \mathbb E|Z^2-1+a+\eta Z|.
$$

Indeed $\beta_0=-\tau_N u_0$. Bounded costs force any limit of this
coefficient to lie in $G_\tau$. The preceding identity for
$\beta_{s-1}$ gives $\liminf|\beta_1|\ge\eta$ on a bounded
subsequence. At fixed a the Gaussian norm is an even convex function
of that linear coefficient, hence nondecreasing in its magnitude.
This gives the lower bound. Conversely choose $u_0$ so that
$-\tau_N u_0$ tends to the desired a, and then choose S of least
magnitude. The two choices are compatible. Every subsequential
limit has $|\beta_1|=\eta$, $\beta_2=1$ and the same objective.
This proves convergence. The real cost in the same units tends to
$L(0,0)$.

Let $F(t)=L(0,t)$. Partial minimization of a jointly convex function
makes F convex. Reflection makes it even. For $t>0$,

$$
 \mathbb E|Z^2-b+tZ|=\mathbb E\max(|Z^2-b|,t|Z|).
$$

Equality with $F(0)$ would require b to be the unique median of
$Z^2$, a strictly positive number. On a neighborhood of $\sqrt b$
the second term strictly dominates. Thus $F(t)>F(0)$, and
convexity implies strict increase on $[0,\infty)$. Since
$F(t)\ge t\mathbb E|Z|$, there is a unique
$t_*>0$ with $F(t_*)=1.01F(0)$.

## Rational inequalities and the two integer formulas

The [standalone calculation](../verification/missing_constants.py)
proves
$0.19<t_*<0.21$ and
$$
 \mathbb E|Z^2-1/2| < 1.01 F(0)
     < \min(1,\mathbb E|Z^2-1|).
$$
For the first pair of bounds it encloses r solving
$\Pr(-r-t/2<Z<r-t/2)=1/2$. The endpoints
$l=-r-t/2$ and $u=r-t/2$ delimit the sublevel set at the median
of $Z^2+tZ$. With $\phi$ the standard normal density, integrating
by parts gives $F(t)=2((u+t)\phi(u)-(l+t)\phi(l))$.
All exponential and area comparisons use alternating series on
$[0,1]$. Square roots are enclosed by integer arithmetic and the
Gaussian mass uses Machin's identity.

For $h=2^r$, taking $a=2r-1$ gives limiting $(\tau,\eta)=(1/2,0)$.
The constant correction of $1/2$ suffices. One bit earlier gives
$(1,0)$. The unconstrained optimal correction is one minus the
median of $Z^2$, strictly between zero and one. Convexity therefore
reduces the integer choice to zero or one, both ruled out above.

For $h=3\cdot 2^r$ take $a=\lceil5r/2\rceil+4$. Then $\tau_N\to0$.
The largest limiting $\eta_N$ over the two parities is
$3\sqrt3/32<0.19$. One bit earlier the **smallest** limit is
$3\sqrt6/32>0.21$. These strict inequalities give the two eventual
equalities, since doubling a numerator preserves feasibility at the
next depth.

## How often is a bit budget enough?

Take integer X tending to infinity. Draw h uniformly from the integers
in $[X,2X)$, set $N=h+4$ and choose a common dyadic C along any
sequence where $C/X^{5/2}\to c\in(0,\infty)$. Then

$$
 \lim \Pr(2^{a_N}\le C)=
 \int_1^2\min\{1,4t_*c\,x^{-5/2}\}\,dx .
$$

Here $\tau_N$ tends uniformly to zero and
$\eta_N=(h/X)^{5/2}\operatorname{dist}(C/h,\mathbb Z)/(2c)+o(1)$.
The limit above therefore follows from uniform distribution of the
pair $(h/X,\{C/h\})$ on the unit-area rectangle, since the equality
boundary has area zero. For clarity, outside any strip of fixed
positive width in the limiting parameter around $t_*$ the limiting
acceptance decision holds uniformly. Any exception would have a
convergent parameter subsequence contradicting the two-parameter
limit. Monotonicity in dyadic depth converts acceptance to the stated
probability.

Here is an elementary exponential sum argument for that distribution.
Fix any subinterval of $[1,2]$ and a nonzero integer m, positive by
conjugation. Write $f(h)=mC/h$. The first differences
$d_h=f(h+1)-f(h)$ increase, with total variation $O_m(X^{1/2})$
and successive separation comparable to $X^{-1/2}$ for fixed m and c.
Discard those within $\delta=X^{-1/4}$ of an integer. There are at
most $O_m((1+X^{1/2})(1+\delta X^{1/2}))=O_m(X^{3/4})$
such terms. On each remaining run between consecutive integers let
$z_h=\exp(2\pi i f(h))$. Sum the identity
$$
 z_h=(z_h-z_{h+1})/(1-\exp(2\pi i d_h)).
$$
The reciprocal factor has magnitude and total variation
$O(1/\delta)$ on a run, since its real part is constant and its
imaginary part is a monotone multiple of the cotangent.
Summation by parts gives $O(1/\delta)$ per run. There are
$O_m(X^{1/2})$ runs, giving $O_m(X^{3/4})=o(X)$ overall. Constants
may depend on c. The Fourier criterion for uniform distribution on
each subinterval now gives the joint assertion.

For $s=2$ or 3 the density-one exponent follows even just from
the necessary bound on $\Delta_h(C)$, the uniform upper bound and
the same distribution argument. Take $N=h+2s$ and the first dyadic
C at least $\epsilon X^{5/2}$. On every subsequence there is a
further subsequence with limiting ratio in $[\epsilon,2\epsilon]$.
If the least gain is below $\epsilon X^{5/2}$ then this C is feasible,
requiring $\operatorname{dist}(C/h,\mathbb Z)=O_s(\epsilon)$.
Thus the limiting upper fraction is $O_s(\epsilon)$.
Let $\epsilon$ tend to zero. Decomposing initial integer intervals
into successive half-width bands converts the vanishing exceptional
fraction on a doubling band into natural density zero for any fixed
exponent deficit. Taking a diagonal sequence of decreasing deficits
gives convergence on a density-one set.

A stronger statement with bounded additive error fails. For $s=2$,
fix any $B>0$ and take the greatest dyadic gain no larger than
$2^{-B-1}X^{5/2}$. Every sequence of X has a subsequence on which
$C/X^{5/2}$ tends to a positive constant. The limiting accepted
fraction there is strictly positive. On the band $N=h+4>X$ each
such success gives $a_N<(5/2)\log_2 N-B$. A density-one set
cannot omit a fixed positive fraction of infinitely many such bands.
