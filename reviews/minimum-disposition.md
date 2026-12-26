# Retained evidence and its scope

A fresh Stack+ reviewer (`minimum_review` with `fork_turns=none`)
read packet `396eb3b5fb3247e3842ae233f85019b64f0492f152a36484fb2a13629d42836b`.
The [original return](minimum-review.md) accepts the minimum under the
specified model. Its independent observations concern a bounded review.
The two issues below were independently checked in the project.

**M1. Winning paths and necessity.** Accepted. We now name the 870
labels as those on the union of all winning trajectories. This is
one reason that an observation is indispensable. There is another.
An outcome used only to exclude rivals can also be essential.
The corrected report fields are `on_winners` and `additional_needed`.
Neither change affects an inequality. A [separate full-table
check](../verification/indispensable.py) erases each reachable
outcome in turn. It finds all ten further outcomes listed in the
review and eight more. That [classification](../results/minimum-log/indispensable.json)
uses all 4,211 reachable outcomes. It does not enter the minimality proof.

**M2. Selected basis.** Accepted. The choice of inactive coordinates
is part of the input. The geometry digest binds these indices.
The [regression test](../tests/test_minimum_log.py) rebuilds both
invertible bases for the indicated cyclic example, obtains root scores
−996631 and −998539, and verifies opposite first paths without querying
any terminal label. We counted twelve cycles and ten surfaces where
the optimum has extra zero coordinates.

**Shorter lower witness.** Independently confirmed. Dropping
`cycle-08-05-shift / 0111` and `2-031 / 01000` from the audit
successes changes the maximum summed surplus from 92,646 to 92,653.
The remaining 16,043 units still require 402 additional outcomes.
The [149-success proof](../results/minimum-log/shorter-check.json)
uses 1,421 observations in total. The original 151-success witness
remains available to reproduce the optimizer's output.

The discovery algorithm was separately rerun from the original
specifications and gains. It exactly reconstructed both the 1,272
observations and the 151-success lower witness. Across 24,829
prefixes the [comparison](../results/minimum-log/alignment.json)
found zero differences in the relevant integer scores. Times in
the experiment history are measurements of that environment, not
claims about a general runtime.
