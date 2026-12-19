# Evaluation design review

A fresh-context Stack+ model reviewer read packet
f58b3f42e98f0707163160cb02545a6ed44f3cc99da12911a4c7a8fd910ed7fb
before final testing. The following changes precede the score lock.

* R6 accepted. Both beam and rollout now retain partial and finished greedy
  continuations as soon as they are found, including at cap interruption.
  The 16-tap regression reaches the optimum at state four and preserves
  the three-step witness after the search reaches its 17-state limit.
* R7 accepted. Condition on five runs and resample masks within family
  and source parity. Percentile intervals are approximate. Add simultaneous
  bounded-mean bands and specify separate learning and accumulation criteria.
* R8 accepted. Verify the training maximum, channel separation, known
  development fingerprints and uniqueness at admission. Measure local
  overlap separately. The holdout applies to the trained model.
* R9 accepted. Require the execution manifest on all fresh runs and on
  resume. It includes the actor files, reference models, source, distributions,
  actual input digests and native binary. A test injects weight and split drift.
* R10 accepted. Report end-of-discovery CPU and total CPU separately.
  The archive records the changing path by common-prefix deltas. A separate
  interpreter rebuilds left-associated programs for every credited cutoff
  and verifies all their integer coefficients.
