# Learning when to pass up the nearest integer

The [first rounding experiment](rounding-freeze.md) is still running.
Its weights and evaluation are frozen. The first 170 cases showed a
gain over initialization but no consistent advantage over the first
trained checkpoint. In the degree-ten shifted change task with seven
free coefficients all 140 proposals failed. Of 5,040 possible orders,
36 can reach a feasible formula. At other grids every order might fail.
This motivates a distinct question. Can the system learn a decision
which moves it outside the set reachable by changing the order?

## An exploratory change to the action

Keep the [conditional frame](rounding-math.md). At each step use the
least conditional variance, breaking ties by index. Either round to the
nearest integer or to the next nearest **distinct** integer. Ties at a
half go to the even integer first. At an integer the alternative is one
unit higher. Condition on the actual value chosen. No lookahead beyond
that conditioning is required to compute the next marginal means.

In a preliminary calculation on the already studied 192 derivative
grids, nearest throughout solved 147 problems. Considering both choices
at every step brought the ceiling to 181. Fixing the last step to nearest
still allowed 179 successes. On the 30 forecast and 30 sum grids, the
nearest counts were 18 and 20, with corresponding ceilings 25 and 26
even with a fixed last step. These are counts of **reachable** successes
given the true depth. The ceiling is not an algorithm with one attempt.

The proposed model learns a shared function of a current displacement
and the predicted fractional parts after taking that move. Sum its
outputs over the remaining coordinates to rank the two actions. Train
using the terminal signal cost and counterfactual outcomes. Force the
last coordinate to nearest. The model has no access to a cost or full
numerator at an intermediate step. It does see the two possible phases
of the last coordinate at the penultimate step. Charge these comparisons
and retain direct competitors with the same information.

## What could change the conclusion

Test whether a trainable rule can surpass simple explicit rules at
equal numbers of proposals. Measure the effect of removing feedback,
repeating early cases, reordering the experience, training from scratch
on the final stage, changing the representation, and spending more time
on search. The derivative, forecast, sum, change and gap cases all count
as exposed to this investigation. Keep outcomes separate from the locked
test of ordering. For new transfer tests investigate exact prediction
with an oscillatory component and extrapolation on a two-dimensional
grid. Specify the complete families, budgets, models and decisions
before running any held-out grids. If the new action simply shifts the
advantage to an elementary formula, report that outcome.
