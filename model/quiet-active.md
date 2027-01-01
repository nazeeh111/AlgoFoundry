# Active training of a program ranking

**This is a 446-byte fitted model.** It chooses a candidate score for
a hidden signal decoder. A planner computes the proposals with the
shortest guaranteed remaining search. The learned ranking decides
which of those to try. The separate training algorithm recovers
all successful candidates for an instrument using a verifier that
reveals just one failure per rejected proposal.

[Trained weights](quiet-active.zlib) ·
[Training policy](quiet-acquire.zlib) ·
[Acquisition theorem](../docs/acquire.md) ·
[Update code](../algofoundry/quiet_active.py) ·
[Paid training histories](../results/routed/acquire-trace.zlib)

## What was fitted?

Use the [earlier development examples](../docs/field-trial.md#what-the-designer-and-learner-have-seen).
For each instrument learn the entire label vector by paid proposals.
When the acquisition policy terminates, add one to the weight of each
successful program. A rejection can eliminate many proposals, and
an acceptance can certify many successes.

| Training through | Examples so far | Paid calls so far |
|:---|---:|---:|
| Bucket | 19 | 171 |
| Drop | 24 | 216 |
| Exchange | 35 | 325 |
| Triangle | 42 | 381 |

The released weights are the **third checkpoint**, selected after
the [priority analysis](../docs/priority.md). Omitting Triangle had
helped on two exposed cohorts. The last checkpoint is also
recoverable from the trace. This is a retrospective model selection.
It needs fresh evaluation before drawing a prospective conclusion.

The replay checks that every acquired hit is equal to the hit from
an exhaustive sweep. The selected ranking therefore produces the
same decisions as the previously analyzed `subset11` rule on the
entire problem class. It does not use the earlier signed tie break,
retrieve an example or reuse answers across test instruments.

## Run a real search

From the repository root with Python 3.12, use the four-event
instrument that certifies the nine-call lower bound.

```python
from algofoundry.quiet_active import Experience, load
from algofoundry.quiet_acquire import load as collector
from bench.acquire_fit import oracle
from verification.acquire import lower
from verification.quiet_game import concrete

order = sorted(concrete(lower()["base"]))
verify, paid = oracle(order)
labels = collector().recover(verify)
print("Training calls", len(paid))
print("All valid programs", labels.identifiers())
example = Experience().update(labels)
assert sum(example.counts) == 7

verify, paid = oracle(order)
result = load().policy().search(verify)
print("Discovery calls", paid)
assert result.solved and len(paid) <= 7
```

An acquisition callback may receive further calls after acceptance.
A discovery callback stops at the first acceptance or a proof that
no score in this library works. Both operate on one fixed instrument.
The order need not be known to either policy.

## Files, costs and limits

The weights are a zlib stream over canonical JSON with the task
count and 644 integer counts in the order `algofoundry.quiet_balance.IDS`.
The SHA-256 of its 1,386 uncompressed bytes is
`57aa7211cad53f6cc966eca780797e573f7f34cf7ea6a0e0f1597a8baacb653f`.
The training policy contains 168 sparse changes to a deterministic
query rule. Its separate 3,325-byte file is unnecessary at inference.
The planner and inference caches add memory beyond the weight file.

The acquisition journal stores ordered source indices, paid
program and reply pairs, all successful labels, and the SHA-256 of
every block's resulting weights. The `probes` portion is a separate
audit on previously exposed data. It does not update weights.
Run `sh tools/check-acquire.sh` to rebuild and verify these results
in memory. No accelerator or network access is needed.

This model presupposes the private-symbol assumptions and fixed
integer grammar. Its worst-case seven-call discovery budget comes
from the planner. The sixteen-call label acquisition guarantee
comes from the finite policy and rank bound. The regression suite
traverses every nonempty state reached under the fitted discovery
ranking, checking all failure branches against the depth at their
parent. A rejection without a surviving envelope ends the search.
Claims about learned
transfer require a separate experiment. The ranking has no
mechanism to add features or change the candidate language.
