# Review of comparison-to-count transfer

One bounded, fresh-context pass with `stackplus_reviewer`. No parent
conversation was supplied. The [original review](charge-review.md) checked
the combinatorics and recorded evidence. This was internal review.
The optimizer, pulse propagation and held-out costs were separately
replayed in a clean public checkout.

T1 accepted. We recomputed the exact winning index sets and compared
every within-seed target training history. Matching the hidden state,
the previous answer or the role count and taking the second distinct
unconditional score all yielded the same 32 settings. We explicitly
separate these dependent control results from the stronger logical
claim about any positive score.

T2 accepted. The full 48-way enumeration found precisely the two
encoders specified in the return. Both successful random controls shared
one initialization. We state the 1/24 probability for this encoder class,
not for downstream fit success. On recomputation we found a shorter
witness cover. Masks 1 and 2 expose 40 encoders. Among the eight others,
masks 15 and 30 already expose six with the same wrong program, making
the last two pairs in the review unnecessary. They are left intact as
part of the unedited return. The new implementation and independent
test are in `algofoundry/initializations.py` and
`verification/initializations.py`. No optimizer, training data or
published checkpoint changed.
