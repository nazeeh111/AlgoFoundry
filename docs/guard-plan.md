# Can a model learn a proof step from failed designs?

The [graph results](scan-report.md) led to a stronger question. Fitting
an inverse gave valid examples but the elementary unequal-step control
was stronger. The [interval proof](scan-optimum.md) then found better
designs than any of those optimizers. Its search still spends work on
incompatible combinations of measurements. Can experience on these
failures train a model to eliminate whole families of impossible
designs on unfamiliar problems?

This study begins after the complete graph experiment and uses its
certificates for training. No later result can make those graph cases
unseen again. The proof technique, networks, loss and feature coordinates
are researcher choices. The object to learn is a rule for producing a
valid inequality for a particular partial assignment. The solver always
runs a separate exact arithmetic test. A failed proposal wastes work
and cannot change the set of valid outputs.

## The interface

For an integer vector x on bins 0 through r with absolute sum at most M
write $u_j=H_j(x)/(M r^j)$, with the alternating Chebyshev tests of the
earlier proof. Only a prefix of those numbers has been fixed. The data
lie in the symmetric convex hull of the sampled Chebyshev vectors. A
proposal is a vector w of integer coefficients on the fixed entries.
Reject a prefix only if

$$
 \left|\sum_j w_j u_j\right| >
 \max_{i=0,\ldots,r}
 \left|\sum_j w_j T_j(2i/r-1)\right|.
$$

The triangle inequality proves this test for every w, even a malicious
one. Compare by clearing all denominators. Equality must survive.
A model makes at most one proposal per internal prefix and sees only
the normalized moments and prefix length. Never evaluate a learned
guard after the complete coefficient vector is available. An unbounded
full proof is independent of these predictions.

## Learning and hypotheses

Use the partial assignments of the published graph certificates for
k=2 through 14, at widths k through k+6. Retain failures and all prefix
relations. Distinguish the first six low orders, middle cases and the
large final cases. Allow development on these records alone. Begin with
a small neural network and gradient updates on the separation margin.
Save initial, early and later weights under at least five seeds. Include
repeated earlier experience, broken feedback, training without earlier
orders and a frozen structural rule. Any change after inspecting training
is development and must be described before the final panel. An
alternative solver may exploit structure that the trained actor misses.

The first hypothesis is that later weights will reduce the number of
complete candidates tested under the fixed proposal interface. The
second is that this benefit survives replacing the entire graph
application and its degree-balance conditions with a numerical
differentiation problem. The third is a practical question of whether
any saving can offset evaluation of the neural proposal. These are
different questions. Exact equality of accepted programs is mandatory.
Report failures as well as any meaningful improvement.

## Evaluation to freeze separately

Use unseen higher graph orders and integer finite-difference stencils
with specified derivative gain. A stencil with generating polynomial
P annihilates lower-degree trends exactly when P has a root of the
requested order at one. A prescribed leading coefficient fixes the
gain for that derivative. Minimize the absolute coefficient sum, which
determines the worst possible effect of bounded independent input
errors at fixed gain. This task removes the graph wiring constraints
and introduces an affine, inhomogeneous condition. It retains the same
moment representation. It is a shift in problem and feasible set, not
generalization to arbitrary mathematical reasoning.

Before scoring these targets, fix all fields of the test generator,
actor weights, number of proposals, stopping conditions, comparator
rules, metrics and timing protocol in another public revision. Select
target cases by deterministic parameters or resource envelopes only.
Use matched traversal and exact final tests. Include the no-guard
solver, initial and early weights, strong frozen projections, earlier
data controls, and a budgeted autonomous search for guards. Compare
matched single proposals separately from stronger and more expensive
multiple-proposal search. Log complete training costs and proof work.
Identify prior work on learning to cut, executable certificates and
minimum-norm numerical differentiation. No implication for the original
locked neural trial is intended.
