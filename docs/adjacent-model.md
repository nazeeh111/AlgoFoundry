# Learning a distribution for the rounding errors still to come

A [first change to the action](adjacent-plan.md) lets the model choose
between neighboring integers. Given the optimum real formula, the rays
at the inactive readings determine a continuous center and covariance
for the coefficients in an integral basis. Process the smallest
conditional variance first. This sequence of pivots depends only on
the covariance. With s available coordinates there are at most
$2^{s-1}$ candidate paths. We require the last coordinate to be nearest.
The two choices at every earlier step are distinct, so different paths
give distinct formulas.

## Why the first representation was insufficient

In the [first pilot](../results/adjacent-pilots/phases.json) a
128-weight model processed one row per remaining coordinate. Each
row described the candidate displacement, conditional variance,
correlation and change in the other fractional parts. The same
nonlinear function was summed over rows for each choice. With seed
101 and 192 updates on derivative problems it increased the number of
successful single proposals from 87 to 153 of 192 on those problems.
On the exposed 60 forecast and sum cases it solved 36, compared to
38 with ordinary nearest rounding at each step. A version trained on
feasibility alone solved 155 and 38.

In a second pilot we retained the response of every reading. An
unconstrained linear combination of 30 scores achieved 172 of 192 and
42 of 60 with the smallest tested penalty .01. A fixed score assuming
a symmetric shock proportional to the remaining phase magnitudes
gave 163 and 47 at multiplier .75. These outcomes suggested learning
a distribution of plausible remaining errors, while retaining their
effect on the observed signals.

## Causal propagation of a partial formula

Let the unit gain chart be $x=b+Hv$. Denote the current gain by C,
the real minimum by R, the observation bounds by $w_i$ and an
optimal dual by g. Thus $g^\top H=0$, $|g_i|\le w_i$ and
$g^\top b=R$. Write $S=C\epsilon R$. At any **continuous** intermediate
formula let $y_i=w_i x_i/S$, where x now denotes the numerator, and
$\gamma_i=g_i/w_i$. The normalized current excess cost is exactly
$$
 R(y)=\sum_i(|y_i|-\gamma_i y_i)
     =(\|x\|_{w,1}-CR)/S .
$$
A final numerator is acceptable precisely when this excess is at
most one and the responses are correct. The continuous center is a
proposal, not a lower bound on the cost attainable by its continuations.

For pivot j with conditional covariance V, fixing a coordinate with
error u changes the remaining center by $uV_{:j}/V_{jj}$. This column
is understood to have zeros on all previously fixed coordinates.
Let $B_{ij}$ be its effect on $y_i$ for unit u. The full response
matrix B can be computed once because subsequent conditional
covariances are independent of the integers selected. After a move
update $y_i$ by $B_{ij}u$. The [binary engine](../algofoundry/adjacent.py)
propagates the coordinate means by integer ratios. The response
predictions use floating point. Every proposed integer filter is
verified exactly.

## Inferring a penalty from the errors

After tentatively making a move, let $e_j$ be the distance of each
remaining mean from the nearest integer, and let r be the next pivot.
The three [sensor measurements](../algofoundry/adjacent_signals.py) are
$$
 U_i=\sqrt{\sum_j B_{ij}^2/12},\quad
 P_i=\sqrt{\sum_j B_{ij}^2e_j^2},\quad F_i=|B_{ir}|e_r.
$$
The first uses the variance of a uniform phase, the second retains
present displacements, and the third retains only the first pending
one. None is assumed to be the actual error. In particular the
remaining fractional parts can change.

For any real y and independent sign taking both values equally,
$\mathbb E |y\pm t|=|y|+(t-|y|)_+$ for $t\ge0$. A model proposes
eight possible magnitudes $t_{ij}=a_j U_i+b_j P_i+c_j F_i$ with
probabilities $p_j$. Its predicted cost for a branch is
$$
 \widehat R(y)=R(y)+\sum_i\sum_{j=1}^8 p_j(t_{ij}-|y_i|)_+ .
$$
Each triple of coefficients is the softplus of three unconstrained
weights and the probabilities are the softmax of eight more weights.
This is a 32-weight distribution shared over all stages and readings.
The formula is an expectation under the proposed marginal law.
No independence between different readings is needed for this
interpretation. No assertion is made that errors actually follow
the law. The distribution is only identifiable through its effect
on the decisions. Identical components can exchange mass, and the
components can be permuted.

The model takes the smaller predicted cost, preferring the nearest
integer on a tie after rounding the difference to six decimal places.
It does not evaluate the terminal cost of a second integer proposal.
The decision just before the last coordinate uses the magnitudes of
both remaining phases. This can be informative about both completions.
Every physical comparator can use those same quantities.

## Learning from counterfactual outcomes

Training deliberately expands all binary paths. Let $r$ be the exact
normalized excess of the terminal signal. Score it by
$\ell=\mathbf1_{r>1}+\frac14\log(1+\min(r,10))$ in the mixed objective.
Other fits use only the indicator or only the logarithm. Move up the
tree by taking the smaller loss at each split. For an internal node let
$\Delta$ equal the best reachable loss in the nearer child minus the
corresponding value for the other child. A positive difference favors
the other integer. The loss at that node is
$$
 p_{\rm visit}|\Delta|\log(1+\exp(-\operatorname{sign}(\Delta)z)),\qquad
 z=16\{\log(1+\widehat R_{\rm near})-\log(1+\widehat R_{\rm other})\}.
$$
The occupancy $p_{\rm visit}$ is the probability of reaching that
prefix if the nearest branch is taken with probability .8 at each
step. Ties between optimal continuations generate no gradient. This
is distillation from the best continuation, and differs from the
[expected terminal loss of the ordering model](rounding-math.md).
The [implementation](../algofoundry/marginal.py) differentiates the
complete weighted objective, using zero derivative at the hinge.
[Tests](../tests/test_adjacent.py) compare the gradients with finite
differences, replay all paths against direct rational conditioning on
small inputs, and recompute the physical effects in reading order.
