# Bounded internal review of the measurement theorem

The following is the final return of the fresh-context Stack+ reviewer
`law_review`. The parent conversation was excluded. Review covers only
the packet. This is not external peer review.

**Packet** `a38b1d10a1fde196cb5879e724d57f692abcee2c765b3c3a04933d197e0dcf6a`

**Recommendation.** Publish the theorem and the scoped learning result after strengthening the verification and documenting the sampling condition. I found no mathematical blocker. The multiplier identity justifies both substitutions, including the isotropic case. Projection after a failed Gram test pays for the second probe. The eight-parameter and six-vertex lower bounds hold.

**Medium — independent verification.** `verification/law_results.py` lines 110–127 omit the detached-coordinate laws. A concrete negative fixture even survives the five edit examples. Use a unit \(e\), \(c^2=cx=0\), \(x^2=2c+2x\), readout \((-5,1,0)\) in \((e,c,x)\), and \(Ue=e+c,\ Uc=c,\ Ux=16x/5\). Export in basis \((e,c+x,x)\), derive the Gram from the product and set the marked map by the checker's rule. Every ordinary tree scores \(n-6\). The five checked answers are correctly \(2,6,0,0,0\), yet the fully marked three-vertex path gives 50 instead of 0. Require \(D^2=0,\ UD=D,\ Dy=B(D,y)D\) for the exported detached vector \(D\) and every basis vector \(y\). Reject this fixture and recheck all exported models. This demonstrates a checker gap, with no evidence of a defective released fit.

**Medium — causal scope.** The totals reproduce 768 versus 888 labels on 96 promised tasks. Both fixed orders and the supplied formula match the learned fit. The result supports identification of a recurrence in human-selected coordinates. The 75-to-76 jump depends on the uniqueness gate. I independently recovered the seven support counts \(6,76,76,76,76,76,76\). The five-profile result is correctly retrospective. A discriminating deployment check would inject the saved 75-profile alternative into `Completion` with policy fixed, confirm identical observations through first inference and changed predictions on all 114 cases, then restore the selected weights and recover the traces. `verification/sparsity.py` lines 66–72 currently evaluate the alternative separately.

**Low — distribution.** `docs/law-plan.md` lines 50–53 describe independent parameters. `algofoundry/train_laws.py` lines 54–66 sample each rate pair without replacement, forcing both modes to vary. Disclose this conditioning. The 221 unseen policy observations count rows absent from training, with no distinctness guarantee.

**Evidence limits.** The packet contains summaries and verification code. Independent-checkout training, full task traces, timing records and freeze chronology could not be independently reproduced from these members.

**Files read** — all 26 members. `docs/{laws,law-plan,law-freeze,law-replay,sparsity-plan,radius,extension}.md`, `algofoundry/{extend,realize,laws,law_trial,train_laws,score_families}.py`, `verification/{law_results,law_weights,sparsity}.py`, `tests/sparsity.cpp`, `results/{law-inputs,law-overlap,sparse-prefix,sparsity,laws/summary,law-output/summary}.json`, `work/{law-review-brief.md,sparse-second.log,weights-proof.log}`.
