# Can experience replace the search for a feasible filter?

The 338-parameter [branching study](section-results.md) transferred a
preference for cheaper slices. Simpler methods often caught up. Every
success still required constructing smaller real polytopes along a
path. This suggests an alternative target. Learn to produce the **whole
integer filter** using only a certificate of the optimum real formula
and the problem specification. A positive answer should need just one
ordinary moment and noise check. A failed proposal must remain a failure
even when an independent exact solver eventually finds an answer.

## What has already been observed

All previous problems, including the 192 derivative source and development
grids and 60 forecast and block grids, are available for development.
We tested rounding coordinates of four real centers at each known least
dyadic depth. The arithmetic mean of stored vertices gave a usable
formula in 98/192 and 21/60 cases. The best real interpolant gave
74/192 and 12/60. A bounding-box center gave 63/192 and 8/60.
Together with the componentwise median at least one worked in 119/192
and 27/60. These figures use the centered chart and nearest-even rounding.

A second pilot used a conditional quadratic approximation. Given the
real optimum, take a signed dual polynomial g and the s zero positions
of the optimal formula. At these positions let $d_i=g_i/w_i$ and
$W_i=w_i\max(0.05,1-|d_i|)$. For excess budget S in numerator units
and centered columns H restricted to the missing positions, set

$$
 A=H^\top\operatorname{diag}(W_i^2)H,\qquad
 m=A^{-1}H^\top\operatorname{diag}(W_i)d\,S/s .
$$

Here rows of H represent sample positions. Start at the real optimum
plus m and use covariance $V=A^{-1}$. Pick the smallest diagonal
variance, round that coordinate j, and move the other means by
$V_{ij}/V_{jj}$ times the rounding error on j. Subtract
$V_{:j}V_{j:}/V_{jj}$ from V. Repeat until all coordinates are fixed.
This gave 147/192 and 38/60 valid filters in a floating-point pilot.
Multiplying the mean shifts by 0.8 gave 152/192 and 36/60. The pilot
varied the weights, shift, strength and order. Treat these as selected
baselines, subject to numerical ties in the later implementation.

## Hypothesis

On the zero positions the cost increment contains a known asymmetric
absolute value $w_i|u|-g_i u$. On every other position it is zero
as long as the optimal sign is preserved, then grows linearly on the
wrong side. A transferable procedure may learn how much error to
spend in each direction, and how to repay an early rounding error
without constructing another complete candidate. The question is
whether a rule induced from observed successes and failures can recover
more valid formulas than principled approximations. Learning a policy
for generating all the coordinates changes what a single trial can
produce. The solver still supplies the polynomial representation.

Use exact integer validation. Keep independent controls for the
choice of coordinate system, access to the dual, the analytic
approximations, observed experience and the amount of inference.
Include a competitive deterministic alternative informed by any
mathematics developed during this study. Investigate the cost of
the common inputs separately from that of generating an answer.

## New data and restrictions

Intended target responses are an exterior **change** between two
readings and reconstruction of an **interior missing reading** from
an incomplete uniform grid. These families have not been scored.
A missing reading changes the allowed sample set. It also changes how
integer coefficients can preserve the required polynomial moments.
Use tiny fixtures with degree at most three for component tests.
Keep design, training and tuning separate from nontrivial target
outcomes. Freeze the trained models, primary decision, problem list,
baseline budgets and exact correctness checks in a public commit
before scoring. Never transfer the coordinates of the known solution
to the proposal rule. Supply a valid precision budget to all methods
on the one-proposal test. Measure the impact of this information in a
separate end-to-end experiment that must also find the least depth.

A successful rule on these families would still operate on small
polynomial filters. It would not establish general algorithmic
ingenuity. If a mathematically derived rule explains the same or more
of the success, preserve that evidence. If the learned pilot has no
headroom over it, examine the mathematics and concrete applications
before pursuing another model.
