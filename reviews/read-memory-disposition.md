## Disposition

The [independent review](read-memory-review.md) used the trained
tables, observation archive and proof menu. A separate clean
regeneration checked the observations from geometry at revision
[91c4df8](https://github.com/nazeeh111/AlgoFoundry/commit/91c4df8f25055e5c156a1ad836cac0f194cdeda6).
The reviewer reconstructed the six interval counts in reverse order.

I accepted the finding on task composition. Both initial samples
cover 639 tasks. After path overlap is removed, only 548 tasks are
represented on both sides. The corrected [report](../docs/read-memory.md)
and [reader](../verification/read_memory.py) include the two remaining
task counts, a task-matched comparison and the exact means. The
direction survives the adjustment.

The reviewer also found that different threshold placements give
different cross-sample costs without affecting training. I added
the exact minimum and maximum over the product of the legal gaps,
keeping the training assignment and suffixes fixed. Even the
minimum exceeds the one-cutoff cost in both directions. The
[receipt](../results/read-memory-check.json) supplies both concrete
placement witnesses. Neither test identifies the behavior of every
other table with the same training cost and size, and neither
establishes transfer to a new domain.
