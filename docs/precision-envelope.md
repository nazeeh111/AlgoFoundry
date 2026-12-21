# A sufficient bit depth before testing a single integer filter

A [failed one-proposal design](precision-envelope-plan.md) can have
two causes. A different rounding order might work, or no ordering
of the prescribed steps might work. This led to a second question.
Can we specify a gain that will work **before** proposing a filter?

We give two constructions. The first guarantees all orders of the
[conditional method](rounding-math.md), including arbitrary neural
scores. The second changes the feedback itself. It minimizes a
sufficient gain under a specific relaxation. It can also be used in
a cubic-time greedy form. Neither bound in general gives the true
minimum. The design was derived during the investigation of model
failures. Its proof makes no assumption that the neural policy is good.

## The only geometry required

Use the observed sample weights $w_i>0$, optimal real signal $x^*$,
optimal cost R, excess $S=\epsilon R$ and k+1 active sites of the
[real interpolation solver](rounding-math.md). Let
$x=x_{\rm base}+Hv$ be the unit-gain formula in integer coordinates,
where $x_{\rm base}$ and the columns of H have integral coefficients.
At integral gain C replace the base by $Cx_{\rm base}$. Let
$v^*$ give $x^*$ at unit gain. Denote the s inactive sites by J and
put $A=H_J$. A is square and invertible. A null change supported
on the active sites would vanish by interpolation. Let $T=A^{-1}$.

For each inactive site i, along the direction $HTe_i$ find the
negative and positive radii $a_i,b_i$ about $x^*$ where the weighted
norm first reaches $R+S$. The convex hull of these $2s$ endpoints is
inside the budget. Thus for an integral gain C, any admissible
numerator with inactive entries r meets the noise bound if
$$
 \rho(r)=\sum_i \max\{r_i/b_i,-r_i/a_i\}\le C.
$$
The construction never asks for a full vertex enumeration.

## Every order works above a computable threshold

Let m,V be the mean and covariance of the uniform measure on that
hull in v coordinates. For an arbitrary facet in r coordinates let
$q_i=1/b_i$ or $-1/a_i$. Set $u_i$ to the ratio of the opposite
radius to the selected radius, and $U=\sum u_i$. For the projected
random variable $Y=q^\top r$ at unit gain, the simplex moments give
$$
 1-\mathbb E Y=\frac{1+U}{s+1},\qquad
 \operatorname{Var}Y=
 \frac{s+2sU+(s+1)\sum u_i^2-U^2}{(s+1)^2(s+2)} .
$$
Since $\sum u_i^2\le U^2$, the squared ratio of slack to standard
deviation is at least $(s+2)/s$. By Cauchy–Schwarz on each facet,
the entire ellipsoid
$$
 (v-m)^\top V^{-1}(v-m)\le(s+2)/s
$$
lies inside the hull. These formulas hold for asymmetric radii and
also for a translated and linearly transformed hull.

For sequential nearest-integer rounding starting at $Cm$, measure
squared displacement in the **unit-gain** inverse covariance.
The increment at pivot j is $\delta_j^2/V_{jj\mid B}$ where
$\delta_j$ is the rounding error after adjusting for previously fixed
coordinates B. This is the Schur complement identity for the
quadratic form. Conditional variance here is the minimum quadratic
residual variance after linear regression on B. It cannot be smaller
than the corresponding variance conditional on all remaining coordinates,
$1/(V^{-1})_{jj}$. Hence the final squared displacement is at most
$\operatorname{tr}(V^{-1})/4$. The gain condition

$$
 \boxed{C^2\ge \frac{s}{4(s+2)}\operatorname{tr}(V^{-1})}
$$

suffices for **every order**, even one chosen adaptively. The code
evaluates the trace using the diagonal-minus-rank-one formula for V in
the inactive coordinates. The inverse exists because the hull has
nonzero volume. Each radius is strictly positive.

## Designing the feedback

For any ordering choose a vector $\ell_j$ for each pivot j with
entry one at j and zeros on earlier pivots. At that step round the
current coordinate and add the rounding error times $\ell_j$ to
the coordinate vector. This respects earlier choices. The final
coordinates are integral. Write L for the matrix of correction vectors
in pivot order. In the corresponding coordinate order it is unit lower
triangular. Let
$$
 d_i=\tfrac12\sum_j |(A\ell_j)_i|.
$$
Start at $Cv^*+Tz$ with a displacement z in the inactive samples.
All possible final entries are in the intervals $[z_i-d_i,z_i+d_i]$.
We have enlarged the possible rounding errors to the full cube and
then enclosed its image by independent intervals.

The worst $\rho$ on this box is a sum of s independent maxima.
Its minimum over all translations z occurs at equal endpoint costs,

