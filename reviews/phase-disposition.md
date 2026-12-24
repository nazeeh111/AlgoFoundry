# Signed phase and fixed-width precision

The Stack+ reviewer `phase_review` received snapshot
`8f9cc104b61042afa87062aecb68292c41d5145d10e3cad346f61bc2c4e5eec6`
in a fresh context via `fork_turns=none`. The arithmetic review was
complete within the packet, with a separate provenance limitation
for the full run.

**P1. Accepted.** The analytical sequence uses the exact critical
constant. Continuing the fixed decimal used for the eight registered
cases would converge to a different argument of the limiting function.
The [proof](../docs/sensitivity.md) now separates those statements.
The [reader](../verification/sensitivity.py) checks both certified
bracket endpoints at all eight widths and the distinct floors
at exponent 120. The reader reran on the archived inputs. Its
output matched the original report byte for byte. No selection
constant, numerical row, weight, timing or trial changed.

**P2. Provenance scope.** The first review packet omitted the raw
clocks and four generator files. Those files are included with this
disposition. The full verifier, including source hashes, clocks,
reconstruction and the direct expansion, was run in the project.
The supplemental files were added after the review. The original
review did not independently test those additions.
