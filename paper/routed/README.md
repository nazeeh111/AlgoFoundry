# What one example teaches a signal decoder

[Paper](routed.pdf) · [LaTeX and vector figures](arxiv.zip) ·
[Full offline archive](source.zip) · [Exact instructions](checks.txt)

A unit signal can be a nuisance or the result of three pulses
colliding. One example changes how the model ranks that unit
against silence. Four failures disappear. The paper proves why
those four change together and what the earlier weights preserve.
A handwritten rule also supplies the missing comparison.

The prospective experiment on 256 unfamiliar instruments came
first. The last checkpoint lost to its predecessor on total reads.
The decoder and the two-read evolution are subsequent findings.
The paper separates the value of the decoder from the value of
retaining the example.

- [Replay the intervention](../../demo/routed/) or
  [read the model card](../../model/routed.md).
- [Check the three-event proof](../../docs/routed.md) and
  [the matched teacher controls](../../docs/routed-transfer.md).
- [Test what the teacher remembers](../../docs/routed-stream.md)
  over every ordering of its five early tasks.
- [Follow the four-event counterexample](../../docs/routed-sum.md)
  and its extension to any number of signed signals.
- [Inspect the two-read decision](../../docs/weighted-edge.md)
  or [compare all 22 policies](../../docs/response-results.md).

From a checkout, or the `anc` directory in the full archive,
verify the tables with the Python 3.12 standard library.

```sh
python3 -IBu verification/routed_paper.py
```

For the full replay, including fitting the original selector,
use Python 3.12 with NumPy (tested with 2.5.5).

```sh
sh tools/check-routed-paper.sh
```

The [inventory](kit.txt) lists every research file in the full
archive. The smaller typesetting bundle contains the manuscript
and five figures. It omits identifying author metadata.
The manuscript is a research draft. No submission or peer
review is claimed.
