# Review of the additional instrument analysis

A reader given a fixed copy of the [argument](../docs/instrument-reach.md),
protocol, range and response summaries, correction records and two
correction programs reconstructed the 38 patterns and confirmed the
logic of the correction bound, conditional on those summaries.
The reader did not have the raw archive and could not independently
recompute the physical prices or subset counts from those inputs.

The review identified an ambiguity about stopping. The recorded class
requires a retry after failure. Truncating a real failure at the first
miss must not earn the one-unit price of a successful retry. We added
a [test of both kinds of retry](../tests/test_reach.py). The original
scorer and independent replay accept both intact traces and reject
both withdrawals. The protocol and evaluation were left unchanged.

Separate local runs recomputed all 4,468 prices without cached proofs,
generated the tick matrices directly and counted subsets by layout type.
The [reproduction commands](../docs/instrument-reach.md#reproduce-from-the-repository-root)
run these checks against the actual public archives. They agree with
the summaries. The hypothetical corrections neither change the
original results nor establish that a practical policy reaches the bound.
