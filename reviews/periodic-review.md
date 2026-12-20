# Independent internal review of the width-free bound

Original final return from `period_bound_review`, who received the fixed
packet in a fresh context without the parent conversation.

**Packet** `bbfdced11011d562ee2a4cbeb976fe93d75922030b784350f99558caa61634ad`

**Files read** `work/periodic-brief.md`, `docs/periodic-plan.md`, `docs/periodic.md`, `algofoundry/periodic.py`, `tests/test_periodic.py`, `work/periodic-tests.log`.

**Intended result and verdict.** For fixed prime \(p\), positive order \(k=(p-1)t+d\), \(1\le d<p\), and integer coefficients with gain prime to \(p\), the minimum norm lies between \(\lambda_{p,d}p^t\) and that quantity times \(1+O_p((t+1)^{-1/2})\). The displayed construction achieves linear width. **The main theorem, exact minimum folded norm, and determinant count argument hold under their stated mathematical hypotheses.** I found no blocking mathematical error.

Folding removes each block of \(p-1\) factors at cost \(pR\), with \(R(1)=-1\), preserving the required first nonzero moment modulo \(p\). The triangular corrections in `lift` cancel lower moments exactly. Multiplying the lift by \(H^t\) realizes \(p^ty\) as a fold at every order. The population search can retain one witness per lower moment tuple because a different last moment from any witness suffices. The averaged autocorrelation gives the claimed exponents, exact peak set, and equal curvature. The two squared \(L^2\) estimates yield the claimed Fourier norm error by weighted Cauchy–Schwarz. The signed shifts, recurrence, gain and order calculations agree with the proof. The finite reduction determines the exact folded minimum and asymptotic ordinary minimum. It does not establish exact ordinary optimality at each order or sharpness for an arbitrary prescribed gain held constant across orders.

**Medium — Uniformity over changing determinant products fails.** `docs/periodic.md` lines 200–205, `algofoundry/periodic.py` lines 123–140. The generalization requires a fixed block with constants allowed to depend on it, or independent uniform analytic control. For \(p=3\), write \(V=(1-z)^3(1+z)\), take \(W=2\) and use \(B_m=V(z)V(z^{12m+1})\). Every block passes the consecutive and curvature conditions. With \(J=1-z,\ t=6m\), the two factors \(JV^{2m}\) and \(V(z^{12m+1})^{2m}\) have nonoverlapping translated coefficient supports in their product because \(12m+1>8m+1\). Their norms multiply. At the two nonidentity roots \(V^2=-27z\), so their respective folded norms are \(2\cdot27^m\) and \(\frac43\cdot27^m\). The ordinary norm ratio is at least \(4/3\) for every \(m\), and width grows quadratically. **Resolving observation:** explicitly fix the block before taking the limit. The averaged construction already does so.

**Medium — End-to-end evidence misses the principal branch.** `tests/test_periodic.py` lines 30–57 and `algofoundry/periodic.py` lines 132–140. For every odd prime in `test_exact_outputs`, \(k\le19\) forces \(m=0\) with the default averaged block. No test supplies rows to `generate`. The five passing tests therefore leave the inclusion of \(F^{2m}\) in the generated output untested. **Resolving check:** compare `generate(3,55)` and `generate(3,19, signed_lifts(3))` against independently multiplied products, checking exact order, gain, and folded norm. Include a nonzero remainder case.

**Low — The plan omits the minimum-count exception.** `docs/periodic-plan.md` lines 11–25. The divisibility argument in `docs/periodic.md` lines 240–244 requires \(p\ge5\). At three there is only \(S_1\), so one consecutive lift suffices. **Resolving check:** state \(p\ge5\) for the minimum-\(p\) claim and verify the single row `[0,1,2]` at three.

**Scope caution.** `certificate` lines 110–120 verifies peak moments alone. For \(p=3\), `{1:5,5:1}` passes with `[6,0,30]` but has modulus 64 at \(-1\) versus 27 at the target roots. The current construction has independent determinant provenance. Any broader use needs a separate maximum-set proof.
