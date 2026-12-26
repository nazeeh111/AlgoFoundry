# A diagnostic for the effect of tied measurement programs

The [read trial](read-plan.md) fixes the deployed programs and the
five transfer criteria. This note specifies a **separate diagnostic**
after generation of the main controller panel, while its independent
audit runs. We have seen the historical and balanced read results
and their tie ranges. No scores or read counts on the large field
panel have been inspected. This comparison cannot change the selected
program or any registered criterion.

On each of the two new domains, consider all orders attaining the
minimum source read cost within each of the following classes.

* A fixed permutation of twelve sensors.
* One comparison anywhere in a permutation. By the source lower
  bounds every minimizer branches on the first reading of index 2.
* A lookup using the smallest number of first-value intervals among
  all tables attaining the unrestricted empirical minimum. This
  number is 219 for the historical fit and 77 for balanced training.

Compute the exact minimum and maximum target read cost within
each class. Do this independently for history and balanced training.
Each path has weight $256/2^h$ as in the primary study. The optimizer
is allowed to see the **entire** target family in computing extrema.
This gives a sensitivity interval, with a common program on all
paths of that family. No threshold or program achieving a target
extreme may be used to define a new deployment win.

Use a tie-invariant ordering of two classes on a domain only if the
worst cost in one class is strictly smaller than the best in the other.
Report overlapping intervals even if the canonical programs have very
different costs. Analyze the role of cutoffs, priority lists and
training sample without interpreting extrema as expected behavior.
This diagnostic is retrospective with respect to hypothesis design
and conditional on the two supplied source schedules. No further
experiment budget is granted to the deployed policies.
