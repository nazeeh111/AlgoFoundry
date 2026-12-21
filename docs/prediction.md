# Exact prediction with two different signal spaces

The [earlier filter study](rounding-results.md) asked for a different
linear functional of one ordinary polynomial at consecutive integer
sites or with a single gap. Here we change the signal space itself.
Let m observations and r independent signal responses leave $s=m-r$
free coefficients. We need a formula $x/C$ that is exact on the entire
space and whose weighted absolute norm is within one percent of the
best real formula. Every sample has a positive integer error bound.
Code for the measurements is in [prediction.py](../algofoundry/prediction.py).

## A modulated sequence

At integer time i let
$$
 f(i)=p(i)+\sum_{j=1}^{d-1}\mathbf1_{i\equiv j\bmod d} q_j(i).
$$
Here p has degree at most k, each q has degree at most u and
$0\le u\le k$. This models slow drift and separate offsets on
different phases of a measurement cycle. The target is $f(-a)$
for $a=1$ or 2 from observations $f(0),\ldots,f(m-1)$.
The rank is $r=k+1+(d-1)(u+1)$.

Let the shift be z. The polynomial
$$
 D(z)=(1-z)^{k-u}(1-z^d)^{u+1}
$$
annihilates all the modes. It has degree r, constant coefficient
one and leading coefficient of magnitude one. Applying the recurrence
backwards gives a particular integer prediction b. Linear independence
on the full integers follows by restricting successively to each
residue. Any mode combination vanishing on the first r observations
vanishes everywhere by the two ends of the recurrence, so the rank
already holds on the first r sites. The shifts of D through order
$s-1$ give s null columns, unimodular on the last s observations.
The implementation takes the earlier centered binomial chart on
their multipliers. The reader directly verifies the resulting
determinant and the vanishing of every response.

## A two-dimensional grid

Use bivariate polynomials of total degree at most k. Observe all
sites $(i,j)$ with $i,j\ge0$ and $i+j\le k$, then extend that set
by s points. A new site may be added only when its nonnegative
immediate predecessors along either axis are already present.
Predict the value at $(-a,-1)$. The triangular core has
$r=(k+1)(k+2)/2$ sites. The basis $\binom xi\binom yj$ on the
core is triangular with unit diagonal in increasing total degree.
Evaluating its Newton expansion gives an integral particular
prediction b. For an added point $(a',b')$ use the mixed forward
difference of orders $a',b'$ at zero. Its support is contained in
the enlarged set and its total order exceeds k. Each difference
vanishes on the signal space. At its own added site the coefficient
is one, and no later added site occurs. The null columns are
therefore unimodular on the new rows.

These are finite extrapolation problems. The models of drift and
smooth surfaces are idealizations. Exact responses on them do not
imply robustness to other sources of prediction error.

## Finding a real optimum on a possibly degenerate grid

Both families have an integer chart $x=Cb+Hv$, with H the matrix
of the null columns. Over the reals every formula has these coordinates.
Over the integers the unimodular tail makes v integral whenever x
is integral. This fact also holds in reverse.

For fixed gain and a partial assignment to the coordinates let B be
the particular numerator including the fixed terms and F the remaining
columns. A real vertex is specified by $|F|$ zero readings J where
$H_{J,F}$ is invertible. Let $T=(H_{J,F})^{-1}$, $M=H_{:,F}T$.
Then $x=B-MB_J$. Set $g_i=w_i\operatorname{sign}(x_i)$ off J and
choose $g_J$ to annihilate the columns of $H_{:,F}$. If
$|g_i|\le w_i$ throughout, then $g^\top B=\|x\|_{w,1}$ proves
global optimality by the weighted norm inequality. Otherwise, for
any violating site j in J, move in the direction $M_{:j}$ with the
sign of $g_j$. The one-sided derivative of cost is $w_j-|g_j|<0$.
Stop at the first new zero reading. This replaces j in the basis.

To handle zero steps, work as though $B_i$ had been increased by
$\varepsilon^{i+1}$ for a positive formal infinitesimal. Off J,
the coefficient of $\varepsilon^{i+1}$ in $x_i$ is one. Each such
row has a nonzero sign in the ordered field. Distinct ratios in a
tie for the next zero are separated by their distinct off-basis
coordinates. The [solver](../algofoundry/response_solver.py)
only computes the extra terms for zero signs or tied ratios.
Every exchange strictly decreases the perturbed objective. There are
finitely many bases, so the walk terminates. The resulting dual
remains feasible at zero perturbation and agrees in sign with every
nonzero entry of the limiting solution. We also check these facts
without perturbation. A single integer denominator, the absolute
determinant of the active submatrix, suffices for each tableau.
Every replacement uses a rank-one inverse update. Fixing a coordinate
instead removes a row and column using a nonzero inverse pivot.

## Excluding a half-line

Starting from a real minimizer at an integer gain, choose a
nonintegral free coordinate j if one exists. The numerical priority
affects efficiency only. Divide the search into descending integers
starting from its floor and ascending integers starting from its
ceiling. For each value t, minimize over the remaining real coordinates.
Any feasible integer continuation must survive this test.

Suppose the new real minimum exceeds the allowed budget. Its signed
lower witness g annihilates every remaining column. Thus
$g^\top B+t g^\top H_{:j}$ is an affine lower bound for all real t.
It exceeds the budget at the tested point and is no larger than
the budget at the parent minimizer. Its slope has the outward sign.
One such inequality excludes that point and every subsequent
integer on that side. Otherwise recurse. If the parent minimizer is
already integral it gives the desired witness. Positive weights and
full column rank make each feasible real section bounded.

Repeat from unit gain by doubling. The first successful numerator,
a real primal and dual, and the signed exclusion tree at the preceding
gain establish the minimum. At unit gain the tree is vacuous.
A cap returns an unresolved status, never an infeasibility proof.
The [independent checker](../verification/prediction.py) constructs
the original response matrix, solves a separate interpolation system,
checks the null columns and their determinant, and verifies every
covered integer by the signed inequalities. Its cyclic basis uses
all low-degree moments on each residue separately and only the
higher common moments. It does not need an implementation of the
pivoting procedure or a trained model.
