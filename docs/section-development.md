# What the preliminary branch tests exposed

The [plan](section-plan.md) predates these investigations. This
development log is separate from final protocol and results.

The original 20 grids had 747 sections at the registered gains
through the first feasible bit depth. We used the first coordinate
among the shortest integer ranges and tested the lower middle
integer first. With the same two decisions, centering each free basis
polynomial cut the count to 207. This is a researcher change. A
rule prioritizing fractional misalignment broke ties better, reaching
167 sections with a different initial integer. All final actors
should therefore receive the centered representation, and the
stronger decision and value baselines belong in comparisons.

Write $y=1+z$ and $s=n-k$. We parameterize the free quotient by
$y^j(1-y)^{h_j}$, $0\le j<s$, with $h_j=\lfloor(s-1-j)/2\rfloor$.
The first nonzero coefficient of every new column is one at row j
in powers of y. Invertibility holds over the integers. In the
original z coordinates these powers center the supports to within
one site. Left alignment gives the old basis. Different parameter
orders can expose different feasible sections without changing
the final feasible signals.

The forecast and aggregation [asymptotic prediction](forecast-law.md)
was derived from the derivative result before scoring the new
families. For implementation checks allow toy problems with
$k\le3$ and $n\le6$ in any family. No such problem will count in
the final panel. All training, policy development and tuning use
the derivative objective. Weighted examples on the same objective
are allowed. The final prediction and aggregation tests use $k>3$,
$n>6$. Choose the exact parameters and weights before first scoring.
