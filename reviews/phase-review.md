**One medium-severity qualification.** The fixed-width minima, the directional expansion, the sharp \(1/2\) limit and all eight numerical intervals survived independent checks. The analytic limit needs an explicit distinction between the finite experiment and its infinite extension.

**Medium — `docs/sensitivity.md` lines 176–178 and 197–198, `docs/sensitivity-plan.md` lines 34–35, `bench/sensitivity.py` line 20.** The experiment uses \(q=200076084670672923/10^{18}\). The certified bracket places \(t_*\) between \(0.20007608467067292395\) and \(0.20007608467067292398\). If the code’s fixed decimal is used indefinitely, \(d/\sqrt N\to q\) and the scaled difference tends to \(A(q)/F_0\). This is strictly below \(A(t_*)/F_0\). Near the bracket, \(r'=\tfrac12\tanh(ru/2)\), \(\alpha'>0\), \(F''>0\), and hence \(A'=2\alpha'F'+(2\alpha-u^2)F''+F-uF'>0\).

The difference is detectable by integer arithmetic. At \(r=120\), the fixed decimal gives \(d=230672020574359138\), while **both** certified \(t_*\) endpoints give \(230672020574359139\). For all eight recorded widths, both endpoints and the decimal give identical floors. Resolve by specifying \(d_N=\lfloor\sqrt N t_*\rfloor\) for the theorem and recording that the finite substitution gives the identical integers at all eight widths. A reader check against both endpoints would make that observation reproducible. No numerical table changes are needed.

**Most discriminating fixed-width check.** I reconstructed the compressed objectives using exact integer binomial sums and checked the real dual, median signs and integer neighbors. The following are bounds on excess over the real optimum, in trillionths.

| Depth | Case | Lower | Upper |
|---|---|---:|---:|
| 101 | Best continuous \(w\) on the only plausible row | 9,999,510,151 | 9,999,510,211 |
| 101 | Floor of that median | 10,009,077,231 | 10,009,077,291 |
| 101 | Ceiling of that median | 10,006,640,964 | 10,006,641,024 |
| 102 | Feasible integer witness | 9,999,553,575 | 9,999,553,635 |
| 120 | Better adjacent continuous row, p16 | 9,997,583,761 | 10,001,436,605 |
| 120 | Other adjacent continuous row, p16 | 22,448,842,637 | 22,452,742,978 |
| 121 | Feasible integer witness | 621,283,765 | 625,100,841 |

At 101 the continuous solution passes 1% and both integers fail. At 120 even the smaller lower bound exceeds the tightened cap of 9,996,000,000 by 1,583,761 trillionths. The better 120-bit row is exactly the 101-bit row multiplied by \(2^{19}\), so the p32 continuous interval also applies. Convexity excludes farther rows and doubling covers previous depths. These checks support both claimed minima.

**Other checks.** The \(O(e^2)\) expansion is uniform for both signs on a sufficiently small fixed closed neighborhood of \(t_*\). The quadratic growth argument handles the nonsmooth finite minimum. Rounding at fixed integral \(v\) adds an upper error \(O(\tau^2+e^2)\), sufficient at \(j=m\), where \(\tau=O(e)\). The competing phase spacings, both parities, the \(1/r\) construction and the \(N^{-1/4}\) variant support the stated conclusions. The latter proves a lower bound of \(3/8\) only.

I independently recovered all eight pairs of profile intervals and all eight scaled intervals, including the full binomial expansion at \(r=12\), and reproduced the printed constant bounds with high-precision arithmetic. The direction was positive in all eight cases. The timing sums agree with the reported rounding. I could not run the supplied command end to end from this packet because the raw `results/sensitivity-cost/` files and four hashed `algofoundry/` inputs are absent. That limits the provenance check. The arithmetic above used the pinned certificates directly.

**Files read** — all 23 packet files, comprising `work/sensitivity-brief.md`, `docs/{sensitivity-plan,sensitivity,wide-certificate,compressed-objective}.md`, `bench/sensitivity.py`, `verification/{sensitivity,compressed,wide,missing,missing_constants}.py`, `results/compressed/critical-48-1.json`, `results/{sensitivity-verified,sensitivity-check-cost}.json`, and `results/sensitivity/{inputs,12,16,20,24,32,40,48,56}.json`. No edits made.
