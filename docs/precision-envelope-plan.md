# A sufficient gain before trying an integer filter

Exploratory work after seeing the first degree-four results of the
[locked comparison](rounding-freeze.md). Several feasible grids
defeated every single-proposal method. The frozen evaluation continues
unchanged. All later calculations on those grids are post hoc.

Test two consequences of the failure.

1. For surplus at most six, examine all rounding orders of the
   conditional rule. Count tasks with zero, some and all successful
   orders. At larger surpluses a single such success proves existence.
   For apparently unreachable examples try to settle existence by
   merging partial assignments. A different chart, a different
   quadratic criterion or a different shift changes the reachable set.
2. If an application can afford a larger denominator, find an analytic
   gain sufficient to guarantee success before evaluating any proposed
   integer vector. Compare the number of bits guaranteed by ordinary
   coefficient rounding, a covariance bound for **every** conditional
   order, and explicit new feedback directions that can be optimized
   over the s free coefficients. Use the real optimum, the s inactive
   samples and the lengths of the incident rays. Measure setup, bound
   gap and actual valid output separately. Never identify a sufficient
   gain with the least possible one absent an independent lower proof.

The first bound encloses a ball about the uniform centroid in the
covariance metric. The sum of the reciprocal conditional variances
controls the distance contributed by rounding. For the second, bound
the absolute accumulated error at each inactive site by half the row
sum of the absolute response to the rounding errors. Translate each
such interval to minimize the greater of its two endpoint fractions
of the available ray lengths. These costs add. For fixed pivot order
the resulting bound separates by feedback column. Optimize over
orders with a subset recursion. The idea grew from investigating
model failures. The construction and its analysis are mathematical
work, independent of the neural weights. There is no advance claim of
optimality for a physical signal beyond the specified relaxation.

### Two extra controls

Before running the complete envelope comparison, the first 89 locked
single-proposal cases and four spot checks on older tasks had been
observed. The original 80-case prototype tested independent intervals.
Now retain the entire error cube for four of the plans and compute the
first dyadic gain at which all corners meet the **actual** noise budget.
This costs exponential time in s. Comparing ordinary rounding to feedback
at this level distinguishes a tighter analysis from a better algorithm.
Also apply each translated plan once at the certified minimum, observing
the integer output even where the corresponding guarantee is too weak.
These are exploratory comparisons. They cannot change any criterion in
the locked panel. No winner will be chosen for deployment on these data.
