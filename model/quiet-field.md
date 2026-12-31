# Ranking local programs across sensor families

[Trained weights](quiet-field.zlib) ·
[Training history](../results/routed/field-fit.zlib) ·
[Code](../algofoundry/quiet_field.py) ·
[Prospective test](../docs/field-trial.md)

This model selects a linear score for locating a marked event in a
network of reporting sites. It is a small integer model. Five arrays
of 644 learned counts rank proposals. A separate planner restricts
each choice to the set that minimizes worst-case remaining trials.

The new model is part of the hidden-instrument studies. The earlier
experiment on scheduling measurements at varying bit depths has a
separate [protocol](../docs/field-plan.md).

## Try a real development case

From the repository root using Python 3.12, run the following code.

```python
from algofoundry.quiet_field import Planner, Policy, load
from algofoundry.quiet_rank import dot
from bench.field_sensors import generate
from bench.quiet_targets import directions

book = generate("four-event-engineering-check", ("pulse", 4, 0))
requirements = directions(book)
agent = Policy(load().rank(), Planner())
answer = agent.search(lambda w: next(
    (d for d in requirements if dot(w, d) <= 0), None))
for w, reply in answer.history:
    print(w, reply if reply is not None else "accepted")
assert answer.solved
```

Use `load().rank("plain")` to remove learned priorities while
retaining the same safety constraint. Other checkpoints include
`signed`, `pair`, `latest` and `field`. The [test plan](../docs/field-trial.md)
defines all controls. The cost of the first planner call includes
constructing the game from the specification. Reuse the same planner
for subsequent tasks. It stores only results of deterministic
subproblems indexed by envelope sets and budgets.

## What changes during training

Every example supplies the complete set of inequalities. We test all
644 programs that pass the comparisons between private symbols.
The counter for a program in this source block increases by one when
the program passes the whole example. Six of the 296 updates have
no successful private-compatible program. Each update records the
address and a bit mask identifying all successful programs.

| Block | Examples | Address convention |
|:---|---:|:---|
| Signed course | 254 | Event count times 10,000 plus the zero-based course index |
| Drop | 5 | One-based earlier panel row |
| Exchange | 11 | One-based earlier panel row |
| Triangle | 7 | One-based earlier panel row |
| Bucket | 19 | One-based earlier panel row |

Masks use ascending [program identifier](../docs/quiet-balance.md#the-problem-and-the-algorithm)
among the private-compatible proposals, least significant bit first.
The five separate blocks allow exact checkpoint and retention
interventions. Training requires no exposure to the new families.

Compare a program's weakest symbolic success fraction first. Use
exact integer comparisons with a common denominator. Break ties by
total symbolic hits, signed hits and program order. At inference only
the derived ranking, the game and the verifier are needed. All 3,220
counts fit in unsigned bytes. The file is 1,728 bytes of compressed
JSON, 7,719 bytes uncompressed with the metadata and final newline.
The planner's working memory can be much larger. The logical size of a
644-bit choice mask is 81 bytes before the key and container overhead.

The SHA-256 of the uncompressed weights is
`9957bd6a7d235a492a95f4cea3120a51301516d8a3123de651ca806eb3f6a1d7`.
`python3 -IBu bench/field_fit.py` refits the counts and checks every
update. The fitter uses the signed course and the original 42 primary
tasks only. Both are public development data.

## Scope

The [private-symbol assumptions](../docs/quiet-game.md) and the
six-feature program library are essential. The planner guarantees
at most seven calls for any ranking here. Learning can affect
which programs are tried and the cost on individual tasks. A good
worst-case bound alone cannot establish the merits of the learned
weights. These examples are simulated. No live sensor or operational
decoder is certified by this study.
