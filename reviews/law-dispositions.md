# Resolution of the independent measurement review

Source packet `a38b1d10a1fde196cb5879e724d57f692abcee2c765b3c3a04933d197e0dcf6a`.
[Reviewer's full return](law-review.md). The instructions requested one
bounded independent pass on the evidence in that packet.

1. **Detached coordinate. Accepted.** Recreated the fixture in
   [the certificate tests](../tests/test_law_certificates.py) and executed
   the checker from `48d47fe`. It accepted the example, gave the five
   expected outputs and gave 50 for two marks on a three-vertex path.
   The correct score there is zero by component additivity. The updated
   checker tests all three identities on the entire basis. It rejects
   this fixture and passed the full 114-case panel, including 194
   task-specific distinct presentations.
2. **Weight intervention. Accepted.** The [new check](../verification/law_intervention.py)
   changes the 77 coefficients directly, with policy, metadata and inputs
   fixed. All eight observations stay fixed, all 114 first predictions
   change and restoration reproduces the complete original records.
   The [result](../results/law-intervention.json) is a retrospective
   causal check conditional on the architecture. It establishes no
   advantage over supplying the classical rule.
3. **Conditioning. Accepted.** The [study report](../docs/laws.md)
   specifies sampling without replacement within each pair of rates.
   The original plan stays unmodified. The policy denominator counts
   rows whose prefixes were absent from training.

The separate fresh Git checkout at `2f192750462fc2b2dfa56df2029bb7c82cd97df4`
refitted the 21 training files and matched each of the 117 output files
byte for byte. This reproduction was run by the lead and was outside
the reviewer's packet. No claim of external replication is made.
