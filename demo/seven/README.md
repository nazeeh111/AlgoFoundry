# Find the marked signal

**[Download the standalone lab](https://github.com/nazeeh111/AlgoFoundry/raw/refs/heads/main/demo/seven/index.html)** ·
[Read the proof](../../docs/quiet-game.md) · [Run the solver](../../model/quiet-game.md)

Save `index.html` and open it in a modern browser with JavaScript.
It is self-contained and uses no network requests or local storage.
The GitHub source viewer shows the code.

Four events A, B, C and D each pick one site. The decoder gets
readings, which can have several causes. It must find A every time.
You can decide which mistake to reveal next.

1. In the first example, A and B land together. Their reading R16
   can also come from BC. A rival site reports R18, which can come
   from C or AC. Both readings score −1. A tie fails.
2. Press **Send correction** to reveal the difference between their
   six features. The 75 possible groups shrink to 19. The verifier
   never tells the search which events actually landed where.
3. Continue with the first suggested comparison each time. The
   default policy needs seven proposals. On the third proposal
   it gets fewer histories right than on the second. Eliminating a
   group of possibilities does not guarantee immediate improvement
   on every individual input.
4. Try **Success frequency**. With this same verifier order it
   solves the example in four proposals. A different instrument or
   order can make it need seven too. After acceptance, use the
   slider to inspect any of the 2,812 histories.

The dots represent maximal groups of possible comparisons.
They track the proof's information state, not the number of
programs in the original library. The full instrument has
2,752 distinct observations and 69 comparison requirements.
This four-event instrument is a witness in the lower-bound proof,
separate from the [registered comparison](../../docs/quiet-results.md).

## Reproduction

Run `sh tools/check-seven-lab.sh` from the repository root with
Python 3.12 and a current Node.js. The assembler checks its two
inputs against their digests. It includes all states reachable on
this instrument under any valid sequence of corrections.
The JavaScript enumerates the placements and emissions when the
page opens. It recomputes scores, test failures, history counts
and the next state as you interact.

The Node test runs the scripts in the bundled HTML with an
in-memory document fixture. Python independently checks 296
policy states, 1,568 choices, 30 distinct programs and every
reported accuracy count. The fixture exercises the controls and
all slider positions. It does not verify browser layout.
