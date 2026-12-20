# How small can an integer difference formula be at any width?

Research note started during the [held-out panel](guard-freeze.md),
20 December 2026. This is an analytic follow-up. It was developed after
seeing the early stencil results. It is separate from both the learned
directions and the registered experiment. It makes no priority claim.

Let $P(z)=\sum_i x_i z^i=(1-z)^k Q(z)$ be an integer polynomial, with
$Q(1)=C\ne 0$. Taking the opposite sign changes no norm. The estimator

$$
  \frac{(-1)^k}{C h^k}\sum_i x_i f(ih)
$$

differentiates every polynomial of degree at most k exactly at zero.
Indeed, comparison at $z=\exp(t)$ gives the vanishing ordinary moments
and the signed moment $(-1)^k C k!$. On a polynomial plus independent
or correlated errors bounded pointwise by $\epsilon$, the maximum
absolute derivative error is exactly
$\epsilon\|P\|_1/(|C|h^k)$, where $\|P\|_1=\sum_i |x_i|$. Choose
the signs of the errors to align the terms. For a general smooth
function one must also count approximation error. The statements below
give no truncation or floating-point advantage. Integer coefficients
and specified gain are essential restrictions.

## A finite problem controls an unbounded one

Fix a prime p. Let $A_p(k)$ be the minimum coefficient norm at order k
over all finite widths and all integer gains indivisible by p. For the
formula produced by an upper bound, both the lower and the upper bound
also apply at **its own fixed gain**. Comparing raw norms at different
gains alone would give a misleading comparison of errors.

For $1\le d\le p-1$ minimize $\sum_{i=0}^{p-1}|y_i|$ subject to

$$
 \sum_i y_i=0,\qquad
 \sum_i \binom ij y_i\equiv0\pmod p\quad(1\le j<d),\qquad
 \sum_i \binom id y_i\not\equiv0\pmod p.
$$

Call the minimum $\lambda_{p,d}$. The choice $(1-z)^d$ shows that
a finite search up to $2^d$ suffices. Write $k=(p-1)t+d$ in this
convention, which puts a multiple of $p-1$ at $d=p-1$.

**Claim.** For fixed p and d as t grows,

$$
 \lambda_{p,d}\,p^t\ \le\ A_p(k)\
 \le\ \lambda_{p,d}\,p^t\left(1+O_p((t+1)^{-1/2})\right).
$$

The upper bound uses a width $O_p(k)$. Its exponent vector can be
constructed without searching widths. Constants can be large. For two,
the binomial already gives the exact answer $2^k$ by evaluating at
minus one. We give details for odd primes below.

### 1. Fold the coefficient vector into p bins

Write $[P]$ for the coefficient vector modulo $z^p-1$, so bin i receives
all coefficients at indices congruent to i. Folding cannot increase the
absolute sum. Put $\Phi=1+z+\cdots+z^{p-1}$. We have
$(1-z)^{p-1}=\Phi+pR$ with integer R and $R(1)=-1$, by the binomial
theorem. In the cyclic product $\Phi U=U(1)\Phi$. Consequently, as long
as one factor $1-z$ remains, we can replace every block $(1-z)^{p-1}$
by $pR$ inside a fold. This gives

$$
  [P]=p^t[(1-z)^d R^t Q].
$$

Reduction modulo p preserves the coefficients of orders below p in
the expansion about one, because $z^p-1$ vanishes to order p in that
arithmetic. The remaining fold therefore solves the finite problem.

Conversely, for any feasible y, set $Y=\sum y_i z^i$. In its expansion
in $u=1-z$, the constant vanishes and the entries of orders 1 to d−1
are divisible by p. Cancel each in turn by adding an integer multiple
of $u^{j-1}(z^p-1)$, which begins with $-pu^j$. This changes no fold
and changes no coefficient through degree d modulo p. The resulting
polynomial J has exact order d and admissible gain. This establishes
both the lower bound and the existence of a short lift of an optimal y.

Newton's identities on two populations of size $g<d<p$ imply
$\lambda_{p,d}\ge 2d$. Indeed, ordinary powers through g agree modulo p,
the denominators in the identities are invertible, and the two monic
root polynomials coincide. The populations in the p bins must then
coincide. For $d=p-1$ the row of p−1 ones and one entry $-(p-1)$
attains this bound. For d equal to one use one plus and one minus.
In particular, **for every gain indivisible by three** the lower
bound is $2\cdot3^j$ at order $2j+1$ and $4\cdot3^{j-1}$ at order
$2j\ge 2$.

### 2. Construct a polynomial with equally curved maxima

Given p distinct nonnegative integers $a_i$ representing each residue
once, define the product
$$
 V_a(z)=\prod_{i<j}(1-z^{|a_j-a_i|}).
