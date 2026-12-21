# Finite precision and compressed design

The reviewer was a fresh Stack+ review agent, `wide_review`, started
without conversation history and limited to the named snapshot. This
was one bounded independent review. It is not external peer review.
The [original return](wide-review.md) pertains to packet
`7155a5b1d12d77a45a7ecf7d83375a3605adf7e1ed16c99636447ae650ebd7d4`.

**W1. Evidence for all bands.** Accepted. At review time the unit tests
and proofs were available, while the [specified exercise](../docs/wide-plan.md)
was pending. The [generator](../bench/wide.py) now saves every sampled
case and uses separate [timing records](../results/wide-cost/). The
[reader](../verification/wide_panel.py) regenerated all 3,072 widths,
checked every compressed pair and checked four additional finite
certificates for the same numerators. It recorded [2,998 minima and
74 upper bounds](../results/wide-verified.json). The exercise tests
the implementation. The density claim uses a mathematical argument.

**File names.** The finite proof modules in the snapshot were named
`bridge.py`. To avoid a collision with an older graph transformation
they now use [wide_finite.py](../algofoundry/wide_finite.py) and
[its independent reader](../verification/wide_finite.py). The existing
graph code was restored byte for byte. The graph tests and the renamed
width tests both passed. The change affects imports and links only.

The reviewer also recalculated the finite witnesses and margins needed
for the starting-index claims. The conclusions apply to a prescribed
signal model and a one percent tolerance. Neither prior-art priority
nor the performance of any neural policy was part of this review.
