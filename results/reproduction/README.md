# Reproduction record

The first checkout was a fresh clone of the public repository, detached
at [484f4ed](https://github.com/nazeeh111/AlgoFoundry/commit/484f4ed9072cc0932c3338b0661a4136b4edd4cd)
with an empty build directory. Git status was clean before and after.
The code was rebuilt serially on the same ARM64 host. All five seeds were
trained into a separate directory using the locked experiment module.
Every weight file and every derived table matched the archived file.
The 15 uncompressed experience logs matched exactly. Losses, update counts,
trajectories and training settings were also compared. The clean run
scored the archived actors after establishing this equality.

[primary.json](primary.json) is the output of
[verification/replicate.py](../../verification/replicate.py) with both
fresh output directories. The evaluation digest covers the canonical
non-timing contents of all 18 files. The verifier first checks the
individual receipts against each run's own manifest. Inputs and source
digests must agree. Native executable digests and gzip container metadata
are build-dependent. The comparison omits the listed timing fields and
the derived CPU-prefix costs. It still compares state-limited incumbents,
trace history, generated instructions, labels, controls and diagnostics
including the full bootstrap summary.

| Phase | User CPU s | System CPU s | Elapsed s |
|---|---:|---:|---:|
| Evaluation replay | 87.54 | 6.92 | 2,752.91 |
| Statistics replay | 1.63 | 0.52 | 65.41 |
| Diagnostic replay | 9.22 | 1.34 | 376.83 |

A separate standard-library implementation rebuilt the input neighborhoods,
computed 10,374 greedy moves without the production heap, checked 5,504
policy selections, and recovered direct 14,184, optimum 10,648, early
10,658 and final 10,675 with 106 final optima. It gave the same values
on the fresh logs. This is an internal clean-room implementation check
on a shared host. It does not provide an independent laboratory replication.

## Independent rebuild of the secondary evidence

A second clean public clone at [1663521](https://github.com/nazeeh111/AlgoFoundry/commit/16635210d738deaa3d0fdbdd8439d7180ce22012)
ran `tools/reproduce.sh check` and `tools/reproduce.sh discoveries`.
All 41 Python tests passed along with the incremental frontier audit,
the standalone certificate checks, model format conversion and JavaScript
tests. The second command [matched 384 artifacts](secondary.json) across
seven directories after removing timing values. This includes every
teacher fit, tree repair, generated observer and the cyclic example.
It excludes the exploratory subalphabet console transcript. Both commands
left Git status clean. Including compilation, the check command used
37.13 user and 7.06 system CPU seconds over 1,269.63 elapsed seconds.
Rebuilding secondary discoveries used 26.38 user and 5.89 system CPU
seconds over 1,024.59 elapsed seconds. Machine load was high.
