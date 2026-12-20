# How large must a decisive experiment be?

The [five-measurement test](interaction-plan.md) and its
[review](../reviews/interaction-review.md) expose a failure at width
four. Increasing the maximum length of a path will never detect two
statistics which agree at every degree below four. We now ask for an
exact bound on the **order of the largest necessary query**, distinct
from the number of scalar queries.

## Analytical prediction before implementing the check

For a real-valued additive statistic of unrooted forests, use the rank
of the marked root-gluing matrix in [the definitions](connections.md).
Suppose both possible teachers have rank at most $m+2$ with $m\ge1$.
Let $L_0=0$ and define

$$L_m=\max_{1\le j\le m}j(1+L_{m-j}),\qquad
D_m=\max_{1\le j\le m}(2j+1)(1+L_{m-j}).$$

We predict that agreement on **all ordinary trees on at most $D_m+1$
vertices** implies agreement on all marked forests and that no smaller
order works uniformly. Here $D_m$ counts edges. The predicted first
orders are 4, 7, 11, 16, 26, 36 at ranks 3 through 8. A width-four
learner should use at most ten scalar queries, including its first five
and no marked labels. At rank four the separate scalar query lower
bound we expect to prove is nine. Do not infer that the exact order
bound proves optimality in query count or computational cost.

The proposed argument removes the unit and detached cost directions.
A residual word uses a single letter, a unary operation increasing edge
weight by one, and an associative product adding weights. The length
of an irreducible word should obey the first recurrence by counting
distinct prefix weights. At a centroid of a smallest differing tree
the product of any nonempty set of branches with total length at most
half should be irreducible. The largest branch together with shorter
ones should then imply the second recurrence. For sharpness, try a
chain of truncated power algebras of sizes given by an optimal
composition. Use the antidiagonal form and couple adjacent blocks at
their ends. Vary only the terminal overflow coefficient. The exact
cutoff is an analytical conjecture developed here by human-directed
analysis. It is not a trained model output.

## Falsification and synthesis

* Prove or reject both recurrences, including degenerate forms,
  singular initial path probes and invalid cancellations across shapes.
  Check associativity, invariance of the symmetric form and root
  transfer. Try to find a smaller distinguishing ordinary or marked
  input. An upper-bound proof must not assume a positive definite
  form or independent branch labels. Include isolated vertices.
* Generate the witness family from the recurrence. Verify early orders
  by independent unrooted tree enumeration including the full cutoff
  where feasible. Use compressed recursive descriptions and exact
  arithmetic to test larger orders. Test the integer partition step
  against exhaustive search. Avoid claims of asymptotic efficiency of
  naive enumeration.
* For the width-four learner use the actual scalar-query API. Detect
  both an isotropic first residual and an unseen star direction.
  Include the previous distance failure, the two review challenges,
  the hardest seven-site pair, and examples from a generator of
  symmetric algebras. Test replay from weights on marked cases not
  queried during training. Retain an unmodified copy of the five-query
  result and charge all extra labels.
* Test whether experience can improve query order. Separate any
  learned selection policy from the exact rank construction. Compare
  equal scalar budgets with both fixed probe orders, a strong adaptive
  control and a learner using the same structural promises. Save
  initial, intermediate and final weights. Register a separate test
  before drawing held-out tasks. Negative transfer and ties count.

The theoretical question is an extension. It does not modify the
earlier sample, weights or reported evaluation. No experiment of this
kind establishes open-ended general-purpose discovery.
