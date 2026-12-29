# Model card · Identifying a marked signal after collisions

[Weights](routed.json) · [Discovery and training](../bench/routed_train.py) ·
[All observations and updates](../results/routed/training.zlib) ·
[Independent verification](../verification/routed.py) ·
[Proof and limitations](../docs/routed.md) · [License](../LICENSE)

## What the model does

Three events A, B and C each choose one site among at least three.
They can land together. Each site shows a symbol drawn from an allowed
set determined by the subset of events present there. Empty sites
have one fixed symbol. All sites use the same sets. Conditional on the
routing, every combination of allowed symbols is possible.

Find the site that received A. These 96 bytes specify a scoring rule
that works on **every solvable instance of this model**. The rule has
five nonzero integer weights. Its guarantee comes from a separate
finite proof. The fit used only small signed addition examples.

```python
import json
from pathlib import Path
from algofoundry.routed import additive, checked, conflict

policy = json.loads(Path("model/routed.json").read_bytes())
book = additive([{-3, 3}, {-1, 1}, {-1, 1}])
assert conflict(book) is None
program = checked(policy, book)
assert program.select([0, 1, 0]) == 1
assert program.select([0, -3, 2, 0]) == 1
```

On the first input, all three events went to the middle site. Adding
the two negative unit pulses to the positive pulse of three left a
single unit. The fact that the observed unit could be a nuisance on
a different input makes this an informative training example.

## Interface and cost

The field `subsets` lists the eight possible causes in order. A bit
of `mask` selects a membership test. The corresponding `weights` entry
is added to the score of every symbol that can be emitted by that
cause. The largest score wins. Sites absent from the sparse score
dictionary receive score zero. The mask, features and weights are the
whole deployed model. It needs neither a reference example nor the
training archive.

* `conflict(book)` returns an explicit ambiguity witness if recovery
  is impossible. `checked(policy, book)` requires the complete book
  and verifies all relevant score comparisons before deployment.
* `build(policy, read)` accesses five sets for this trained rule.
  Use it when solvability is already established. It has no way to
  verify a promise about the other three sets.
* After compilation, `select` takes one dictionary lookup per site
  and constant auxiliary space. The dictionary holds at most one entry
  per distinct symbol in the selected sets. With ordinary hash-table
  assumptions preparation is linear in their combined size. The input
  must satisfy the signal contract. An illegal observation can give an
  undetected wrong answer.

This is a minimum **fixed subset** for a universal strict scoring
table. A separate adaptive algorithm needs at most four membership
queries per symbol. Certification uses all eight sets. These count
different operations.

## Training and controls

Each training task assigns positive magnitudes to A, B and C. Their
signs vary independently. A site adds its signed contributions.
The fitting program tries all 27 placements and eight sign choices
for every triple in 1 through 4. It rejects 42 of 64 tasks using
explicit pairs of identical observations with different correct
answers. The 22 solvable tasks give 103 distinct comparisons.

For each candidate feature subset in increasing order of size, the
search looks for a cycle of contradictory rankings. For a surviving
candidate, a perceptron update adds the feature vector of the required
winner and subtracts that of a rival. The most negative margin,
including ties at zero, determines the next update. The procedure
stops when all training comparisons are strict. The cap of 256 updates
was never reached on the recorded course.

Each stage adds all tasks at the next maximum magnitude and reuses
earlier examples. Retained weights initialize compatible features,
with others set to zero. The ordering of candidate subsets is fixed.
Here is the measured history. A failure means a tie or reversal on
a logically possible comparison. Columns report counts, with each
row evaluated on the same domains.

| Fit | Selected features | Candidates tried | Updates in this fit | Failures among 103 | Failures among 752 |
|:---|---:|---:|---:|---:|---:|
| Initial | 0 | — | 0 | 103 | 752 |
| Through 2 | 1 | 9 | 1 | 49 | 460 |
| Through 3 | 3 | 38 | 5 | 15 | 96 |
| Through 4 | 5 | 164 | 44 | 0 | 0 |
| Final block alone | 5 | 164 | 38 | 1 | 4 |
| Warm start, final block only | 5 | 164 | 28 | 1 | 4 |
| All examples from scratch | 5 | 164 | 57 | 0 | 0 |
| All features from scratch | 8 | 1 | 34 | 0 | 9 |

Training including control fits took 0.0635 process seconds in one
recorded run, excluding interpreter startup, serialization and
downstream verification. The complete arithmetic census costs
13,824 placements with signs. Grouped comparisons are reused during
optimization. Across the chronological fits there were 50 updates
and 211 candidate masks. Pooling and starting from scratch gave
identical final weights in 57 updates and 164 masks. The two training
procedures did different amounts of work per update.

## Interpretation

Replaying the single task with magnitudes (3, 1, 1) repairs all four
failures of the last-block fit. Removing it alone from the replay pool
restores all four. The [intervention archive](../results/routed/interventions.json)
also contains every single-comparison deletion. No other single
deletion in that experiment caused an error.

The complete arithmetic course already determines the inequalities
needed for this representation. The 752 comparisons are an exhaustive
mathematical certificate over different possible sets of symbols.
They are dependent and include the training comparisons. This is
a development study with no blind performance estimate. Early pilots
tried other curricula, feature subsets and update orders. The special
representation, update mechanism and proof were designed as part of
the research. The model selected the tests and learned their weights.
The experiment cannot establish an advantage for sequential training
over pooled training or a general ability to invent new algorithms.

## Reproduce

From a checkout with Python 3.12 and no additional packages, run

```sh
sh tools/check-routed.sh
```

This retrains all variants, checks every coefficient change against
the recorded history, reconstructs the universal domain, checks the
interventions and tests actual decoding. Read the archived training
data with `json.loads(zlib.decompress(Path("results/routed/training.zlib").read_bytes()))`
after importing `zlib`. The model file has SHA-256
`cc40f70da87f4c078ec9993cb1b29be02d1d79eb3e6748c66da44d9626a5152b`.
