# Removing a case from a complete training history

Use this revision and the [five-stage continuous fit](correction.md).
This follow-up was designed after seeing the fit, its controls and
other fixed-direction deletion diagnostics. All examples are exposed.
The driver has been tested on an artificial two-stage fixture with
six records. The main deletion outcomes have yet to be calculated.
The question is whether conditioning on the final pair of score
directions understates sensitivity to the removal of one example.

1. Freeze the endpoints of the fifteenth update, the third challenge
   in stage five. Compute every deletion using the [static index](grid-min.md).
   Verify the weight choice and number of optimal pairs without a
   deletion against the original log. Keep counts over all ties,
   the canonical result and the contribution of tie choice.
2. Drop each of 639 distinct cases once and rerun the full learning
   rule in its original order. An exact common prefix can be shared
   until the omitted case's stage. Recompute all remaining searches
   and proposal directions. An evaluator may cache computations for
   a given problem and path between runs. Each learner has its own
   log and is charged for every distinct outcome it requests.
   Check independent cold starts for indices 0, 189, 249, 459 and 549,
   the first case of each stage.
3. Compare the number of changes in the chosen weights and in the
   action sequence, first-attempt result, final success and summed
   losses on the omitted cases. Separately report improvements and
   regressions. A rescaled representation of the same policy is
   reduced to a primitive common denominator. Distinct coefficient
   arrays can still behave identically. Retain any discrepancy.
4. For each fit report evaluations, including the unchanged prefix.
   Keep time measurements for the shared executions separate. When
   fresh test families become available, evaluate the frozen weights
   and the removal variants on them as a sensitivity diagnostic.
   Selection based on those test scores is excluded.

[Implementation](../bench/correction_delete.py) · [Algebra](deletion.md)
