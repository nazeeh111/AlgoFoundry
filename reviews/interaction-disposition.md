# Disposition of the algebra review

This was a bounded, internal review with fresh context. The available
[returns](interaction-review.md) were received before the review session
ended. The reviewer reported independent arithmetic checks in memory.
Those counts are supporting observations. Our released tests have their
own inputs, denominators and executable verifiers.

1. Accepted. The determinant checker used the number of noninversions.
   We now count inversions and check the identity and a transposition at
   orders two, three and four. The actual determinants are checked against
   their formulas, including signs. No learned weight or prediction changed.
2. Accepted. The interpreter exposes `width`. The serialized field `rank`
   is the factorization width in format 1. It does not certify minimality
   for a new teacher. The proof checker compares both export locations.
   The Python interpreter handles empty forests and exact rational scalars.
   The native projection has a narrower integer input contract.
3. Accepted. The original adaptive repair misses one of the suggested
   challenges. Both the equal-on-paths star pair and the invisible path
   count are permanent tests in `tests/test_interaction.py`. They motivate
   the next study at dimension four. The first model is preserved.
4. The supplied sign rule and matrix products are independently testable
   using the published dense examples and brute-force small cases. The
   new compiled row method is a separate implementation.
