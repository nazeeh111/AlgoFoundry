# See the entire training signal

[Download the standalone lab](index.html) and open the saved file
in a browser. It runs locally without a server. Start with the
original instrument. Keep testing after a successful proposal.
The map shows which of the 644 labels have been established,
including inferences the verifier did not return directly.
Select a tile to see its score vector, current status and hit
count in the released [35-example checkpoint](../../model/quiet-active.md).

There are ten four-event instruments. One is the center of the
[nine-call lower bound](../../docs/acquire.md#why-eight-calls-cannot-suffice).
Each of the others differs from it by one shared reading. Change
the order to see a different failure for the same proposal.
The mixed order uses ascending remainder after multiplying the
comparison code by 163 and dividing by 733.

The page computes the whole trace in memory on a selection change.
The step buttons disclose that trace in order. The policy receives
one answer per paid experiment. The simulator can inspect the full
instrument only to answer, show a witness and audit the result.
Each tile's prospective update is illustrative. The page does not
write a new checkpoint or store state.

[The implementation](core.js) uses the actual 347 envelopes, 168
policy changes and 644 counters. The full hidden comparisons are
constructed from the chosen symbol table. The front end runs the
policy with integer bit sets and regenerates every score margin.
The 644 labels exclude 14,252 programs that already fail mandatory
private comparisons.

From the repository root, use Python 3.12 and Node.js 22 or newer.

```sh
sh tools/check-labels.sh
```

The builder checks all embedded data against the local release.
The Node test runs the bundled JavaScript and exercises the controls
through a DOM fixture. Python independently checks the full set of
requirements, order and each transition. The tests cover the thirty
combinations of instrument and order, 288 decisions and 185,472
intermediate labels. These are numerical and interaction checks.
They do not measure layout in a browser.
