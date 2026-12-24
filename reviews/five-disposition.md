# Can five additional results settle all deletions?

The fresh Stack+ reviewer `five_review` read packet
`1451895eb17fb5fcc6e3694c9ed8be262028235ac1ad61b98688f2749fe176b5`
with `fork_turns=none`. The [report](five-review.md) accepted the
original minimality argument and raised two issues.

**Evidence for the lower bound.** Accepted. I first reproduced the
reviewer's stronger proof without pricing untested rival paths. That
argument uses the sufficient extension to show the rivals must lose.
The [revised proof](../docs/five.md) goes a step further. It allows a
rival to win, in which case its unresolved trials must be settled. For
a budget of four, excluding weights with over four unresolved tasks from
the calculation of the attainable floor strengthens two inequalities.
The [lower check](../results/influence/five-lower.json) now requires
only the 1,683 starting observations and holds for every completion.
This last argument was developed after the quoted review.

**Provenance.** Accepted. The standalone reader pins the exact bytes
of the [starting log](../results/influence/starting.json) including the
order of tasks, each path, label and geometry. This file excludes the
other answers. A separate check binds the original histories for all
five arms. A [regression test](../tests/test_ledger.py) moves the
reviewer's cutoff pair without changing the total. Both checks reject
the changed data. The test also tries an unretained price and requests
an authorized price after the log has been sealed. Both requests fail.

**Independent witness.** The reviewer's five failures check on their
own, using just 1,688 outcomes. Their intersection with the first set
is the only record forced by the fifth inequality. This proves uniqueness
of the indispensable additional outcome. All three witnesses are
verified in separate processes. Rebuilding the ledgers and discovering
new witnesses have their own costs. The original check of 639 input
certificates and prices remains available in `tools/check-correction.sh`.

The default retrospective cover algorithm is unchanged. An optional
ordering function allows a separate prediction study to choose among
candidate columns. Neither that later study nor any transfer claim
was part of this review.
