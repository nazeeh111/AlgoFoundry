# How many fractional bits buy a near-minimum noise bound?

This follow-up is motivated by the [comparison with real stencils](guard-report.md).
The integer optimum at the small gains in the earlier test can amplify
noise over a hundred times more than the real optimum. Both the three
low-gain outcomes and the real optima were known when choosing this
question. It is a deterministic design problem, outside any claim of
unseen model transfer.

On every distinct grid in [the earlier panel](guard-freeze.md), find
the least nonnegative integer a such that an integer stencil of gain
$2^a$ has pointwise worst-case noise amplification at most 101/100
of the minimum for real coefficients. Include all 20 grids. Compare at
the same order, spacing and width. The bit count is for the denominator
of the normalized coefficients, not for the accumulator or the output.
A solution at one gain can be doubled to solve the next. Each positive
threshold therefore needs a feasible example and an independent
infeasibility proof one bit earlier. The inequality is inclusive.

Use exact rational arithmetic for the reference and threshold. Do
not infer infeasibility from a search timeout. A normalized formula
lies in the same convex polytope for every bit depth. At its vertices
at most k+2 entries are nonzero, since k+1 equalities and one norm
constraint allow a signed perturbation on any larger support. For a
fixed support of k+2 positions, all possibilities lie on a line by
polynomial interpolation. Its portion inside the noise budget is
an interval. One of the zero crossings on that line must be feasible
when the interval is nonempty. The crossings are exactly interpolation
formulas on k+1 nodes.

Try enumerating the near-optimal k+1 node sets by single exchanges
from a real optimum. Check completeness using alternation or direct
enumeration. Use the resulting vertices to bound integer coefficients
in a chart of the free polynomial. This is a new, analytic extension of
the earlier moment tests. Compare the number of terminal checks and
preparation cost with direct enumeration where practical. Preserve
adversarial examples, supporting certificates and unsuccessful
attempts. No claim about approximation error on arbitrary signals.
