# Internal review before the forecast panel

Original final return from `forecast_review` in a fresh context with the
pinned files and no parent history.

**Packet** `831f05357f564e5466f548ae974ee536565a4132ec94b66fc682bacfcc79c940`

**Intended result.** Establish the fractional precision exponent for positive weighted forecasts, extend the exact differentiation solver to forecasting and block sums, then isolate whether learning from derivative proof costs improves branching on unseen objectives.

**Mathematical assessment.** The forecast argument is sound conditional on the cited Gaussian certificates. For \(L=s+d-1\) and \(j_0=s-2m\), the first available free coordinate has spacing \(2^{j_0-L}\). Scaling by \(N^m/(C|A_n|)\) produces \((d-1)!/(4^m w_d\gamma)\). The derivative’s additional parity condition does not apply. The one-step factor \(2^{s+1}\), zero-exponent boundedness and eventual integer sufficiency for negative exponent follow correctly. The packet includes the certificate argument and reported bounds, but excludes the rational witnesses and verifier needed to independently reproduce them.

**Exactness assessment.** The alternating primal and dual interpolation, ordered forecast crossings, integer chart and rational section filters appear sound for the stated positive observation weights and offsets. Floating decisions affect ordering only. The off-panel census and adversarial weight tests support this reading. I found no disguised child solves in the neural actor. The lookahead control charges its actual cuts. Final threshold certification remains a separate requirement.

### Consequential findings

1. **High — The robust transfer criterion can pass without establishing that correct feedback mattered.** `docs/section-freeze.md`, Registered decisions, requires beating initialization and stage one. Neither this nor the cumulative criterion requires beating `broken`, which uses the same batches with shuffled costs in `train_section.py:fit`. Both criteria could pass even if scrambled feedback performed equally well. Before scoring, register a separate feedback-specific claim requiring paired superiority to `broken` across seeds and families. Reserve claims of practical superiority for comparisons against the strongest fixed rule.

2. **High — Resume and timing can silently replace experimental provenance.** `section_trial.py:run` writes `inputs.json` before checking existing results. Resume validates only the case key and actor names. Changing the revision seed changes unequal observation bounds without changing those keys or names. Timing revisits only uniform cases, so it cannot detect this substitution. Require identical original manifests, exact saved specifications and matching fit/source hashes before reuse. A changed-seed resume should fail before writing anything and preserve every prior result.

3. **Medium — Source evidence does not yet establish the required advantage over strong analytic choices.** `work/pilot-slices.log` documents the centered `tail` rule reaching 167 sections and 3,456 blends on the historical grids. `work/section-loss.log` reports learned solves on a different development panel without fixed-rule paired totals. Moreover, `slice_data.py:source_tasks` combined with `train_section.py:dataset` makes every development case a 16–24 weighted case, and every first-stage development case dimension four. Run the fixed controls and learned checkpoints on identical source development cases, report paired section-plus-blend costs, and disclose this split restriction. Establish the remaining savings available beyond `tail` before interpreting target transfer.

4. **Medium — Work telemetry omits unsuccessful projections.** `slices.py:Run.descend` increments `projections` only after `options` succeeds. `section_trial.py:Lookahead.plan` also computes child projections for rejected previews without recording them. This leaves the registered section-plus-blend score intact but understates work outside that score. Instrument projection scans where they occur and verify a dead branch and rejected preview against independently counted row visits.

5. **Medium — Some failure paths lose the current case.** `section_trial.py:solve` catches `Exhausted` only. `slices.py:Run.solve` raises `OverflowError` at the bit ceiling, and `examine` raises on threshold disagreement before saving reports. Force each failure off-panel and verify that the original case, method, counters and discrepancy survive, with subsequent cases still evaluated.

**Files read.** All 24 packet files, including `algofoundry/{bit_budget,section_model,signal,slices,slice_data,train_section,section_trial}.py`, `docs/{bit-law,bit-results,forecast-law,section-development,section-freeze,section-plan}.md`, `bench/section_milp.py`, `tests/{test_section,test_signal}.py`, `work/section-brief.md` and all seven supplied logs. No target computations or edits performed.
