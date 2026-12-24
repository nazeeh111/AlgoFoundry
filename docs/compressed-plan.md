# Can one short polynomial certify every candidate?

The [phase tests](wide-certificate.md) establish an exact minimum in
time polynomial in the bit length of the width on a set of density
one. Both they and the [central-band tests](central-band.md) can
leave a case unresolved. The cost of calling an exact fallback on
their exceptions is unbounded by those density and timing results.
All earlier widths, including all 74 former exceptions, are exposed.

## A uniform target

For every width and an integer p at least eight, return an actual
filter at the one percent noise allowance. Prove that no shallower
filter works even at allowance $0.01-2^{-p}$. Use time polynomial
in p and the number of bits in the width. An exact minimum requires
exclusion at the full allowance, which is a separate outcome. Never
report success at the tighter allowance merely because the error
interval overlaps it.

A candidate construction uses a polynomial in the distance from
the center of the binomial row. Truncate the alternating factorial
series for the ratio to the central weight. It terminates and has
a bounded remainder in a band of order $\sqrt{Np}$. Outside the band,
use a sign-sum concentration bound and a uniform fourth-moment
inequality for the whole two-dimensional family of candidate filters.
The goal is to replace a sum with N terms by one whose interval
masses are short polynomials, with a stated relative error for
**all candidates simultaneously**. Test whether the proof extends
to any fixed degree of the polynomial multiplying the binomial mass.
This is an analytical follow-up, independent of the neural policies.

## Checks to run

* Verify the ratio identity at integer points, every truncation
  direction, interval sums and uniform inequalities on small instances.
  Use a separately implemented certificate reader. Test mutations of
  depth, filter, real solution and lower evidence.
* Recheck all 74 previous exceptions, the 30 neighboring predictions at
  exponents 10 to 19 and all 14 overlap cases from the window study.
  Use p = 16. Retain every unresolved exact claim. Compare with the
  earlier proofs. Measure cost and peak polynomial size separately.
* After publishing this plan, test difficult large widths without
  scanning results for a favorable case. For
  $r=24,32,40,48,56,64$, set $X=2^r$ and take the three nearest
  consecutive integer offsets centered at
  $\lfloor\sqrt{2t_*}\,X^{1/4}+1/2\rfloor$. Use $N=X+4+\ell$,
  including all three offsets. The transition result in the
  [window study](window-law.md) leaves this shrinking neighborhood
  unresolved. Use the rational approximation
  $t_*=200076084670672923/10^{18}$ for choosing the offsets only.
  Test at p = 16, then at p = 32 on every uncertain case. Price any
  additional refinement separately, and compare every available
  earlier method on the same widths subject to its resource limit.
  Avoid expansion or storage of the full row on the large cases.
  In the comparison use the central-band solver only where the
  central band has fewer than 100,000 terms.
* An analytical prediction to try falsifying is that even this
  transition is not centered at the leading critical constant.
  Compare changes in the least precision at integer offsets with
  any subleading corrections derived later.

No new large-width calculation using this construction was run in
preparing the plan. All setup, solver, checker and refinement times
will be distinguished. The design time excludes expanding or
applying the resulting N coefficients.
