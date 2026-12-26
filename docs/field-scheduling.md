# Replaying a frozen controller under shared CPU load

The [frozen evaluation](field-plan.md) fixes the 12-case batches,
the local checkpoint, prompts, precision, candidate budgets and
paired statistics. A single worker started the complete instrument
panel in ascending batch order. The first eleven language batches
took several hours on a busy shared machine. Batch 010 took 90.20 CPU
seconds and 2,871.77 elapsed seconds. The other forty controllers
are already complete. Controller scores have not been inspected.

Before reading any scored results, we specify this execution rule.
Independently recompute the coded-aperture domain in reverse order of
its intact batches from a fresh checkout. Use at most two workers
sharing one read-only set of file-backed projections. The original
process is undisturbed. Each new worker uses its own tasks and log,
and the same fixed prefix cache. Check the independent scheduler
against both original 12-case pilot batches byte for byte before
accepting any data. The comparison includes every pair of unrounded
digit logits. No pilot tasks enter the scored panel.

For the first complete analysis use the ascending heat records
and the independent aperture records. If the ascending run is
already complete use its entire original record. Require every
overlap to match exactly, retain the duplicate work as a separate
replication cost and investigate any difference before a claim.
Do not choose results according to score. If the second implementation
cannot match the original pilots, fall back to the original run.
The late overlap is a replication of the same inferences and
cannot supply a third proposal to any controller. Run the original
independent panel reader and frozen scoring code after assembly.

The concurrent scheduler charges thread CPU time separately and
records total process CPU and elapsed time. Overlapping elapsed
times must not be interpreted as a single elapsed total. The
additional repetition is a verification expense. Model loading,
the duplicate reference setup, fixture replay, and storage of the
read-only layer files are separate from the submission budget.
The 522,640,096-byte third-party GGUF and its intermediate arrays
are excluded from the published files.

## Execution notes

An environment restart interrupted the first ascending run during
batch 011 and the independent replay before it produced any scored
batch. We checked the existing 11 pairs of result and timing files
by their digests. The original frozen driver resumed at batch 011
without overwriting a receipt. A second issue concerned the independent
replay's first timing receipt. The fixture comparison had passed but the
new timing directory did not yet exist. We created it in the clean
checkout and repeated the run at the unchanged public revision.
The distributed scheduler now creates that directory itself. A
regression test starts with a missing parent directory.

Failed starts and partial batches have no complete execution receipts.
The completed timings therefore give a lower bound on resources spent
across the entire study. No scores, prompts, weights, ordering within
batches or generated specifications were changed to handle these events.

A later interruption occurred after ascending batch 017 and nine
aperture batches 027 through 035. A further restart reached model
initialization but produced no additional scored batch. Each restart
began by hashing every completed batch against its timing record.
The successful restart first checked both pilot batches, then resumed
the ascending run at 018 and the reverse run at 026. The ascending
run used its own initialization and the reverse run did the pilot
comparison. The first nine reverse batches have individual thread
CPU and elapsed times. Their process could not save a final
process-wide timer across the interruption. Retained individual
clocks do not recover the missing process total.

The [assembly tool](../bench/field_archive.py) preserves a first
selection record. It checks each digest and compares every shared
batch byte for byte before copying. A late replay adds timing evidence
and checks the independent scores against the original run. The
selection cannot be changed when more batches become available.
Both ordering rules and a one-part-in-a-billion logit discrepancy
are exercised in [the tests](../tests/test_field_archive.py).
An additional check on the actual pilot stored its two batches
separately and reconstructed both complete comparisons. All 1,081
proposals and 120 precision proofs gave identical reports.


## Final reconciliation

At the first complete panel, batches 000–022 had finished in
ascending order. The independently computed aperture batches
018–035 were complete. All five overlapping batches matched.
The [selection receipt](../results/field-time/selection.json)
fixes 000–017 from the ascending run and 018–035 from the independent
run. It was never replaced after scoring.

The ascending execution was interrupted again after batch 025 and
after batch 028. It first rechecked all previous receipts, then
loaded at 026 and 029 respectively. The session ended after 034 while its original process
continued in the background. A later invocation checked the
35 visible receipts. When it reached inference all 36 were
already complete, and it launched no further model load.
No duplicate receipt was used to change this selection.
The complete ascending experiment reproduced the selected audit and
summary byte for byte. All eighteen aperture batches, including
the logged digit scores and decisions, were byte identical.
The [replication record](../results/field-time/replication.json)
retains all completed duplicate costs and the original and replay
initializations. The [independent clock reader](../verification/field_clocks.py)
reconstructs the separate totals.