$$
For $|z|=1$ its modulus is the absolute determinant of the Vandermonde
matrix on $z^{a_i}$. Hadamard's bound is $p^{p/2}$, attained at every
nonidentity p-th root. For the consecutive representatives this is
the complete maximum set. Orthogonality of the first two columns
forces the geometric sum to vanish.

A common maximum **height** is insufficient for matching the folded
norm. We also require the same second derivative of the log modulus
at every one of these maxima. The construction below equalizes it.
Let $c_i$ be the coefficients of $\Phi^2$ and take
$$
 m_h=\sum_i c_i c_{i+h},\qquad
 F(z)=\prod_{1\le h\le2(p-1),\ p\nmid h}(1-z^h)^{m_h}.
$$
Here $c_i$ is zero outside the coefficient range. The following two
properties explain the apparently large exponents.

* Independently in each residue class choose representative i with
  probability $c_i/p$. Each residue has total weight p. For $p\nmid h$
  the expected number of pairs at distance h is $m_h/p^2$. It follows
  that $|F|^{1/p^2}$ is the weighted geometric mean of $|V_a|$.
  This identity extends over zeros by continuity. Thus the order at
  one of F is $p^3(p-1)/2$, its maximum is $p^{p^3/2}$, and its
  only maxima on the circle are the nonidentity p-th roots. The
  consecutive representatives have positive probability.
* Extend to signed h, including zero and the multiples of p for this
  calculation. The Laurent polynomial with coefficients $m_h$ is
  $\Phi(z)^2\Phi(1/z)^2$. Its zeros of order four at the nonidentity
  roots imply that the sums of $h^2m_h$ over each residue class are
  identical. Apply $(z\,d/dz)^2$ and use finite Fourier inversion.
  At $\theta=2\pi j/p$ with $j\ne0\bmod p$ the second derivative of
  the log modulus of a factor is $-h^2/(4\sin^2(\pi jh/p))$.
  The zero residue is absent in F. Multiplication by j permutes all
  other classes, so the sum is strictly negative and independent of j.

Set $D=\deg F$, $N=p^3$ and
$$
 f(\theta)=p^{-N}|F(e^{i\theta})|^2.
$$
This is a nonnegative trigonometric polynomial with exactly the
specified peaks of height one. Because every factor is reciprocal up
to sign, multiplying by $f^m$ on the circle corresponds, up to a
shift, sign and the factor $p^{-Nm}$, to multiplication by $F^{2m}$.
The gain of F is a product of steps indivisible by p.

### 3. Transfer the folded norm to the ordinary norm

For a fixed integer polynomial G with $G(1)=0$, let
$g(\theta)=G(e^{i\theta})$. We prove that the sum of the absolute
Fourier coefficients of $g f^m$ is
$$
   \|[G]\|_1+O_{p,G}(m^{-1/2}).
$$
The following elementary estimate avoids a pointwise limit inside
an increasing sum. At each peak $\theta_j$, write
$\log f(\theta_j+u)=-a u^2+O(u^3)$ with the same $a>0$.
Let L be the nearest integer to $4am$ and use
$K(u)=\cos^{2L}(u/2)$. Approximate $gf^m$ by
$$
   S(\theta)=\sum_{j=1}^{p-1}g(\theta_j)K(\theta-\theta_j).
$$
On small disjoint neighborhoods the difference E and its derivative
satisfy, for some $c>0$,
$$
 |E|\le C(|u|+m|u|^3)e^{-c m u^2}+Ce^{-cm},\qquad
 |E'|\le C(1+m u^2+m^2 u^4)e^{-c m u^2}+Ce^{-cm}.
$$
To see this, expand the two logarithms. Their difference is
$O(u^2+m|u|^3)$ after scaling and its derivative is
$O(|u|+m u^2)$. Both exponentials decay at least as a Gaussian.
The mean value theorem bounds the difference. Differentiating adds
at most $O(m|u|)$ times that difference and the derivative of the
logarithmic error times the Gaussian. Replacing g by its value at
the peak costs $O(|u|)$ with bounded derivative. Away from the
neighborhoods the functions and first derivatives are exponentially
small by compactness.

