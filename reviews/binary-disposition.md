# Review of the Boolean compiler and the proof boundary

One internal reviewer received a fixed packet with a fresh context.
The [unaltered return](binary-review.md) reports its own independent
enumerations and distinguishes them from reading logs supplied with
the packet. The following resolutions address all three findings.

**B1 accepted.** The verifier now generates a separate Lean module from
the released argmax fields. It checks the encoders, indicator readouts,
calibration and theorem types. A mutation flips the second encoder's
anchor, which is immaterial to the guarantee for this pair. The changed
proof compiled but its equality with the actual exported fields failed,
as required. A separate falsification rejects an incorrect XOR equality.
The proof still concerns the specified two-junction implication.

**B2 accepted.** The original count treated a tie as a win. All 144
construction and query medians were recomputed. The two-cut Prüfer tie
is reported separately. Ordinary propagation was the sole minimum in
13 cells. The independent manuscript check reconstructs these counts
from the CSV.

**B3 accepted.** The compiler note now gives per-query buffer bounds,
distinguishes retained heap and touched capacities from local vectors,
and lists the exclusions. Payloads remain fixed-array byte counts.
They cannot be used to infer peak resident memory.

The five-vertex equality example is now a native regression test. The
new runs passed both input orderings on all 285,120 forecasts and
the previous ancestor, restriction and dispatch tests. No registered
measurement or training record was modified.
