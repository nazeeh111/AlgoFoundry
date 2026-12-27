# Review of the transfer manuscript

The Stack+ reviewer read the original packet in a fresh context,
using `fork_turns="none"` and the `stackplus_reviewer` role.
The limit was twelve commands and 55 minutes. The complete
response follows.

**Verdict — narrow revisions before release.** I found no contradiction in the switch, transfer, minimax or minimum-repair results. Two passages need clarification for readers to assess the experiment and its costs.

**Medium — source log provenance.** `paper/transfer/transfer.tex:642–657` describes a two-attempt proposer and 2,160 distinct task–path pairs from 639 cases. Two attempts per case yield at most 1,278 pairs. Five cumulative stages could explain the additional records, but the text never specifies when the attempt budget resets or which runs contribute to history. This matters because the historical sampling process is central to the switch. A breakdown by stage or proposer showing the budget unit, deduplication and resulting 2,160 records would resolve this. I found no evidence that the logged count itself is wrong.

**Medium — the abstract overstates the timing comparison.** `transfer.tex:65–66,862–873,989–992` and `docs/read-results.md:134–149` compare 23.561 seconds for store generation including tree expansion with 3.945 seconds for direct pricing excluding expansion. Those component clocks establish the cost of pricing when expanded parents are already available. They leave the relative cost from a common starting state unresolved. Qualifying the abstract with that preparation difference would suffice. A matched timing from the same parent state would support the broader comparison.

**Low — normalization domain.** `transfer.tex:283–304,326–339,368–375` divides by \(B=\epsilon gR\) without stating \(R>0\). For example, a zero target can have \(K=\mu=B=0\) despite satisfying \(K\ge\mu\). Explicitly restrict the normalized model to positive real optimum or treat the zero case separately. No measured failure was established.

**Independent checks.** I reconstructed the intended model as a one-comparison program charged for purchased observations, with fixed-order stopping monotone in the proof library. The transfer test compares a pathwise lower bound on switched programs against a family-wide maximum over original training ties. The statistical tests and direct-pricing costs are separate.

- I independently projected the hinge generators onto all 66 sensor pairs using integer coordinates in hundredths, intersected constraint boundaries and axes, and deduplicated primitive coefficient vectors. I obtained 64 forms comprising one trivial bound, one singleton and 62 pairs. Removing nonnegativity produced ten pair forms, all present in the stronger set. The only base success support was \(\{2,11\}\). The three stated coefficients for \(U,V,L\) matched.
- Enumerating the eight \(u,\ell,v\) combinations reproduced the switch and maximum mixture regret \(1545/53\). Recomputing the four transfer gaps gave \(2,885,\ 6,054,\ 7,639,\ 8,443\). The prospective refits exceeded the relaxed lower bounds by 36 and 320 weighted reads.
- The capped differences were \(6993-2330-4634=29\) and \(6990-2326-4634=30\). The three construction margins were \(1,1,532\). Reducing the screened companions from 29 to 28 gives zero margin in the first two regions, confirming why strict exclusion of ties matters.

**Packet** `375501fcb52886f6ac291c501ade75cc36ed3532abb523ad712865ac6d51a852`

I read its manifest, `work/transfer-paper/review/question.md`, `paper/transfer/{transfer.tex,repair.tex,signed-data.tex,figures.py}`, `docs/{proof-map.md,read-results.md,signed-plan.md,stronger-results.md,teaching-order.md}` and `results/signed-reads/summary.json`.

I accepted the logs and execution chronology as directed. I did not independently rerun the source optimizer, reconstruct individual sign-flip distributions from raw blocks, or verify the replay scripts’ transitive coverage. The packet review involved no edits or external research.