$$
 z_i=d_i\frac{b_i-a_i}{a_i+b_i},\qquad
 B(L)=\sum_i\frac{2d_i}{a_i+b_i}
     =\sum_j\sum_i p_i |(A\ell_j)_i|,\qquad p_i=\frac1{a_i+b_i}.
$$

This follows by minimizing the maximum of the increasing line
$(z_i+d_i)/b_i$ and decreasing line $(d_i-z_i)/a_i$.
Thus $C\ge B(L)$ suffices, and B is the least bound from this
translated independent-interval test for the given L. The translation
is in **numerator units**. It need not grow with C. The actual joint
errors may have correlations, the absolute-norm ball may extend
beyond the chosen hull, and rounding errors at dyadic gains may
be much smaller than one half.

## The optimum in the relaxation

Let F be the unrounded columns. Define
$$
 g(F,j)=\min_{\ell_j=1,\ \ell_i=0\ (i\notin F)}
       \sum_t p_t |(A\ell)_t|,\qquad
 D(F)=\min_{j\in F}\{g(F,j)+D(F\setminus\{j\})\},
 \quad D(\varnothing)=0.
$$
In this formula the subscripts of $\ell$ are vector entries.
The price of each column is independent of later directions.
Induction gives the minimum B over all orders and all fixed linear
feedback vectors respecting that order.

Let $r=|F|$. The cost defining g is coercive on the pivot hyperplane
since A is invertible. A minimizer may be taken with $r-1$ independent
zero rows in the other free variables. Indeed, if the active zero rows
have smaller rank, there is a nonzero perturbation preserving them and
the pivot. The cost is affine near the minimizer along that line, so it
is constant until a new independent row vanishes. Coercivity prevents
an infinite ray of constant cost. Repeat until the rank is $r-1$.

For each row set Z of size $r-1$ take the cofactor null vector of
$A_{Z,F}$. Its component at j has magnitude
$|\det A_{Z,F\setminus\{j\}}|$. Omit a zero denominator and divide
by the signed component to give pivot one. Expanding one additional
row now gives
$$
 g(F,j)=\min_Z
 \frac{\sum_{i\notin Z}p_i|\det A_{Z\cup\{i\},F}|}
      {|\det A_{Z,F\setminus\{j\}}|}.
$$

The [exact code](../algofoundry/envelope.py) shares all square minors
and all numerators at fixed Z,F. There are $\binom{2s}s$ square
minors including the empty determinant, and $\binom{2s}{s-1}$
row and column pairs with a one-column excess. The arithmetic work
is $O(s\binom{2s}s)$ and storage $O(\binom{2s}s)$ scalar entries,
using word-sized subset indices. Bit costs depend on the input.
For any plan,
$$
 B(L)^s\ge s^s\,|\det A|\prod_i p_i.
$$
Apply the determinant bound by column norms to $\operatorname{diag}(p)AL$,
then the arithmetic-geometric mean inequality. This lower bound
refers only to the envelope. It does not constrain the actual dyadic
minimum.

## A cubic alternative

At a step retain a square invertible submatrix of
$M=\operatorname{diag}(p)A$ on available rows U and free columns F.
Let $W=M_{U,F}^{-1}$ and $Y=M_{:,F}W$. Initially $Y=I$.
A pair $(j,i)\in F\times U$ with $W_{ji}\ne0$ gives direction
$W_{:i}/W_{ji}$ on F. It keeps all remaining sites in U except i
unchanged. Its price is $\|Y_{:i}\|_1/|W_{ji}|$. Remove i and j.
The next W is obtained by subtracting $W_{:i}W_{j:}/W_{ji}$ and
deleting the row and column. To update Y subtract
$Y_{:i}W_{j:}/W_{ji}$ and remove column i. These formulas follow by
multiplying by the retained submatrix. The selected nonzero pivot
guarantees its invertibility.

Computing the column norms once per step costs $O(s^2)$ arithmetic,
as do scoring all pairs and applying these updates. The full rule
costs $O(s^3)$ arithmetic and $O(s^2)$ extra scalars after the rays
are known. The [greedy implementation](../algofoundry/envelope_fast.py)
tests six deterministic priorities. One chooses the greatest
reduction from the price of the unchanged basis column, breaking ties
by the cheaper pivot. It is a heuristic. Both the feedback and the
independent-interval certificate remain exact.

For comparison ordinary nearest rounding about the real optimum has
the triangle-inequality guarantee $C\ge\sum_j\|H_j\|_{w,1}/(2S)$.
We charge every method for finding the same real optimum and report
the extra ray construction separately. A comparison of sufficient
bounds measures a difference between guarantees. The true bit
threshold is a different question.
