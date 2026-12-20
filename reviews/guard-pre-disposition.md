# Decision on readiness for the two panels

The [internal reading](guard-pre-review.md) used a fresh context and
a fixed packet. All four findings were accepted before target scoring.
The initial training runs are retained. Two more sets of five policies
extend the comparisons. The full [protocol](../docs/guard-freeze.md)
includes the added controls and decision rules.

1. **Affine constraint.** The order-three exhaustive reference in
   [the tests](../tests/test_guard.py) enumerates integer rows by
   absolute sum, without any Chebyshev coordinates. It agrees with
   the full and restricted solves. Changing gain two to one gives
   the empty set since an odd gain requires absolute sum at least
   eight by evaluating at minus one. The first mutation test expected
   a nonempty wrong-gain answer. We corrected that expectation and
   separately included a sign-reversed nonempty answer. The panel
   now directly checks the binomial moments of every accepted stencil.
2. **Order and batch membership.** In addition to rearranging individual
   source examples we permute intact batches across cycles at each
   common position. The tests match entire batches byte for byte as
   multisets at every position. A second synthetic control retains
   the empirical zero mask, depths and widths. We make no causal
   attribution to the success filter in isolation.
3. **Terminal cost.** Both full-vector probes and the retained
   candidates are charged, with both components also retained. The
   singleton fixture charges three evaluations. The solver tests
   both ends even when they coincide.
4. **Run identity.** Dictionary construction has a separate clock.
   The timing code sets and checks the Accelerate BLAS setting on
   the test Mac. Receipts cover task, input and answer files, runtime
   and the ordered 36 measurements. A changed identity, duplicated
   method or extra worker fails validation.

The nine revised unit tests passed. The estimates from source
development are distinct from the planned held-out evaluation.
