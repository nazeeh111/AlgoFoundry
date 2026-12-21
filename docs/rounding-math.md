# Learning a rounding order from complete filters

The [one-proposal study](rounding-plan.md) asks a model to turn an
optimal real filter into one integer filter. The whole order of
rounding decisions determines which formula is produced. The teacher
is a measurement of the error of the resulting filter. No expert order
is required. Training reuses the outcomes of partial assignments reached
through many orders. Deployment makes just one pass.

## Two further responses

On the ordinary grid $0,\ldots,n$ the change at lead d is
$f(-d)-f(1-d)$ for an integer $d\ge1$. On a grid with a missing
reading observe $0,\ldots,n+1$ except p and request $f(p)$, with
$1\le p\le s=n-k$. Both use exactness through degree $k\ge1$.
There are $n+1$ observed sites in each case. For the change, the
coefficient of $(1-z)^j$ in a particular numerator at gain one
is $\binom{d+j-1}j-\binom{d+j-2}j$ through j=k, using zero for
positive-degree binomial moments of the site zero, and one for
its zeroth moment. This is the truncated expansion of
$z^{-d}-z^{1-d}$ about one. For reconstruction start with
$z^p(1-(1-z)^{k+1})$. Its coefficient at p vanishes and its
degree is at most $n+1$.

Any integer difference of exact numerators is $(1-z)^{k+1}Q$.
On the ordinary grid use the [centered chart](section-development.md)
for Q of degree at most $s-1$. With the missing reading Q has
degree at most s and the coefficient at p in the product must
vanish. This determines the coefficient of $z^p$ in Q integrally
from its earlier coefficients. Write $b=s-p$ and $y=1+z$. Take
the following s columns for Q.

$$
 \begin{aligned}
 z^{p+1}y^j(-z)^{\lfloor (b-1-j)/2\rfloor},
       &\quad 0\le j<b,\\
 y^b(z^i-\lambda_i z^p),
       &\quad 0\le i<p,\qquad
 \lambda_i=[z^{p-i}](1-z)^{k+1}y^b .
 \end{aligned}
$$

The second group has triangular coefficients with diagonal one in
the powers $z^0,\ldots,z^{p-1}$. After eliminating those entries,
the coefficient of $z^p$ is automatically zero. The remaining
quotient is divisible by $z^{p+1}$ and the first group is an
integer basis for its tail. Thus the chart spans **all** integer
solutions at every gain. A [second implementation](../verification/round_proof.py)
rebuilds the polynomials, checks the missing coefficient and computes
the absolute determinant on the free quotient positions.

## Why the reference polytope still works

The new responses have a nonzero value on every monic product of
k linear factors vanishing on k distinct observation sites. For a
missing value no factor vanishes at p. For the change, after factoring
out $(-1)^k$ the product at d strictly exceeds the one at $d-1$.
Consequently every feasible interpolation basis has k+1 distinct
sites and every weight on them is nonzero. For given sites the
weights are the responses to the Lagrange cardinal polynomials.

Start on any such basis B. Write $x^*$ for its row of coefficients
and g for the interpolating polynomial that takes the signed error
bounds $w_i\operatorname{sign}(x_i^*)$ on B. A violating site j,
with $|g(j)|>w_j$, can enter by moving its coefficient from zero
with the sign of $g(j)$. Adjust the other coefficients by the negative
cardinal values at j so the moments stay fixed. The initial slope of
the norm is $w_j-|g(j)|<0$. The first old coefficient reaching zero
gives the next basis. It exists by boundedness and is unique by the
support condition. Only finitely many bases exist, so strict decrease
ends at a dual-feasible basis. Then $g\cdot x^*=\sum w_i |x_i^*|=R$
is minimal and $g\cdot x=R$ for every feasible row of unit gain.
We use this final basis below.

The [previous line and slice argument](bit-results.md) now applies
to both responses. A vertex needs at most k+2 nonzero entries. The
line on k+2 sites has a weighted sum of distances to its breakpoints.
A minimum occurs at some breakpoint, which is a feasible interpolation
basis if the line meets the budget. The exchange proof ensures
connectivity of near-optimal bases. This does not require alternating
signs across a gap. The [reference](../algofoundry/round_exact.py)
intersects every required line with the budget and searches integer
sections. The final proof uses signed bounds in the original samples,
independently of the choice of branching priority.

## From an optimal real filter to a distribution of possibilities

For unit gain allow excess $S=\epsilon R>0$. Write $J$ for the s
sites outside B. Each index $i\in J$ has a unique moment-preserving
direction $h_i$ that equals one at i, zero at the other positions of
J and minus the cardinal interpolation row at i on B. In coordinates
v write $v^*$ for the optimum and $t_i$ for the coordinate direction
of $h_i$. Thus every real formula and its coordinates have the form
$$
 x=x^*+\sum_{i\in J}r_i h_i,\qquad v=v^*+\sum_{i\in J}r_i t_i .
$$
For each direction calculate the exact interval
$[-a_i,b_i]$ of allowed $r_i$ with all other displacements zero.
The endpoints are positive distances because the optimum lies in
the strict interior of the budget. A sweep of the breakpoints of
a sum of absolute values suffices.

