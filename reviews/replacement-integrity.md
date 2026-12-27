# What was independently checked

The fresh reader for [the replacement calculation](../docs/replacements.md)
worked from a fixed 17-file packet. It included the proof, both raw timing
series, individual test identifiers, compiler inputs for the current
algorithm and the verification scripts. The reviewer came from the same
model family. Its conclusions are provisional.

The reviewer separately enumerated the synthetic policy class in memory.
It reported 19,443,840 evaluations, 185,516 potential responses and 139,492
other undisclosed tests. The latter left both the winner and price unchanged.
It found agreement on each canonical winner. This enumeration is a reviewer
report. The reproducible native suite checks all the potential responses
using three calculations.

The review returned **warnings**. A row must have distinct test identifiers
for its two attempts. The timing includes the comparison of the purchased
ID sequence and the stopping loss against the warm run. The two programs
share initial masks. The native trace contains IDs, and reconstruction of
the labels depends on the original input tables. The packet alone could
not independently establish the historical provenance of the labels,
builds or timing attribution.

The revised statement includes the distinctness condition and both timing
boundaries. A [pinned replay](../tools/check_replacements.py) builds both
versions from the original Git blobs, checks the history, records binary
and input checksums and repeats the measurements. The source logs,
calibration tables and earlier numerical proofs remain in the published
history. The [new record](../results/committee/version-readback.json)
reproduces the same trace and gives a timing ratio slightly above one
for the revised implementation. These follow-ups were executed by the
project. They do not retroactively certify the original binaries.

The initial local review packet had digest
`43c5f0fb7b9ca67147808bb5e812d17d57cc0b3556ade01145a21e8f8da9a199`.
No result of this audit measures generalization.
