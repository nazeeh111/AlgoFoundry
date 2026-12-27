# The price of skipping zeros in exact Rice parameter selection

[Read the paper](rice.pdf) · [Typesetting bundle](arxiv.zip) ·
[Offline verification kit](source.zip) · [Instructions](checks.txt) ·
[Interactive counterexample](https://nazeeh111.github.io/research/algofoundry/rice/)

A zero adds nothing to any quotient. It still uses up a slot that
could have changed the winning code. For a block of 64 unsigned
16-bit samples the distinction costs a bit. If the state may be
rewritten on a zero just once, exactly six timings recover the
22-bit minimum. For any block length of at least two and any input
width, one additional bit suffices to remove the position counter
and support associative merging. The paper gives implementations,
exact tests and negative performance results.

This is an analytic result from building a transfer experiment.
The [learning study](../../docs/air-results.md) reports separately
what happened when frozen priorities learned on numerical filters
were applied to lossless coding.