The convex hull of the $2s$ endpoints in v is contained in the
true polytope by convexity. It is the affine image of the asymmetric
cross-polytope
$$
 \sum_{i\in J}\left(\frac{\max(r_i,0)}{b_i}
             +\frac{\max(-r_i,0)}{a_i}\right)\le1 .
$$
There is a useful equality test. Since
$$
 \sum w_i|x_i|-R=\sum (w_i|x_i|-g_i x_i)
    \ge\sum_{i\in J}(w_i|r_i|-g_i r_i),
$$
the right side bounds the feasible set from outside. If
$a_i(w_i+g_i)=b_i(w_i-g_i)=S$ for every i in J, both bounds give
the very same cross-polytope. In this case we can skip all other
supports in the exact reference. Otherwise the learner still receives
only the incident rays. It never needs the other vertices.

For the uniform measure on the inner polytope let
$u_i=-a_i t_i$, $v_i=b_i t_i$, and $D=\sum_i(u_i+v_i)$.
Its mean and covariance are
$$
 m=v^*+\frac{D}{s+1},\qquad
 V=\frac{\sum_i(u_i u_i^\top+v_i v_i^\top)-D D^\top/(s+1)}
        {(s+1)(s+2)}.
$$
To see this, choose the signs of the $r_i$ independently with
positive sign probability $b_i/(a_i+b_i)$. This weights each orthant
by its volume. Conditional on the signs, scale the magnitudes by
their corresponding radii. They are now uniform on the standard
simplex with a slack coordinate. Their first moments are $1/(s+1)$,
their mixed second moments $1/((s+1)(s+2))$ and their individual
second moments twice this by direct integration. Averaging gives
the displayed expressions. Positive definiteness follows from
nonempty interior. At gain C multiply m by C and V by $C^2$.

## Conditional rounding and exact recombination

A policy chooses a free coordinate j. Set $t$ to its nearest integer
under the current mean, breaking ties to even. For the other coordinates
update by
$$
 m'_i=m_i+V_{ij}(t-m_j)/V_{jj},\qquad
 V'_{i\ell}=V_{i\ell}-V_{ij}V_{j\ell}/V_{jj}.
$$
These are ordinary quadratic projection updates. They are the Gaussian
conditional moments for a Gaussian with matching first two moments.
They need not be the exact conditional moments of the uniform measure.
The rule can generate an invalid filter. Only the integer moment and
weighted noise checks determine success. There is no branching,
backtracking or terminal repair in the learned proposal.

For a set A of already fixed coordinates with values z, Gaussian
elimination gives
$$
 m'_F=m_F+V_{FA}V_{AA}^{-1}(z-m_A),\qquad
 V'_{FF}=V_{FF}-V_{FA}V_{AA}^{-1}V_{AF}
$$
on its complement F. This follows by eliminating A in the linear
system with coefficient matrix $V_{AA}$. Its positive definiteness
guarantees a unique solution. The result depends on the assignments
and is invariant under the order that made them. Different paths can
therefore share exactly one subsequent computation. A subset alone
does not suffice when rounded values differ.

The [implementation](../algofoundry/rounding.py) keeps an integer
numerator b for the mean and matrix K for the covariance. Initially
their denominators are M and a fixed multiple of M respectively,
with previous minor $d=1$. At a later state both denominators have
been multiplied by d. With pivot $p=K_{jj}$ the next arrays are
$$
 b'_i=(p b_i+K_{ij}(Mdt-b_j))/d,\qquad
 K'_{i\ell}=(p K_{i\ell}-K_{ij}K_{j\ell})/d.
$$
The new denominator factor is p. This is fraction-free elimination.
The matrix update divides exactly by the bordered-minor identity.
For b, the first two terms are the same update on a right-hand side
and the remaining term is an integer multiple of $K_{ij}$. Equivalently
for any fixed assigned set the common denominator factor is the
principal minor on that set, and the mean is given by the adjugate
formula above. All nearest-integer choices are exact.

## How actual outcomes update the model

The [training graph](../algofoundry/round_dag.py) expands every possible
order, merging equal partial assignments. Evaluate the integer numerator
and all required moments at each distinct leaf. Equal leaf costs can be
merged. Contract any node whose actions all reach the same successor.
A node with r choices carries $r!$ order paths before contractions,
including those producing the same final signal. The code checks this
mass. This can still be expensive. There is no guarantee of a small
graph at larger surplus dimension.

Let $p_{uj}$ be softmax probabilities from the shared network at state u,
$v(u,j)$ the resulting state, and $L_u$ expected terminal loss. Define
$L_u=\sum_j p_{uj} L_{v(u,j)}$ at internal nodes. Start with probability
one at the root and add $\pi_u p_{uj}$ to the probability of each child.
The derivative of root loss with respect to the logit at $(u,j)$ is
$$
 \pi_u p_{uj}(L_{v(u,j)}-L_u).
$$
This follows by differentiating the softmax and summing probabilities
over every path into u. In the [implementation](../algofoundry/round_model.py)
all successors are evaluated before their parents, and the probability
calculation uses the reverse order. The gradient has no sampling error
over the possible orders for a particular training grid. Computation
uses floating point and minibatches of grids. The [tests](../tests/test_rounding.py)
compare with explicit enumeration of permutations and finite differences
in every trained scalar. At deployment the actor takes the maximum
score once at each nontrivial choice. It does not load the training graph.
