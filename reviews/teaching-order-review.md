# Independent review of the teaching set

The reviewer was `stackplus_reviewer` in a fresh context with
`fork_turns="none"`. The requirements, artifacts and evidence were
pinned in the local Stack+ review packet below. The review was
bounded to twelve shell calls and 45 minutes. The text below is
the complete return.

**Verdict** — The pinned certificate supports a minimum of **30 distinct additions**. Every minimum repair must include `block-17-24-unequal`, path `001101`. No other record is mandatory. I found no consequential error in the minimum or necessity argument.

**Packet** `837a55445c1b96e82ff69962834ff3e5318c7aca1610958525e6ae335f1682ce`

**Intended result.** One set of equally weighted, balanced-only records must work simultaneously for all \(2^{53}\) libraries. For each library, every augmented optimum must minimize the base-library cost on the original 2,160 records. A tie with a program outside that set fails.

**Evidence and discriminating check**

- The full-library capped minima give \(6993-2330-4634=29\) and \(6990-2326-4634=30\) after excluding the exceptional record. These independently agree with the competitor bill minus the anchor and excess discounts. Since the anchor costs at most 4,752 with 30 additions and delayed comparisons cost at least 4,908, the bound for immediate first-2 programs suffices. The second optimization excludes every alternative first-2 competitor when the exceptional record is unavailable.
- I reconstructed the boundary cases using the stated screened-row charges and the exceptional charges of 3 and 5. The exceptional record plus 28 screened records ties first-2 and first-11 at **4,723**. Thirty screened records without it tie at **4,724**. Adding the exceptional record and 29 screened records instead gives **4,725 against 4,726**. The first two cases would pass a test that checked only whether *some* original optimizer survived.
- I checked all four assignments of rules 0 and 51 against the stored tree. Three disjoint regions cover \(2^{53}\) libraries. At their upper endpoints, the best first-2 historical bills are 4,664, 4,665 and 4,666. The maximum original bill among these ties is always 4,666. The original policy attains each regional bound even at the lower endpoint. Monotonicity therefore carries the tie guarantee to every interior library. The extra rows attain individual lower bounds for that policy, preserving the historical condition on every augmented winner. The corresponding first-11 margins are **1, 1 and 532**, matching the retraining results. Other first actions cost at least 4,850.
- I verified 267 distinct screened records, exclusion of the exceptional record from that group, the exact selected list, and the serialized integer \(\binom{267}{29}=545836841683905957162722273443701124800\). Any screened record can be omitted, proving uniqueness of the common record without enumerating all repairs.
- The learner uses a backward recurrence with nonnegative shifted weights. The independent verifier marks capped rows solved by depth and uses a forward recurrence with signed weights for the historical tie bound. The verifier recomputes the interval cover and the optima. Both approaches use the same given source observations and prior anchors. The 30 records measure the augmentation size. Selection inspects the entire 1,815-record pool.

**Finding — Medium severity, transfer evidence.** `docs/teaching-order.md` lines 162–165 cite `docs/signed-reading.md` for bounds on four measured families. The supplied statement at `docs/signed-reading.md` lines 48–70 establishes original-tie maxima of **98,679 on Wave** and **99,970 on Fringe**. Both transfer by set inclusion and monotonicity under added proofs. The cited statement supplies no maxima for two further families. A source establishing the other two bounds over **all** historical base optimizers would resolve this. Otherwise limit the cited conclusion to Wave and Fringe. This evidence gap does not affect the minimum.

**Scope.** I inspected the manifest and `work/repair/question.md`, `docs/teaching-order.md`, `docs/signed-reading.md`, `algofoundry/teaching_order.py`, `algofoundry/query_order.py`, `bench/teaching_order.py`, `verification/teaching_order.py`, `verification/library.py`, `verification/proof_game.py`, `tests/test_teaching_order.py`, and `results/teaching-order.json`. I independently checked certificate arithmetic, set membership, interval coverage and boundary cases in memory. I did not rerun the full source-log optimizations or inspect the shell wrapper. The historical logs and prior optima were taken as given. No edits made.
