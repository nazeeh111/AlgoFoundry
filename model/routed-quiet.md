# Model card for the quiet-channel rule

[Weights](routed-quiet.json) · [Decoder](../algofoundry/routed_quiet.py) ·
[Training](../bench/routed_quiet.py) · [Trace](../results/routed/quiet-fit.zlib) ·
[Theorem and limits](../docs/routed-quiet.md) · [License](../LICENSE)

## What it does

Three learned coefficients rank sites by their possible causes.
The decoder also uses the fitted limit on when this ranking is
reliable. It searches for exceptions at execution time. A new
instrument supplies the possible causes of each observed nonquiet
symbol and answers Boolean questions about silence. No earlier
instrument is loaded.

Use a globally solvable instrument with one marked event, independent
routing and independent site emissions. There must be at least three
sites and at least as many sites as events. Every subset has a
nonempty alphabet. The empty subset has one possible reading, the
quiet symbol. Other subsets can emit that symbol too. These conditions
and a legal observation are promises. The decoder does not certify
them. It can silently give an incorrect answer if they fail.

### Try two histories on the same instrument

The four signed magnitudes are 10, 1, 5 and 8. The first event is
marked. An integer mask names a subset, with the marked event in bit
zero. Mask 11 means the events of magnitudes 10, 1 and 8. They can
emit $10-1-8=1$. The table below lists every cause of each nonquiet
reading in the two observations.

```python
from algofoundry.routed_quiet import load

model = load()
causes = {1: (2, 11), 5: (4, 5), 8: (8, 15)}

def unseen(mask):
    raise AssertionError("no silence lookup should be needed")

for row in [(1, 5, 0, 0), (1, 5, 8, 0)]:
    print(model.explain(4, row, 0, causes.__getitem__, unseen))
```

The first result has `site=0` and uses a complete assignment to the
two nonquiet sites. The second has `site=1` and uses the local score
alone. The pair of readings 1 and 5 stays in place. The remaining
sites change which one wins.

For the integer alone call `model.select` with the same arguments.
The callback `causes(x)` must return all nonempty event masks that
can emit nonquiet symbol `x`. The last callback returns a Python
`bool` stating whether a particular nonempty event mask can emit
the quiet symbol. Symbols must be hashable. Repeated instances of
the same symbol should compare equal or be the same object, as
with dictionary keys. Reuse a single object for a NaN sentinel.
Calls and caches are
local to a single observation. `explain` reports the winning index,
number and maximum size of distinct silence questions, trials of
disjoint unions on nonquiet sites and the return path.

## How the weights were learned

The fitter generated all ordered tuples of two magnitudes through
three, three through four and four through six. Signs vary
independently. The marked event is first. A separate verifier
actually routes each event and checks possible signed outcomes.
All arithmetic tasks were available during development.

The fitter asks which exchanges of event names preserve the full
set of labeled comparisons in an episode. It groups cause subsets
that transform into each other under the accepted exchanges. Its
supplied pooling operation records whether **any** member of a group
can emit the observed value. The exchanges that survive are exactly
the exchanges of nuisances. Consequently the groups have a simple
interpretation at new sizes, given by subset size and presence of
the mark. A coordinate for a new group starts at zero.

For a winning site and a nonquiet rival, define excess as their
combined event count minus two. The fitter tries the highest observed
excess limit first. It rejects a representation when two opposite
differences, including a zero difference, would both require a
positive margin. Otherwise it tries feature subsets in increasing
size and index order. For any remaining fit error it adds the
difference with the lowest margin, breaking ties lexicographically.
It keeps the first strict fit. All earlier rejections here have
explicit impossibility witnesses. None depends on an update timeout.

| Events | Solvable / tried | Distinct raw rows | Accumulated pooled rows | Accepted excess | Warm updates | Cold updates |
|:---|---:|---:|---:|---:|---:|---:|
| 2 | 6 / 9 | 3 | 3 | 0 | 1 | 1 |
| 3 | 22 / 64 | 85 | 39 | 1 | 4 | 6 |
| 4 | 226 / 1,296 | 2,196 | 300 | 1 | 0 | 6 |

Here a raw row records excess and the two symbol signatures.
A pooled row records excess and the difference between the two
pooled feature vectors. For two events the learner selects the
marked singleton alone. For three it selects three features.
At four events it finds conflicting directions under the proposed
wider limit, then accepts its existing rule at limit one.

The 48-byte export contains the limit and three terms. A term
lists subset size, whether the mark must be present (1) or absent
(0), and the coefficient. Its SHA-256 digest is
`c139c6a520c4e6538b708353d29119c8819e87665b9a17b002c42391c62b7b9f`.
The implementation, input tables, working storage and experiment
log are separate.

## What the controls say

The cold fit retains the whole example pool and resets the weights.
The recent-only fit starts at zero and discards earlier examples.
A fourth control reverses the coordinates of the extended initial
weights. All three reach the **same** final parameters with six
corrections at the last stage. The warm fit still tests all the same
candidate masks and comparisons. Its lower update count establishes
no reduction in the number of experiments or wall time. The
[proof](../docs/routed-quiet.md) explains why even a hand-designed
alternative can attain the same silence guarantee.

From the project root with Python 3.12 and the standard library run
`sh tools/check-routed-quiet.sh`. The command retrains the model,
compares the complete trace, independently verifies the placements
and weight steps, and exercises the decoder and exact controls.
