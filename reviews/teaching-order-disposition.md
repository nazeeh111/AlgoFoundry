# Disposition of the teaching-set review

The [independent review](teaching-order-review.md) found no change
to the minimum, the necessary record, or the program guarantee.
Two corrections have been made since the first packet.

* **Transfer evidence, accepted.** The original packet supported
  both newer maxima. The [historical range audit](../results/read-sensitivity-check.json)
  and [statement of the bound](../docs/stronger-results.md) also
  establish the maximum over all historical base optima for heat
  and aperture. The [revised argument](../docs/teaching-order.md)
  links both experiments. The four recorded maxima were checked
  against their source JSON files.
* **Local reproduction defect, corrected.** The first shell replay
  regenerated the selection and all weights exactly, then failed
  because the independent reader looked for `teaching.json` instead
  of `teaching-order.json`. The reader now uses the released name.
  The numerical calculation had already passed with an explicit
  input path. A second full shell replay passed with identical
  output and all four exhaustive or boundary tests. The earlier
  teaching tests also passed independently.

The independent reader validates the finite optimization
certificates using the existing measured observations. Existing
physical audits support those measurements. The new selection
and its consequences for the measured targets are retrospective.
