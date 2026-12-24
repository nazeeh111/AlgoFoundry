# Static rectangle query index

The fresh Stack+ reviewer `grid_review` read packet
`3bcdd40a914cb0ef652f2ea789de279f0aa84061af94704273b466d158921b31`
with `fork_turns=none`. Its [report](grid-review.md) accepted the
static bound and found two low-severity issues. The independent
stress counts refer to that bounded session. The project-owned
regression suite below is a separate set of checks.

**G1 accepted.** The initial tests covered output correctness. The
[added test](../tests/test_grid_min.py) now counts slabs, table entries,
edge descents, visits and interval reads through 256 nested updates.
It checks the reviewer's bounds on 37 queries at each of nine sizes.

**G2 accepted.** The [description](../docs/grid-min.md) now explicitly
reverses the sign of the returned extremum for maximum queries. The
tests include the reviewer's single cell and a second example where
several maximizing positions tie.

Seven targeted tests passed after the clarifications. The implementation
under review did not change. The comparison to a published static
lemma is specific. This pass makes no determination about priority,
empirical speed, interleaved updates or the use of the index for
model training.
