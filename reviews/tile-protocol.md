# Pre-registration review of the tile experiment

A fresh reader examined the proposed test before generation, including
the controllers, sampler, planned audit, statistics, two training
receipts and development summaries. The reader found three points
requiring attention.

* **Duplicate batches.** The first check excluded overlap with earlier
  batches but missed repetition inside the historical set. We now check
  both. The [development archive](../results/tiles/development.zip)
  records 164 distinct historical batches with maximum multiplicity one,
  and eight distinct development batches. None of the 64 development
  schedules recur among the 1,708 historical schedules. The independent
  score reader requires the matching identity receipt. Replacing its
  zero overlap count by one is a rejection test.
* **Blinding.** The first reading packet omitted the shared stream
  encoders. We checked the [original encoding](../algofoundry/committee.py),
  [independent encoding](../verification/committee_inputs.py) and
  [native reader](../src/committee.hpp). The added test inverts all
  pilot verdicts and removes identifying family, radius and weight
  information after constructing the schedules. Both encoders still
  produce identical input bytes for every batch. The independent
  replay checks the eligibility of each actual purchase and all
  11,634 development states.
* **Corrections.** The initial lock must remain immutable. Any repair
  after registration requires a separate amendment identifying the
  original seed, affected inputs, decisions and evidence.

This was a bounded review of the pre-test protocol. The comparisons
on unfamiliar families could not be evaluated from the pilot.
