# Certifying a width from the central band alone

The [rank solver](missing-algorithm.md) stores a full binomial prefix
table. The [compact test](wide-certificate.md) avoids it, but sometimes
only returns a sufficient depth. Here is a second algorithm between
the two. It visits $O(\sqrt N)$ binomial weights near the center,
rounds them outwards and constructs support inequalities. It can
abstain if the intervals are inconclusive. A successful certificate
contains the integer pair, one real pair, two positions for supporting
lines and the bit count. Neither generating nor reading it requires
the full row.

## Approximate the weights while preserving the inequality

Use $N\ge100$, $h=N-4$, $C=2^a$, $\tau=hN/(4C)$. With the convention
of the [two-parameter identity](wide-certificate.md), put
$$
 r_i=(-1)^i[z^i](Cz-P(z)),\qquad
 I=\{i: (N-2i)^2\le9N\}.
$$
There are at most $3\sqrt N+1$ terms in I. At $i\ge2$,
$$
 r_i=\binom{N-2}{i-2}\left(w-\frac{i(N-i)C+(N-1)(N-i)(i-1)v}{i(i-1)}\right).
$$
Write $b_i$ for the fraction and $p_i=2^{2-N}\binom{N-2}{i-2}$.
Since $- \sum_i r_i=2^{N-2}(C+(N-3)v-w)$, the normalized augmented
cost satisfies
$$
 J\ge \tau\left(C+(N-3)v-w+2\sum_{i\in I}p_i(w-b_i)_+\right).
$$
Equality holds whenever $r_i\le0$ outside the band.
After multiplying $r_i$ by $N(N-1)/\binom Ni$, the sign is the
sign of a quadratic in i. Checking the maxima on both omitted
intervals requires only endpoint and slope comparisons for the
concave case with its peak inside the retained band. If the checks
do not certify the signs we decline to use the upper bound.
For a convex quadratic only endpoints are needed.

Replace the probabilities by lower bounds in the displayed sum.
Every added term is nonnegative, so the resulting lower function
holds globally, including outside the sign regime. Upper bounds for
the probabilities give an upper function wherever equality was
proved. This preserves convexity of the lower function. It would
generally be unsafe to substitute approximate probabilities
indiscriminately into a sum of signed terms.

## Short arithmetic for the central mass

Let $u_m=\binom{2m}m/4^m$. Put
$$
 L_m=m+\tfrac14+\frac1{32(m+1)},\qquad
 U_m=m+\tfrac14+\frac1{32m}.
