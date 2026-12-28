# Review of the dyadic space bound

[Manuscript and checks](../paper/space/README.md)

A fresh model reviewer received the mathematical draft, the primary
checker, its run record and a statement of the external inequality.
It examined the upper and lower constructions, exceptional dimensions,
partition exchanges, range boundaries and arithmetic recurrences.
The reviewer did not run the code or consult external sources. It found
no consequential gap conditional on the recorded arithmetic and quoted
inequality. This was a bounded review, with no independent peer review
or formal certification of the whole theorem.

One correction matters for replication. Selecting top supports whose
coordinate degrees differ by at most one gives the maximum-degree
bound used in the proof. The reverse implication can fail. For example,
start with all ten pairs on five vertices, remove pairs 12, 13 and 45,
and add pair 16. The six degrees are 3, 3, 3, 3, 3 and 1. Their maximum
is the rounded-up average. They are not balanced. The text now states
only the implication the construction proves.

The main checker now tests the two reported margins of 1.004 and 1.044
separately. A second implementation re-evaluated the finite inequalities.
In dimension 17, shrinking two sides by a factor of four gives the
smallest exceptional lower-bound ratio. The complete layers contribute
8,110 and the surviving layer contributes at least 304 more. The target
is 8,191. Both checkers cover 329,941 small profiles, 209,945 boundary
profiles and 5,105 direct evaluations after polynomial reduction.

The external input is [Matveev, Corollary 2.3](https://www.mathnet.ru/eng/im314).
In its notation the field degree is one, the three height parameters
are two, and the coefficient bound is at most the dimension. The 15-page
paper gives the separate integer certificate for the range before that
inequality is needed. The team checked the specialization against the
original English paper. This check was separate from the draft review.

## Testing the two optimization directions

A direct grid comparison found a tie in the first version of the slot
minimizer. On a five-cell interval with up to two entries, widths four
and eight both cost eight slots. The second uses fewer entries. The
solver now follows equality until an odd count or a strict increase
rules out further ties. Small direct checks cover 687 queries. The
fixed-budget solver confirmed all 512 returned witnesses and the
failure of each immediately smaller budget that can hold the active
cells. On the other 47 instances, the active volume itself is the
matching lower bound. See [the table](../results/tiles/slot-frontier.csv).

The [original learning outcomes](../docs/tiles-results.md) remain
unchanged. The new mathematics and exact search are follow-up work.
Neither the observed gains in admissible shapes nor the analytic
guarantees establish cumulative transfer of the learned policy.
