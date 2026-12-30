# Model card for the seven-proposal solver

[Compiled policies](quiet-game.zlib) · [Solver](../algofoundry/quiet_game.py) ·
[Compiler](../bench/quiet_game.py) · [Proof](../docs/quiet-game.md) ·
[Independent check](../verification/quiet_game.py) · [License](../LICENSE)

## Task and assumptions

Find six small integer coefficients for a particular hidden
instrument. A successful candidate extends the fast path of the
[trained sensor decoder](routed-quiet.md) by one more event.
One verifier call either accepts it or reveals one six-entry
difference on which its inner product is nonpositive. An accepted
candidate, or a proof that the library is insufficient, costs at
most seven calls.

The instrument must have at least four events, at least as many
sites as events, independent routing and conditional emissions,
and a unique quiet reading for an empty site. Each nonempty subset
has at least one **private nonquiet symbol** available only to that
subset. Other symbols can have many causes. The instrument must be
globally solvable. These promises apply to the target of the game.
They are stronger than the assumptions on the three-term decoder.

The library contains 14,896 primitive integer vectors of length six
with entries from −2 to 2. The first two features ask whether one
event, marked or unmarked respectively, could produce a reading.
The next two do the same for pairs and the last two for triples.
The verifier checks **all** disjoint nonquiet winner and rival
causes using at most four events between them, with every allowed
symbol choice. In a failure reply, subtract the rival's six
features from the winner's. The verifier may choose any failure.
It must never accept a failing program or supply a false comparison.

## Run a small example

```python
from algofoundry.quiet_game import load
from algofoundry.quiet_rank import dot
from bench.quiet_targets import directions

# Five events. The marked one is bit zero. There are private
# labels for all subsets plus two labels with several causes.
book = dict(key=("demo", 5, 0), groups=[(2, 6, 7), (8, 11)], silent=0)
checks = directions(book)

def verify(w):
    return next((d for d in checks if dot(w, d) <= 0), None)

result = load().search(verify)
assert result.solved
print(result.history)
```

The example uses counterexamples in lexicographic order and takes
two proposals. The accepted coefficients are $(2,-2,2,1,2,-1)$.
To deploy this program on a legal observation use
`result.rule.select(n, readings, blank, causes, silent)` as in
the [sensor model card](routed-quiet.md). Its guarantee applies
only to the instrument the verifier certified. A result with
`rule is None` means that no program in this library meets the
specified four-event comparison condition. Another grammar or a
more general decoder can still work.

The solver checks the format and failed margin of a reply. It
cannot verify that a hidden example really exists. The example
generator implements the private-symbol convention and a list of
additional shared symbols. Its case key provides the event count.
Its silence field does not affect these nonquiet pair obligations.

## Training and storage

The [prior](quiet-rank.md) supplies preferences among programs
that attain the shortest guaranteed horizon in the compiler's
relaxed game. No target examples enter compilation. Use
`load("trained")` for the value model, `load("frequency")` for
a success-count model, or `load("simple")` for a fixed order.
All three meet the same worst-case limit. This is a follow-up to
the [registered study](../docs/quiet-trial.md). The solver was
developed after its results were known.

| Policy | Stored decision states | First proposal |
|:---|---:|:---|
| Value | 1,169 | $(2,-2,1,-2,1,0)$ |
| Frequency | 1,109 | $(2,-2,1,-2,1,0)$ |
| Fixed order | 2,324 | $(1,-1,1,-1,1,0)$ |

The 22,178-byte zlib file contains all three policies, 197
reply masks and the 75-element fixed menu. Its expanded JSON
has SHA-256 digest
`dbcf45dca98375761477faff7eeeaa8b0f417413c47adaeeabee078039a112d6`.
The current state is a 75-bit subset of possibilities. The
implementation also retains the short transcript for inspection.
The static tables, verifier and Python objects have separate
storage costs. The runtime needs no training history, original
rank weights or table of all 14,896 candidates after compilation.

## Reproduce

Run `python3 -IBu verification/quiet_game.py` from the project
root for the stand-alone mathematical checks. The script and the
two compressed files `model/quiet-game.zlib` and
`results/routed/game-witnesses.zlib` suffice. No training imports,
network, Git, native solver or additional packages are required.

Run `sh tools/check-quiet-game.sh` for deterministic recompilation,
generation of witnesses, all 1,920 registered searches, an independent
panel audit, counterexample-order analysis, real routing tests and
recorded timings. Use the Python 3.12 standard library.
For new timings run `python3 -IBu bench/quiet_deploy.py --measure`.
