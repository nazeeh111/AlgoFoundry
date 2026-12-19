**Decision.** The original component bound holds for the specified acyclic, cancellation-free shift-add model. The frontier preserves active groups when the direction remains fixed. I found two narrower issues.

- **Medium, conditional.** `src/factor.hpp:300–307` ignores `side` during incremental refinement. Starting with `BOTH` on one row and input at offsets 0 through 7, contract adjacent pairs forward, then request `FORWARD`. Refinement keeps four moves, while rebuilding returns two. The audit would throw. This is resolved if callers demonstrably keep the direction fixed, or if switching direction passes a rebuild comparison.
- **Low, reporting.** `docs/witnesses.md:40–44` defines witnesses as four-sets. `src/factor.hpp:107,174–175` counts disjoint pair descriptions. One row and input at offsets 0 through 3 gives four descriptions under `BOTH` for one four-set. A zero-shift 2×2 rectangle gives two for one. Clarify the metric or verify a distinct four-set count of one in both examples. Component unions and caps are unaffected.

`docs/witnesses.md:72–97` correctly permits *arbitrary* disjoint occurrences when representing an exact circuit. Inheritance keeps repeated gates within their original component. Maximum matching is a search restriction and cannot certify optimality by itself.

I independently modeled 23,982 contractions over 3,871 small matrices and found no fixed-direction active-group discrepancy. Exhaustive binary decompositions found no cap or additivity violation on those matrices or 34 additional matrices with multiple nontrivial components, including 16 with shared output rows. These were in-memory checks, without executing the project binary.

Read packet `91c88caf3e87851a52043e412b8d3a24864dfbd287536a284fd53d67705e8783` and all five files, `docs/brief.md`, `docs/witnesses.md`, `src/factor.hpp`, `src/state.hpp`, and `algofoundry/matrix.py`. No edits.
