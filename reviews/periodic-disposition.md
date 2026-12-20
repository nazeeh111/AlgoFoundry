# Resolution of the width-free bound review

The [bounded internal reading](periodic-review.md) used a fresh context
and no parent conversation. The following changes address all findings.

1. Fix the block across the entire asymptotic sequence. The note now
   gives the separated-support counterexample. Its lower bound of 4/3
   relative to the benchmark is also tested for four distinct orders.
2. Direct coefficient multiplication now covers the actual repeated
   blocks, including orders 55 and 19, both nonzero remainders and
   single consecutive rows. The tests exposed a redundant trailing zero
   in the lifted polynomial. The generator now trims that padding.
3. The minimum-count question starts at five. The three-point
   construction and its ordinary gain are tested separately.
4. The local calculation is named `peak_moments`. The value 64 at
   minus one in the counterexample is verified. Public generation
   either uses the proved average or checks complete determinants.
   The note now gives the local trap explicitly.

All seven tests passed. The result is an asymptotic statement at fixed
period and fixed block. No finite-order optimality or uniform result
over growing periods follows from this calculation.
