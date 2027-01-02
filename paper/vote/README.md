# How one vote changes the cost of program discovery

[Read the paper](vote.pdf) · [LaTeX and figures](arxiv.zip) ·
[Full offline kit](source.zip) · [Instructions](checks.txt)

A training example can help the learner choose a program that
**fails on that very example**. The failure also eliminates a
rival. Changing how the learner ranks that rival moves one vote
out of 150 and cuts the worst case from eight proposals to seven.

The [working example](../../docs/quiet-sources.md) uses three
signed magnitudes, 3, 1 and 1. The solver then tackles instruments
that need no arithmetic at all. It sees just one failed comparison
at a time. The paper gives a sharp threshold for the change in
weights and describes every prior that works at the threshold.

## Where the improvement stops

Saving a call in the worst case can cost **four extra calls** on an
individual instrument. A [guarded solver](../../docs/quiet-guard.md)
limits that loss to one against a chosen reference when both face
the same fixed ordering of failures. No deterministic seven-call
strategy can promise zero loss everywhere.

The [registered transfer test](../../docs/field-evidence.md) failed.
Over 177 new feasible tasks the final model used 260 proposals.
Pooling training successes took 257. An intermediate checkpoint
got worse. The [feedback analysis](../../docs/priority.md)
checks which comparisons survive all common reply orders.
The more promising training sequence was chosen after the trial.

## Learn from the verifier

An [active learning algorithm](../../docs/acquire.md) recovers the
labels of all 644 eligible programs in at most sixteen calls on
instruments with the required private readings. Applying it to
the signed pair (2, 1) violates that assumption and recovers only
109 of the 491 successes. The verifier checks this failure too.
Some instruments need at least nine. The [trained weights](../../model/quiet-active.zlib)
took 325 calls on 35 previously seen training problems. A simpler
method without the same certificate took 238.

[Try the interactive example](../../demo/labels/) ·
[Read the model card](../../model/quiet-active.md) ·
[Inspect the registered observations](../../results/field/observations.zlib)

## Reproduce the results

From a checkout or from `anc` in the full kit, use Python 3.12.
The first command checks the nine tables against the records.
The second reruns the experiments and proof checks. The third
compares the interactive example with the Python implementation
and needs Node.js 22 or newer.

```sh
python3 -IBu verification/vote_tables.py
sh tools/check-vote-paper.sh
sh tools/check-labels.sh
```

The [inventory](kit.txt) lists the ancillary files in addition to
the license and guide. The article is an unbranded research draft.
No arXiv submission or external peer review is claimed.