$$
Then $1/\sqrt{\pi U_m}\le u_m\le1/\sqrt{\pi L_m}$ for $m\ge1$.
For completeness, $\pi u_m^2 g_m$ tends to one for either choice
of g by the classical [gamma ratio limit](https://dlmf.nist.gov/5.11#iii).
The sign of its successive difference is that of
$(2m+1)^2g_{m+1}-(2m+2)^2g_m$. For L this expression is
$9/(32(m+2))>0$, and for U it is
$(1/(m+1)-4/m)/32<0$. This proves the enclosure. There is a
substantial literature on [Wallis ratio bounds](https://files.ele-math.com/articles/mia-13-58.pdf).
No priority is claimed for this step.

For an odd row $2m+1$, multiply by $(2m+1)/(2m+2)$.
To propagate inwards in index from the central entry of row n to
the left, multiply the probability at k by $k/(n+1-k)$.
Use symmetry for the other side. Compute each step at a fixed binary
scale with a floor for the lower endpoint and a ceiling for the upper
one. The [designer](../algofoundry/band.py) additionally rounds the
bounds for $p_i/[i(i-1)]$ so there is a single common denominator.
The [reader](../verification/band.py) calculates the mass of row N
instead of row $N-2$ and encloses $\pi$ by Machin's identity.
Each of the two computations needs only $O(\log N)$ bits per
stored scalar, including the scale factor.

## From two medians to a real bound

For fixed real v the lower function in w starts with slope $-\tau$.
Sort the $b_i$ and accumulate the lower weights until reaching one
half of unit mass. Do not rescale by the mass retained in the band.
The crossing gives a minimizing w for this **lower** function.
Keep the terms on their positive sides at the crossing, set the
others to zero and take a suitable fraction of the crossing term so
the coefficient of w vanishes. This gives a global lower line in
v. Two such lines of opposite slopes bound the real optimum from
below at their intersection. A single real pair and an upper cost
bound suffice in the other direction. The implementation refines
the two lines at their intersection, with a cap on the number of
refinements. Their validity does not depend on finding the exact
real optimum.

The independent checker uses the alternative coordinates
$\alpha=\tau(C+(N-3)v-w)$ and $T=hN(C+hv)/(2C)$.
For $z=N-2i$ and $M=hN(N-1)$, the normalized polynomial on that
site in the full binomial row is
$$
 \frac{A_i+\alpha B_i+T D_i}{M},\qquad
 A_i=hN(z^2-N),\quad B_i=4hi(i-1),\quad
 D_i=h(N-1)z-(N-2)(z^2-N).
$$
Its signed expectation is $\alpha$. Add twice its negative part,
restricted to the band. The lower and upper probabilities again
bound the cost in the corresponding directions. The reader sets
the derivative in $\alpha$ to zero by the same subgradient argument,
taking roots in descending order with weights $\ell_i B_i/M$ for lower
probabilities $\ell_i$. The target is again $1/2$. At $N=4250,T=0$,
the [exact regression check](../verification/table_checks.py) gives
site 2147. Dividing by the retained mass instead gives site 2103
and a strictly larger lower price.
For the upper bound it checks $|\alpha|\le1$, $|t|\le2$ and
$d\ge.96$ from the finite identity. Then
$d(W^2-1)+tW+\alpha>0$ for $|W|>3$ since
$.96(3^2-1)-2\cdot3-1>0$ and the lower quadratic is increasing
there as a function of $|W|$. The reader requires an upper bound
strictly below .99 on the real normalized optimum.

## Integer exclusion

If $J\le1$, then $|\alpha|\le1$ and $|t|\le2$ by the moment
argument in the [finite proof](wide-certificate.md).
Since $t=(T-2\alpha)/\sqrt N$, necessarily
$|T|\le2\sqrt N+2$. In particular this holds at any real optimum or
acceptable integer solution whenever the real upper bound is less
than .99. The reader minimizes the maximum of the two supporting
lines over this bounded interval, enlarged by rounding up the
square root. Call the two certified real bounds L and U.

At the claimed depth check the submitted pair with an upper bound
at most $1.01L-.01/N^4$. This is sufficient since $hN/2^N<N^{-4}$
for $N\ge100$. At half the gain enumerate every integral v surviving
the T bound. In the $\alpha$ coordinate the admissible values at
fixed v are exactly $\tau\mathbb Z$. Minimize the lower function
and test both adjacent multiples of $\tau$ at its median. Convexity
covers all other multiples. Require both lower values to exceed
$1.01U$ on every row. This excludes the previous gain and therefore
all lower powers of two.

## Cost and scope

Up to a cap of $8N^2\lfloor\sqrt N\rfloor$ on C the interval of
eligible v has bounded length, as the step in T is $h^2N/(2C)$.
Each profile visit sorts and scans $O(\sqrt N)$ terms. The two
bracketing searches make $O(\log N)$ visits. Each supporting line
has coefficients represented by integer sums at the common scale
times a single fractional weight at the crossing. The size of the
next intersection is $O(\log N)$ bits independently of the
denominator of the preceding trial v. Consequently the algorithm
uses $O(\sqrt N\log^2 N)$ arithmetic operations on $O(\log N)$-bit
numbers and $O(\sqrt N\log N)$ bits of space. No unconditional
coverage or exact fallback cost bound is inferred from the finite
results. The code stops on unresolved inequalities. For an
independent check of an arbitrary returned answer use

```sh
python3 -m algofoundry.band 1537 --out build/band.json
python3 -I verification/band.py build/band.json
```
