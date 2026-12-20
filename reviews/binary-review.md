## Independent review

Packet `cd4a77b45588f06abe58158fc626a4314b10a9c9855b306887c5ac56f357ff92`. I read all 27 members, covering the review brief, plan, documentation, three kernels, benchmark sources, tests, verification scripts, three checkpoints, saved results, Lean modules, formal README and audit logs.

**Intended result.** The hand-designed compiler should preserve arbitrary deterministic, constant-time Boolean rules indexed by arity and incoming population, with state-dependent costs and representable intermediate sums. The formal result concerns a specified comparison, calibration and matching grammar. Neither result establishes that training discovered the compiler.

**Assessment.** No release-blocking mathematical discrepancy found. The virtual-tree proof accounts for detached subtrees, simultaneous changes and equality at a stopping ancestor. The stated bounds follow under the word-operation assumptions. The lower bound is appropriately restricted to parity and pairwise comparisons. My independent in-memory reconstruction agreed with full evaluation on 439,797 small forest, rule and cut combinations. Changing the stopping test to include equality produced 7,735 discrepancies. A useful regression case uses parents `[-1,0,0,1,3]` and the released OR/negation counter. Either cut 4 or 2 alone preserves two savings. Together they leave one.

The Lean packing semantics agreed with explicit matching enumeration on all 5,914 parent-first forests through seven vertices, including the empty forest. Explicit graph messages reproduced the profiles of all 48 encoders on all 32 masks. Exactly four encoders separated profiles 6 and 10, all using negated AND or OR. The theorem requires the three-site calibration and concerns that particular comparison.

### Findings

- **Medium — checkpoint correspondence.** `verification/lean.py` lines 31–44 and 83–92 check decoded JSON against constants and inspect declaration names and axioms. They never compare the compiled Lean constants directly with those JSON values. In `formal/Accept.lean` lines 8–35, changing `learned`’s anchor to false gives the compact encoder, which also satisfies the comparison. The verifier could accept the wrong attribution. The supplied second-round weights currently agree. Resolve by checking generated Lean equalities and concrete theorem types against decoded fields, then demonstrating rejection of that anchor mutation.
- **Low — timing tie.** `docs/binary.md` lines 204–209 credits incremental propagation with 14 wins. CSV lines 560–612 give incremental and unary jumps identical two-cut Prüfer medians of 78.125 ns. Report 13 outright incremental wins, two unary wins, eight generic wins and one tie. Recomputed all 144 summaries successfully, including the 24 generic improvements and 1.77647 median ratio.
- **Low — scratch accounting.** `docs/binary-plan.md` lines 54–56 request separate scratch reporting. `bench/binary.cpp` lines 25–30 records fixed payloads only. Report temporary and retained scratch separately or document their exclusion and bounds for each method.

**Limitations.** These were independent in-memory checks and source inspection. The packet omits dependencies and original forecast records needed for full native, timing and Lean replay. The saved logs support the reported runs.
