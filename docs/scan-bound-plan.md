# Can a wider coefficient search beat the observed designs?

This follow-up starts while the [frozen search](scan-freeze.md) is running.
We have seen the k=2 through 7 results, in which the unrestricted inverse
ties the binomial control. The bounded learner already fails to find a
solution at k=7. This audit must not replace or tune any frozen method.
Its goals are to challenge a claim of optimality and to identify the
part of any gain attributable to searching, as opposed to learning.

For a nonzero signed vector x let P be its generating polynomial. The
target condition is divisibility by the kth power of 1−z but no higher
power. The scale and common padding from the [wiring proof](scan-graphs.md)
must both be counted. At each of the seven registered widths, try to
exclude or produce a better example **without a box constraint on latent
coefficients**. Use the best supplied or measured module size as a
bound, never as proof.

We plan an exact finite search using the expansion of the quotient
polynomial about minus one. A bound on the sum of absolute coefficients
of P bounds its values under any polynomial test of the index.
Choose a scaled Chebyshev polynomial at each degree to restrict the next
quotient coefficient to a short integer interval. The divisibility of
the degree sequences supplies another congruence. Check this procedure
by exhaustive enumeration on small inputs and retain the search counts
and achieving vectors. Examine whether the restriction on width can be
relaxed for the smallest orders. A completed search at chosen widths
only certifies those widths and this particular module grammar.

The Chebyshev argument is a mathematical idea introduced during the
analysis. The algorithm did not learn it. If the stronger certificate
reveals an improvement, identify the new candidate's source explicitly.
