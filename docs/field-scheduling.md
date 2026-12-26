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
