# Pretest review of experiment order in coding

A fresh reviewer examined packet
`6447579d570e61bed6d1508e3a963223bbf80e835c82567065146c3447d39665`.
It contained the protocol, drivers, code, pilot summaries and controls.
The review covered neither the raw test prices nor the later study.
All 270 pilot sign-flip summaries matched independent calculations.
The following findings were accepted before the first public commit.

* **Priority ties.** The hypothetical-failure agent compares a
  first-position fraction floored to ten-thousandths. This can differ
  from using the exact ratio. The protocol now states the rule used
  on the pilot. A two-row example makes the difference observable in
  the experiment bill. It costs four trials under the specified rule.
* **Provenance.** A public commit cannot contain its own identifier.
  The registration tool checks the public main reference and the
  first appearance of the protocol, then writes a receipt over the
  relevant files. Publish this receipt in the next commit before
  calibration. Replay checks the seed, file digests and complete
  trajectories. This establishes the intended chronology of the
  released work, subject to the limits described in the protocol.
* **Incomplete rosters.** Although the calibration verifier checked
  the population, a standalone decision could accept an empty
  conjunction. Require the two complete calendars, 504 and 274
  series, the permitted per-month group sizes and nonempty comparison
  sets. The [tests](../tests/test_air_protocol.py) reject missing
  signals, repeated months, changed label counts and changed weights.
* **Precision of inference.** With six favorable monthly differences
  followed by 36 zeros, the exact one-sided tail is 1/64, but
  grouping consecutive triples gives 1/4. Report the number of
  nonzero episodes and the three-month sensitivity. In particular
  the last two checkpoints tied on every dew-point pilot episode.

The reviewer could check the synthetic comparator arithmetically but
lacked NumPy in that isolated interpreter. We ran the actual policy,
its independent trajectory checker and an intentionally incomplete
trace on that example in the project environment. The public tests
include this case.
