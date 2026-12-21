# Local precision and central-band review

A fresh Stack+ review agent, `window_review`, received only snapshot
`7610f72eb75bd7eaa4412924c3af6db1f23f38a7d1860e16fa4487e081075d01`.
It had no parent conversation. The [complete return](window-review.md)
reports a separate high-precision calculation on the 118 cases.
That calculation was performed in memory. The published replay uses
[the independent row-N reader](../verification/band.py).

**N1. Dependence on the early aggregate.** Accepted. The [batch reader](../verification/window.py)
now reconstructs all six historical results at r=8 and 9 from the
original compact certificates in the blocks beginning at 772 and 1,508.
It invokes the original full-row checker before comparing with the
aggregate. Replacing either 774 or 776 with a claimed depth of 25
triggers the new rejection test. The [unit checks](../tests/test_band.py)
passed and the entire revised calculation produced a byte-identical
[report](../results/window-verified.json).

**N2. Description of the cutoff.** Accepted. The certificate reader
uses the exact necessary interval by squaring an integer inequality.
The designer enlarges that interval. The comment has been corrected.

The independent review supported the local, transition and two-sided
jump claims. Those conclusions rely on the finite error lemma and the
earlier width bounds. They say nothing about a change of width at
fixed reproduction degree. This was a bounded review within the
project and carries no assertion of external peer review.
