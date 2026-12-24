# Exact fit and decision interference

The Stack+ reviewer `sharing_laws_review` read snapshot
`32ac64e3208bc09788b379d658fa56326121400305a1950c29e77c80665bc91b`
in a fresh context via `fork_turns=none`. The [original review](sharing-laws-review.md)
confirmed the three upper bounds, individual witnesses, learned
traces and switch. Its separate feasibility checks included cases
where the solution requires positive mass beyond the last breakpoint.

**S1. Accepted.** The first panel reader recomputed 1,260 predictions
and validated 180 saved baseline paths at their leaves. The benchmark
had separately invoked the original policy. The [revised reader](../verification/remaining_panel.py)
now loads the 32 weights directly from Safetensors. It checks the
training history and JSON export, reconstructs every alternative
reading and evaluates the baseline at each decision. The replay of
1,440 proposals and 8,928 leaves returned the original [summary](../results/remaining-verified.json)
byte for byte. The regression test separately shows that replacing
the baseline on any of the three examples by a successful path would
change a decision dictated by the weights.

The original reviewer saw the three teaching signals and an aggregate
report for the other 177 cases. The full panel, raw observations and
additional reader dependencies were supplied with the revision for
provenance. They were replayed in the project. The independent review
did not rerun these larger checks. No training or evaluation record
was changed in this repair. All three examples were selected after
observing the larger study.
