# Independent internal reading of the bit-depth result

Original final return from `dyadic_review` in a fresh context with only
the pinned files and no parent conversation.

**Packet** `84377eca06417cd5ad1a1410f0a29de0796fd35bc24150f39bba8be6d9ea1eaf`

**Intended result.** Establish the least dyadic precision meeting the inclusive \(1.01R\) noise budget on each of 20 grids, then prove the precision law for fixed surplus width \(2\le s\le10\).

**Verdict.** I found no mathematical counterexample to the geometric method, the critical-scale lattice spacing, or the one-percent exponent. The finite table has strong reported verification, with one limitation on independent review of the supplied evidence.

**Medium — The packet omits inputs needed to independently verify all 20 thresholds.** `verification/bits.py` loads `results/real-stencils.json` and 20 individual grid files. Only `results/bits/08-15.json` is pinned. `results/bit-brute.json` and `work/bit-brute.log` report zero feasible tuples at the preceding bit across 276,369,817 candidates, but the other 19 witness vectors, endpoint coordinates and boxes cannot be inspected here. The comparison to a one-bit optimum of 61 in `docs/bit-results.md` also lacks its underlying certificate in this packet. The discriminating check is a fresh replay with the pinned real certificates, all 20 full grid records and a binary built from the pinned C++ source. For the comparison to 61, inspect the separate fixed-gain optimum evidence. This limits what the packet independently establishes, without implying that any listed threshold is incorrect.

**Low — Clarify the quantifier on the critical-scale formula.** In `docs/bit-law.md`, “The critical scale,” \(C/n^m\to\gamma\in(0,\infty)\) for powers of two must be understood along selected sequences of widths. If imposed on every successive integer \(n\), then \(C_{n+1}/C_n\to1\) forces eventual equality of adjacent powers of two, contradicting growth. Specify pairs \((n_r,2^{a_r})\) with \(n_r\to\infty\). Taking \(n_r\) nearest to \((2^r/\gamma)^{1/m}\) realizes every stated \(\gamma\). This leaves the logarithmic law unchanged.

**Independent checks.** For the \(8,15\) exhibit I reconstructed \(P=(1-z)^8Q\) with ascending coefficients of \(Q\) equal to \((164,651,1370,1918,1916,1365,646,162)\). They sum to 8192 and reproduce the displayed numerator of norm 5184. A direct dual witness is
\[
g(i)=1+\frac{t(t-30)(t-56)(11t-262)}{705600},\qquad t=(i-7)(i-8).
\]
It alternates at the listed interpolation nodes. The other values at \(t=2,12,20\) are \(-1/35,-184/245,4/7\). Its leading coefficient gives \(8!\cdot11/705600=22/35\). The preceding box contains \(4\cdot21\cdot47\cdot67\cdot46\cdot22=267690192\) tuples, matching the census.

The support argument covers lower-dimensional slices because any slice with a strictly interior point retains its full free dimension. The Gaussian norm convergence is uniform on the fixed-dimensional unit sphere, giving the coercivity needed for optimizing sequences. At critical scale the gain congruence forces \(u_{j_0}\) even, and subsequent parity-constrained rounding has vanishing scaled error. The Gaussian verifier’s interpolation bounds, sign-integral orientations and Taylor remainder directions agree with the proof. The weakest certified ratio, \(1.040937\) at \(s=10\), still exceeds \(1.01\).

**Files read.** All 19 packet files, comprising `docs/{bit-plan,bit-results,bit-law}.md`, `algofoundry/bit_budget.py`, `verification/{bits.py,bit_brute.cpp,gaussian.py,stencil.py}`, `tests/{test_bit_budget,test_gaussian}.py`, `results/{bit-brute,gaussian-bounds,gaussian-witnesses,bits/08-15,bits/summary}.json`, `work/bit-review-brief.md` and `work/{bit-brute,bit-tests2,test-gaussian}.log`. No target code was executed or files edited.
