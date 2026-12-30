# The value of a counterexample in signal decoder synthesis

[Read the paper](seven.pdf) · [Typesetting sources](arxiv.zip) ·
[Full offline kit](source.zip) · [Build and verification guide](checks.txt)

A proposed decoder is wrong on 216 histories. Two corrections later
it is wrong on 300. The search is still making progress. Each failure
shrinks the class of instruments that could explain the replies.

**Seven proposals suffice, even if the verifier chooses which mistake
to reveal.** Every deterministic solver can be forced to spend seven.
A list chosen in advance with no skipping requires 75. These counts
assume the specified six-coefficient library, a private symbol for
every nonempty event group, and a paid final acceptance.

[Try choosing the mistakes](../../demo/seven/) ·
[See the proof](../../docs/quiet-game.md) ·
[Run the compiled policies](../../model/quiet-game.md)

## How much did learning help?

The [registered experiment](../../docs/quiet-results.md) tested
15 proposal strategies on 128 symbolic instruments. On 42 distinct,
feasible and previously unlisted specifications, cumulative training
reduced the total cost from 291 to 277 to 95 to 64. Simply counting
training successes cost 62. The proposed learning objective failed
its criterion. It loses to frequency under every feedback order.

The later proofs use a different question. If a designer knew all 42
specifications in advance but was never told which one was being
tested, how much could a common strategy save? In the worst reply
order per task the best fixed list costs 57 and the best adaptive
strategy costs 53. Keeping the learned opening raises the adaptive
minimum to 58. These [fitted solutions](../../results/routed/seven-analysis.json)
are diagnostics on exposed data, separate from the trial.

## Check the evidence

In a checkout, or inside `anc` in the full kit, use Python 3.12.
The first command reconstructs the two universal bounds from the
certificates. The second checks all eleven numbered tables. The
third retrains the models and replays the complete study.

```sh
python3 -IBu verification/quiet_game.py
python3 -IBu verification/seven_tables.py
sh tools/check-seven-paper.sh
```

[Original plan](../../docs/quiet-trial.md) ·
[Trial weights](../../model/quiet-rank.zlib) ·
[All proposal histories](../../results/quiet/attempt.jsonl) ·
[Full analysis](../../verification/seven.py) · [File list](kit.txt)

The research draft has no author or project branding. No submission
or external peer review is claimed.
