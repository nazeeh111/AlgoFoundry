# What the two-price certificate establishes

A bounded Stack+ review used a fresh `convex_review` worker with
`fork_turns=none`. The [original return](convex-review.md)
corresponds to packet
`f18e2c199b5720a996460ad7bdf3f4bc987fdff8171d74999a06dea2c0a3e3ae`.
The input check passed before dispatch and after the review.
The worker independently checked the facet calculation and the
two alternatives. It did not recheck the separate earlier lower
certificate for the binary observation model.

## C1. Dependence on the disclosed replies

Accepted. The result for 1,272 measurement vectors is a minimum
certificate for the **observed prices**. A reader might have
interpreted the original claim as covering arbitrary price replies.
The [statement and observation contract](../docs/two-prices.md)
now explicitly require that all completions preserve the replies.
Changing a reply tests a separate claim.

The new [direct scan](../verification/replies.py) independently
reproduced 153 and 148 unsettled deletions, including cost 216
and 286 determined trajectories at the indicated optimizer with
`0-001` omitted. The four possible response combinations give
0, 153, 0 and 148 unresolved deletion problems in the order of
the [receipt](../results/replies/checked.json). The full fit is
settled in every branch. The observed parity excludes both
problematic branches.

We additionally searched for a repair covering all possible replies.
An [extension](../results/replies/additional.json) adds sixteen
vectors of twelve scalars apiece. The same independent scan now
reports zero unresolved problems in every branch. The price-query
minimum remains two. The extra numerical measurements are charged
separately. A later search for smaller measurement sets is independent
of the acceptance of this correction.
