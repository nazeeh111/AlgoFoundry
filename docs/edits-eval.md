# Frozen inputs for charge transfer

The training protocol is in [edits-plan.md](edits-plan.md). No target
evaluation here guides the weights. We know the earlier mesh scores,
the finite certificates and the analytic matching recursion. The primary
forecast uses the first seed and the endpoint-chain pool with the released
source transition. The incorrect count, earlier and reversed source
checkpoints, alternative pools and the scratch fit are controls.
All training histories, the exact output record and generator are in this
commit. Use its full forty-digit ID as the seed. The generator is
[edit_inputs.py](../algofoundry/edit_inputs.py).

## Accuracy

Record each distinct algorithm's predicted savings at every step. Keep
identical codes tied to the same prediction vector. Report counts at the
same query budget, including the first label, and identify priors for
which even one label is inconsistent. Never mask an inconsistent fit
as a successful zero-query initialization. Include all five runs.

The six families are paths, a binary heap tree, a comb, a broom, a
Prüfer tree and a recursive tree. There are eight sizes from 31 to 4,096.
For three random streams per size and family, run the same changes with
three rootings, reversing sibling order in one. Sample without replacement
within an edit set. Include zero changes, all edges, and one, two, eight,
up to 32 and half the sites, dropping duplicate sizes. Topologies of
deterministic families repeat. Rooting variants are stress checks, not
independent trials. Reference answers come from a separate matching
implementation and should not depend on rooting.

On the four existing mesh panels recompute all single and double
restrictions. Compare a static sparse evaluator, ordinary incremental
propagation, a full rescan and an independent leaf algorithm. Include a
small constructed example and a real case, if one exists, where each
individual change preserves the optimum but their union does not.
Check emitted circuits and covers for representative joint failures.
These are retrospective applications. New outputs do not make the
earlier meshes blind tests.

## Timing and scaling

Benchmark one native thread at 256, 4,096 and 65,536 vertices in each
family. Use sizes 1, 2, 8, 32 and n/4 for independent batches of simultaneous
restrictions. Each sparse size gets 64 sets and the dense case gets eight.
Use the same sets for every method. Include complete recomputation, an
ordinary incremental update that can stop when the state stops changing,
and the compiled sparse algorithm. Check against independent answers
before timing and compare each timed output afterwards. Target at least
nine measured interleaved rounds with warm-up. Report CPU against CPU,
elapsed separately, separate index construction, storage and amortization.
Show workloads where the proposed algorithm is slower. No speedup over
all dynamic matching methods is hypothesized. If the sparse algorithm
has a constant-time single-edit path, compare a direct single-edge lookup
as well. The learning target is the optimal count. Index construction,
geometry and all provision of circuit inputs are human engineering.
