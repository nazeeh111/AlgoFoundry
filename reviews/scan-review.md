# Bounded internal review of the inverse and graph tests

The following is the original final return from `scan_review`. The
reviewer received the fixed packet and no parent conversation. This
was an internal independent reading, without external peer review.

**Packet** `5f88374f5f788e9634689659012980568590f9db17c30b10470d765f3e846807`

**Recommendation — publish after one localized proof correction.** The simultaneous order and degree bounds, stated optimization domains and conditional transfer claim survive review.

**Medium severity · `docs/scan-graphs.md` lines 92–97.** The unrestricted assertion that a middle layer is constant at each type fails when padding places both signs at the same index. Take \(r=3,\ k=2,\ m=1,\ x=(1,0,-3,2)\). Padding gives \(u=(2,0,0,2)\) and \(v=(1,0,3,0)\). Square the degree vector and apply two successive edge extensions, using opposite wirings. After one extension the relay values are 99 and 93. After two, type-zero middle vertices have values **297 and 279**. The certified \(k=14\) example also shares index zero across signs. State unrestricted constancy within each **sign and type**, as `verification/scan_graphs.py` lines 40–58 already implements. The stronger polynomial assertion across signs holds below \(kt_i\). The discriminating check should reproduce that split while retaining the order-nine witness gap of 144. The backward signal reaches \(A_{i+1}\) below its variation threshold in the lower-bound argument, and the degree obstruction closes independently of tree size.

**Independent checks.** Replaying both signs recovered 54,653 choices modulo sign, 78 enumerated widths and 13 justified skips. All 91 width results agree, including 592 and 13,196 with the latter’s 598 copies per population. Separate arithmetic over 875,935 populations recovered all six unrestricted-width minima. Reconstructing the source selection gave 80 survivors agreeing on all 1,250 inputs, then 24 and four. The second generated query alone suffices. The learned forward recurrence supplies the difference operator under the provided inversion rule. Removing clipping alone while retaining the pass cap must reproduce the unrestricted graph trajectory because the kernel never uses the cap. No distinct graph gain from cap learning, later examples over checkpoint four, or the analytic optimization is supported.

**Files read** — all 29 packet members, grouped by directory.

- `work/{scan-review-brief.md,independent-graphs.log,module-rows-first.log,scan-initial-check.log,scan-search-check.log,verify-scan-bound.log,verify-scan-expanded.log}`
- `docs/scan-{graphs,optimum,report,source,extension,plan,extension-plan,target-plan,freeze}.md`
- `algofoundry/{scan,scan_bound,scan_extension,scan_hosts,train_scan}.py`
- `verification/{scan_bound,scan_graphs}.py`, `tests/module_rows.cpp`, `kernels/scan_search.cpp`
- `results/scan-search/summary.json`, `results/scan-bound.json`, `results/scan-certified/10-exact-3.json`
