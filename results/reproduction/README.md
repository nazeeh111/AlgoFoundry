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

## Experiments learned from earlier failures

A third clean GitHub checkout at
[ac33cf3](https://github.com/nazeeh111/AlgoFoundry/commit/ac33cf3f918e3990615a10f35dbbbfab3f7f01c8)
passed all 61 tests then present, the native transition audit, the
proof checks and the demo tests. It retrained the stopping and selector
studies. The 34 JSON artifacts for the selector, paired filters and
unknown aggregation study matched byte for byte.

That same clean checkout advanced by fast-forward only to the following
pinned public revisions. We compared fresh output with tracked records
before each update.

* [8648bb4](https://github.com/nazeeh111/AlgoFoundry/commit/8648bb4804098517771f9643c18083a27ce68a1f)
  reproduced all 975 charge fits, their generated inputs and the export.
  It independently recovered 2,508 identifying pairs under the shared
  operation constraint.
* [f8ec2f5](https://github.com/nazeeh111/AlgoFoundry/commit/f8ec2f5c8379be6569613dcd5cb074b9dc409879)
  generated the same uncompressed mesh records, then checked all 568
  triangulations and all 10,792 programs independently. Mesh replay used
  28.48 user and 3.57 system CPU seconds over 1,160.55 seconds elapsed.
* [0d51c85](https://github.com/nazeeh111/AlgoFoundry/commit/0d51c85f8d5ed340ffdb748df4a2de3d09dad634)
  reproduced both dispersion training runs and their controls. It agreed
  on all 285,120 individual charge forecasts as well as every single
  and double restriction on the meshes.

Repository status remained clean at each stage. The replays used the
same machine. These checks test reproduction, not external peer review.
