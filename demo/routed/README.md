# Where did signal A go?

**[Download the single HTML file](https://github.com/nazeeh111/AlgoFoundry/raw/refs/heads/main/demo/routed/index.html)** and open it in a browser.
It also works directly from a checkout. Training runs on your device
with no packages, server or model download. The links to the paper's
supporting documents open GitHub only when you follow them.

![The 58-step example with and without the decisive lesson](preview.svg)

1. Start with the 58-step simulation. All three contributions reach
   channel II. It gets a score of −5. The other two channels score −6.
2. Press **Leave it out**. The quiet channels now tie at −4. The
   decoder fails. **Replay it** restores the correct decision.
3. Choose **Signed addition** to see the training example. Choose
   **86-step simulation** for a system where a strict distance rule
   cannot solve the two-site problem at the specified modulus. That
   example also works without replay.
4. Change a destination or press a signed value to cycle the amplitude.
   Inspect individual weight updates, the exact site values and the
   full comparison count. **Save this run** exports the current
   input, applied updates and any failed comparisons as JSON.

## What is being computed?

The lab builds the 64 arithmetic tasks, finds explicit ambiguities,
fits the scoring programs and checks them against 752 possible
comparisons. **Leave it out** starts with the second checkpoint and
trains on the 17 solvable tasks in the last block. **Replay it** adds
one earlier solvable task. The resulting 103 distinct comparison
pairs and the fitted weights agree with full replay. The training
run menu includes the released fit and the pooled control.

The simulations use the two-site programs already synthesized for
the [weighted systems](../../docs/weighted-edge.md). The lab runs
both these programs and the direct physical evolution using exact
integers. It does not rerun the earlier 47-weight calibration search.
To reproduce that step use `sh tools/check-weighted-edge.sh`.

The [model card](../../model/routed.md) and [proof](../../docs/routed.md)
state the assumptions behind the certificate. This is an exposed
development study. The 752 comparisons form a logical domain, including
examples used in training.

## Verify the offline file

Run `sh tools/check-routed-demo.sh` at the repository root with Python
3.12 and Node 22 or later. The checker reassembles the document in
memory, exercises the embedded scripts on a document fixture, matches
every fit to Python and independently checks both physical examples.
The figure comes from the same chart function. This verifies arithmetic
and controls. Browser layout requires a separate visual check.
