# Can a failure teach the model which experiment is worth doing?

The [first neural guard](guard-report.md) reduced complete candidates on
larger graphs and harmed transfer to numerical differentiation. Its
training objective gave credit for separating an individual prefix. A
separator need not remove much downstream work. In a different
[precision solver](bit-results.md) the choice of one coordinate
determines which sections can be ruled out early. This offers a way
to learn directly from the cost of alternative proof trees.

This is a fresh study after inspecting all 20 grid results, Gaussian
limits and compact determinant searches. No claim of blindness on
those problems is possible. The wider research question is whether
experience can teach an algorithmic choice that remains useful when
the meaning of the operators changes.

## Object to be learned

Learn a rule for selecting which coefficient to determine next in
the exact dyadic solver. Experience consists of real feasible and
infeasible sections of the noise polytope. Testing a hypothesis means
resolving at least one candidate integer section by exact rational
calculation. A model can predict cost or relative advantage and learn
through weight updates from the actual work done. Any mechanism that
changes the available coordinate system is separate from the effect
of fitting the weights. Log such changes with their own controls.

The proposed source is uniform-grid numerical differentiation through
degree k at the same order k. Allow varied gains, tolerances, dimension,
noise envelopes, budgets and validated synthetic perturbations in
development, documenting every exposure. Do not inspect held-out
outcomes before fixing the actors, stopping rules, budget, diagnostics
and comparison panel in a public revision. Train progressively and
preserve all checkpoints. Record the uncertainty and negative results.

The intended new tasks are polynomial prediction from equally spaced
past samples and exact data aggregation with bounded measurement
errors. Forecasting changes all required moments, including the
response to the constant signal. Aggregation can use sums over
exterior points. Both retain a polynomial signal model, so success
on this test could not establish unrestricted domain transfer.
A different noise profile or different dimension by itself constitutes
a weaker test. As a further distribution change, investigate cases
where a dominant coordinate is cheaply eliminated and cases where
the next choice has no known early advantage.

## Evidence needed

* First establish that an alternative choice can save significant
  verification work on the source, over both the original narrowest
  interval and strong analytic rules. If it cannot, investigate
  whether the remaining variation is in the representation, choice
  of which value to test, or the objective itself.
* Fix the computational primitive and count all of it at test time.
  Charge failed proposals and computation outside the solver.
  Separately time fresh solves and record the total cost of training.
  Each decision is allowed one learned evaluation of the legal
  alternatives without a lookahead search. Compare additional
  lookahead algorithms separately.
* Start all policies from the same problem, include all registered
  cases and forbid replacing a failed task by an easier one.
  Compare with domain rules, a competitive autonomous optimizer,
  earlier weights, shuffled feedback, repeated experience, recent
  experience and memory. Freeze all parameters at evaluation.
  Identify dependence on stage order and whether an advantage
  continues across several stages. Compare against a strong generic
  solver when a verified one is available.
* The final validity and minimum bit count must not depend on the
  policy. Cross-check with independent real bounds, ordinary integer
  enumeration where feasible, or complete section transcripts. A
  successful early exit needs a witness and an exhaustive proof one
  bit earlier. Test the effect of wrong weights on feasibility.
* Prior work on learned branching and data-driven search makes the
  aggregate win count inadequate as an originality claim. Identify
  a decision or invariant that explains any meaningful advantage.
  Distinguish adoption of a supplied rule from learning a new one.
