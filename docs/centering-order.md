# Different training costs, identical deployed weights

We replayed every order of the four training families, retaining
the cost labels bought at each earlier stage. **The best order
needed 4,848 experiments. The worst needed 6,375.** Both led to
the exact same final policy. This is a retrospective analysis of
training efficiency. It does not establish that the learner can
pick the best order for new problems.

[All 64 update histories](../results/centering/orders.json) ·
[Independent reconstruction](../results/centering/orders-check.json) ·
[Training code](../bench/center_order.py) · [Verifier](../verification/center_order.py)

The unit of discovery cost here is one previously unpriced task
and integer formula. The search programs are specified in the
[centering study](centering.md). The system can try different
programs on its **training** population. At deployment a program
still gets only two attempts. Caching partial supervision saves
trials during fitting, never during the target competition.

## Changing the order

H denotes heat, A aperture, W wave and F fringe. The numbers in
the four middle columns count newly acquired prices. A later update
may return to earlier tasks.

| Sequence | First | Second | Third | Fourth | Total |
|---|---:|---:|---:|---:|---:|
| H A F W | 1,922 | 588 | 650 | 1,688 | 4,848 |
| H A W F, original | 1,922 | 588 | 1,911 | 871 | 5,292 |
| W H F A | 2,836 | 2,062 | 626 | 851 | 6,375 |
| All at once | 5,505 | | | | 5,505 |

The best and worst schedules differ by 1,527, or 23.95% of the
larger cost. Their actually queried sets share 3,831 task and
formula pairs. All 24 schedules together use 9,403 distinct pairs.
Only 2,228 occur in every schedule. Each order purchases its own
labels. The computation reused exactly identical prefixes of the
family sequences with no sharing between siblings.

Thus fitting to smaller sets can lower or **raise** the total number
of training experiments relative to the 5,505 needed in one pass.
Comparing only to repeating independent fits at each prefix would
exaggerate the case for a curriculum. These orders were investigated
after seeing the development population. Choosing the cheapest one
requires accounting for how it was found.

## What the replay proves

At a given stage every previous failure supplies a valid lower
bound. An unseen label is treated as success, the lowest possible
loss. If a program reaches this bound when actually evaluated it
must minimize the full empirical loss. A different choice earlier
in the fixed tie order could have neither lower nor equal loss.
It would have had a lower or equal bound before evaluation and
would already have been preferred. The canonical fit therefore
depends on the set of available tasks while the acquisition cost
can depend on how they arrived.

The audit checks all $4+12+24+24=64$ nonempty ordered prefixes
against a separate sweep and full-data objective. It recomputes the
physical prices first, starts each branch with just the labels
of its parent, and reconstructs every charged query and stopping
decision. All prefixes corresponding to the same unordered family
set agree on the final weights for that set, across all 15 sets.
The historical sequence agrees byte for byte at each stage with the
original training run.

Updating the policies along the entire prefix tree took 50.70 CPU
seconds with previously compiled partitions. This excludes compilation,
implementation development and independent validation. Prices are
cheap in this application. Full disclosure can be faster than a
query-efficient procedure even when it requests far more labels.

Run `sh tools/check-center-orders.sh` in the verification environment
to replay the complete histories. Append `train` to recompute them
before verification. Use `sh tools/check-centering.sh train` separately
to regenerate every chart and the original weights.
