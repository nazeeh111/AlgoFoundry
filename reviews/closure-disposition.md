# Review of grouped observation selection

A fresh Stack+ reviewer named `closure_review` received only
packet `f80374cbde238b935c47db58f657635f77e2ddbd890f8885efe7a3b012e3d435`
using `fork_turns=none`. The original integrity check passed before
and after review. The [complete return](closure-review.md) identifies
the scope of that review. The stronger family and the general reader
below were added afterwards and checked by the lead.

## G1. Optimality on the separating family

Accepted. The [proof](../docs/closure.md) now computes the exact
gain per label of each initial group, including the shorter demand
on background deletions. It explains both choices for every budget
at least eight. The rerun of the original driver exactly reproduced
every [recorded selection and gain](../results/cover-gap/progress.json).

## G2. Identifiers and finite panels

Accepted. The graph routines now have an explicit integer index
contract. The new [panel module](../algofoundry/panel.py) accepts
integer and string labels together. It assigns internal integer indices,
constructs all required rows and supplies a reader that receives only
the policy plan and the retained observations. The [checks](../tests/test_panel.py)
compare every partial log on nine small panels against all its
binary completions, including repeated paths. Separate tests check
that the lower-level interface rejects mixed indices. All eight
tests of the panel and graph routines passed. The public example
was executed and returned both tied full optimizers.

## G3. Cost of the winning trajectories

Accepted. The original separation applies to observations beyond
the mandatory paths. The total-size ratio there tends to two.
The [shared-task construction](../bench/packed_gap.py) puts
the pair-specific failure labels on the same distraction tasks.
The resulting total-size ratio is unbounded. At 32 attempts the
group method retains 287 labels and the individual method retains
1,153, including 97 compulsory labels for both. The general reader
reconstructed every optimum and omitted replay from both returned
logs on all [five examples](../results/cover-packed/progress.json).

## Limits

The harmonic guarantee concerns approximation, even on small
examples. A checked five-task example needs four extra observations
but greedily selects five. There is no conclusion about the size
of the learned weights or the transfer of training from this result.
