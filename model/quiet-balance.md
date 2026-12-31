# A one-step solver with 75 learned masses

[152-byte weight file](quiet-balance.json) ·
[Solver](../algofoundry/quiet_balance.py) ·
[Training](../bench/balance_fit.py) ·
[Updates](../results/routed/balance-fit.zlib) ·
[Proof](../docs/quiet-balance.md) · [License](../LICENSE)

## What it does

The model chooses which six-coefficient program to submit to a
signal verifier. A submission reveals acceptance or one inequality
the vector fails. If a program can pass, the model obtains a
certificate in at most seven submissions. Otherwise it can prove
the library infeasible in at most seven. After calibration the
accepted rule uses the same interface as the
[universal decoder](routed-quiet.md) and skips its union search
at one additional occupancy level.

The weights are a distribution used to price an unsuccessful
proposal. The algorithm minimizes the worst weight left after
one failure, breaking ties by a fixed simplicity order. Each
search starts from the same distribution. It constructs the
75 possible comparison sets from the public grammar, without
loading exemplars, the trial journal or any table of future moves.

## Try a real instrument

Run this example from the project root with Python 3.12.

```python
from algofoundry.quiet_balance import load, dot
from bench.quiet_targets import directions

# AB or BC can emit one shared symbol. C or AC can emit another.
# Every nonempty subset can also emit its private symbol.
book = dict(key=("example", 4, 0), groups=[(3, 6), (4, 5)], silent=0)
tests = directions(book)
result = load().search(lambda w: next((d for d in tests if dot(w, d) <= 0), None))
assert result.solved

# AB, C and D occupy three sites. The fourth is empty.
possible = {"x": (3, 6), "y": (4, 5), "D": (8,)}
winner = result.rule.select(4, ["x", "y", "D", None], None,
                            possible.__getitem__, lambda group: False)
assert winner == 0
print(result.history)
```

The [assumptions](../docs/quiet-game.md) require a solvable
instrument, at least four events, at least as many sites, all
routings, independent emissions and a private nonquiet symbol
for every nonempty cause. The verifier must check all pairs of
nonquiet symbols with disjoint causes of total size at most four.
The solver cannot detect a verifier that accepts a false candidate
or reports a fabricated failure that looks consistent. Recalibrate
before changing the instrument.

## Training and limits

The fitter increments one counter per successful representative
on each labeled signed lesson. It trains on 28 early examples
with two or three events, then 226 four-event examples. It starts
from two votes per envelope and moves one vote from the strongest
earlier challenger to the best late solver. The deployed array
has mass three at index 16, one at index 26 and two elsewhere.
Its SHA-256 is
`4664f843cbda686c23fd2c19d7cd57409f0790bed2ace410c3ca5f25ce845bbc`.
Runtime code, the grammar, in-memory masks and training traces
are separate from the 152 bytes.

The uniform and last-block-only controls can need eight guesses.
The [exact analysis](../docs/quiet-balance.md) isolates the
contribution of earlier arithmetic lessons and characterizes
all nearest optimal distributions. The effect of the early
block in this training setup fits in one bit. A handwritten
rule could supply it. The study followed inspection of the
target class. The learned policy can lose four calls on an
individual case and ties its controls on total cost on the
old 42-task panel. No improvement over arbitrary coding agents
or typical real instruments is established.

For a full replay use `sh tools/check-quiet-balance.sh`. The
standard library suffices. To retrain in memory and compare each
weight and update against the archive run
`python3 -IBu bench/balance_fit.py`.