Integration gives $\|E\|_2^2=O(m^{-3/2})$ and
$\|E'\|_2^2=O(m^{-1/2})$. Parseval and Cauchy–Schwarz give
$$
 \sum_n|\widehat E(n)|
 \le \left(\sum_n\frac1{1+n^2/m}\right)^{1/2}
 \left(\|E\|_2^2+m^{-1}\|E'\|_2^2\right)^{1/2}
 =O(m^{-1/2})
$$
with normalized circle measure. Finally $\widehat K(n)$ are nonnegative
binomial probabilities. Their sums in each residue class are
$1/p+O(\rho^m)$ for some $\rho<1$ by evaluating K at the p-th roots.
Since $g(0)=0$, finite Fourier inversion gives
$\widehat S(n)=p\widehat K(n)[G]_{n\bmod p}$. The estimate follows.

### 4. Match every order

Put $H=\prod_{j=1}^{p-1}(1-z^j)$. At each nonidentity p-th root H
equals p, by evaluating the factored polynomial $\Phi$ at one. For
$t=Nm+b$ with $0\le b<N$ take
$$
  P=J H^b F^{2m}.
$$
It has order $d+(p-1)t$, admissible gain and width linear in the
order for fixed p. For $G=J H^b$ the fold is $p^b y$. Apply the
estimate to the finitely many possible G and restore the factor
$p^{Nm}$ to prove the claim. More generally, for a **fixed** product of W lifted
Vandermonde factors with the same maximizers and a shared strictly
negative second derivative of its log modulus, use $N=pW$. The
constants may depend on the block.

A counterexample found in [internal review](../reviews/periodic-review.md)
explains this qualification. At three put $V=(1-z)^3(1+z)$, and
change the block with m to $V(z)V(z^{12m+1})$. Each block has the
two required maxima and equal curvature. In
$(1-z)V(z)^{2m} V(z^{12m+1})^{2m}$ the copies of the first factor
of degree $8m+1$ are disjoint. The norms multiply. At the two
nonidentity roots $V^2=-27z$, so the respective folded norms are
$2\cdot27^m$ and $4\cdot27^m/3$. The ratio to the order-$12m+1$
lower bound is at least $4/3$ for every m, and width is quadratic.

Equally important, the local moment equations alone do not prove
where the maximum occurs. At p equal to three the product
$(1-z)^5(1-z^5)$ has the desired stationary values of modulus 27
at the two nonidentity roots, but modulus 64 at minus one. The
determinant proof supplies a global check.

### A short specialization for binary gain

For p equal to three a single consecutive Vandermonde product
$V=(1-z)^3(1+z)$ has exactly two conjugate maxima. Their curvature
already agrees. Thus for $k=6m+e$ and $a=2m+b$ with $e\in\{1,\ldots,6\}$
and a fixed nonnegative b, take $(1-z)^k(1+z)^a$. The prefactor
$(1-z)^e(1+z)^b$ has the smallest possible folded norm. On the two
roots the second factor is a sign and a circular shift, and each
pair of factors $1-z$ multiplies the preceding fold by three up to
sign and shift once it has sum zero. The same norm estimate covers
a bounded negative b by decreasing m and increasing e and b in the
prefactor. Hence the ordinary stencil with $a=k/3+O(1)$ attains the
width-free bound asymptotically at its specified gain $2^a$.
This does not give a sharp result for fixed gain two as k increases.

## A smaller block is a concrete synthesis problem

In a product of W lifted determinants, sort the representatives by
residue, $a_i=i+p b_i$. With subscripts read cyclically define

$$
  S_t=\sum_{\text{lifts}}\sum_{i=0}^{p-1}(a_{i+t}-a_i)^2,\quad
  1\le t\le h=(p-1)/2.
$$

Equality of these h integers is sufficient to equalize the curvature,
by the same second derivative formula as above. It can be checked with
no transcendental arithmetic. For one lift, expanding the square yields
$$
 S_t=p t(p-t)+2p^2\eta_t,\quad
 \eta_t=\tfrac12\sum_i(b_{i+t}-b_i)^2
         +\sum_{i=p-t}^{p-1}b_i-\sum_{i=0}^{t-1}b_i.
$$
The half sum is integral by parity. For $p\ge5$, comparing t equal to
one and two shows that $p\mid W$ is necessary for these equalities.
Indeed $p(p-3)$ is the difference for one consecutive lift, and p
does not divide $p-3$. This is a lower bound for this **specific
sufficient condition** on products of whole determinants.

There is a noncompact elementary solution at $W=p$. Use one unshifted
lift. At each $j=1,\dots,h$ use two more lifts. Each has just two
potentially nonzero shifts, $b_h=x$ and $b_{h-j}=c$. Use $c=h$ in the
first and $c=1$ in the second. Their two central shifts $x_1,x_2$
satisfy
$$
   h x_1+x_2=-j(j+1)/2.
$$
Choose the Euclidean quotient and remainder. In one lift the half sum
of squares is $x^2+c^2-xc\,\mathbf 1_{t=j}$. The boundary term
equals $-c$ if $t>h-j$ and zero otherwise. Summing gives a constant,
plus $t(t+1)/2-t(h+1)$, exactly canceling $t(p-t)/2$ after scaling
$S_t$ by $2p^2$. Thus W alone is easy to minimize. This formula can
give steps of order $p^2$.

A sharper problem asks for exactly p lifts with all representatives
between zero and $2p-2$, including an ordinary consecutive lift.
This gives the minimum W above while retaining the step bound of
the larger averaging argument. It is a question about representation
size. The theorem itself does not need a successful compact search.
