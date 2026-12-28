# A trained selector won one layout family and lost the other

**The registered transfer test failed.** The model needed 7,225 new
judgments to certify 64 packing programs. The strongest fixed feature
needed 6,875. On weighted sums of triangular numbers, the final
checkpoint had the lowest total cost of all 21 methods. On product
constraints the advantage reversed. A post-study analysis localizes
much of the reversal to one coefficient.

[Protocol](tiles-plan.md) · [Public seed](../results/tiles/registration.json) ·
[All 280 comparisons](../results/tiles/comparisons.csv) ·
[Complete logs](../results/tiles/study.zip) ·
[Actual weights](../model/committee.json) · [Training history](committee.md)

## What the model learned to decide

A program chooses two layouts in order for each task in a batch.
A judgment tells the actor whether one layout meets a storage constraint
and a bound on dictionary size. A failure can change the best program
still consistent with the answers. The trained score chooses which
judgment to buy next. It sees the anonymous schedules, the common tie
order and its own prior judgments. A separate reference evaluator knows
the true prices. The comparison includes no update on any of these
layout tasks.

A certificate establishes that the selected program minimizes the number
of failures in the supplied language. Unknown offers are provisionally
successful. When the winning program has no unpaid offer, it attains
its lower bound. The other costs cannot fall. Every method finished
with the **same certified program per batch**. The main question is how
much experimentation each method needed to get there.

## Two unfamiliar families

There were 32 batches of eight tasks in each family. A rotor region
limits a weighted sum of $x_i(x_i+1)/2$. A cross region limits the
product of $1+w_i x_i$. The second half of each family increases
dimension and repeats low weights. Both differ from the line and ball
regions used for development.

The first two columns below give the number of distinct verdicts bought
through certification. The last two show the total number of failed
layout attempts made by the provisional programs at an earlier budget
of **16 judgments per batch**. All four columns favor lower values.
An actor can do well on one objective and poorly on the other.

| Frozen selector | Rotor | Cross | Rotor at 16 | Cross at 16 |
|---|---:|---:|---:|---:|
| Final trained rule | 3,143 | 4,082 | 366 | 376 |
| Previous checkpoint | 3,167 | 3,992 | 358 | 356 |
| Fixed shuffle | 3,786 | 5,894 | 370 | 462 |
| Earlier fitted priority | 3,696 | 5,936 | 364 | 502 |
| Predicted failures | 3,850 | 6,776 | 405 | 511 |
| External memory | 3,746 | 5,979 | 357 | 450 |
| Adaptive impact | 3,669 | 4,358 | 367 | 382 |
| Hybrid | 3,208 | 3,710 | 358 | 334 |
| Support alone | 3,235 | 3,720 | 358 | 334 |
| Near support alone | 3,209 | 3,666 | 365 | 325 |
| Linear fit | 3,174 | 4,631 | 369 | 459 |
| Remove products | 3,196 | 3,868 | 351 | 331 |
| Permuted training labels | 3,345 | 3,980 | 367 | 323 |
| Mixed training order | 3,230 | 3,809 | 353 | 312 |

On rotors the six planned primary comparisons all favored the trained
policy with one-sided tails below 0.05. The closest was the hybrid,
65 purchases more, with 18 batch wins for the trained rule, 10 losses,
four ties and an exact tail of $2565367/67108864$. On crosses that
opponent saved 372 purchases. The protocol required both families.
All seven decision flags and their conjunction are false.

Support is the share of minimum-loss programs that would test an offer.
Near support also includes programs one failure above that minimum.
These two quantities are computed exactly within the supplied class.
Against near support the trained rule saved 66 on rotors and lost 416
on crosses. On the higher-dimensional halves the differences were
52 saved and 106 lost. The mixed-order control beat the trained model
by 186 pooled purchases despite costing 25 more on the exposed history.
This reverses the apparent benefit of the chronological order.

## Did the selected programs actually improve the layouts?

Every method's final designs passed on 410 of 512 tasks immediately and
on 439 within two attempts. On **197 tasks** the first successful
layout used fewer dictionary entries than any feasible dyadic tile.
The reference search used every dyadic size, including ones that greedy
doubling misses. The two paths and their position formulas were supplied
by the designers. The programs were fitted within this language.
The 197 improvements cannot be attributed to the trained selector alone.

| Comparison with exhaustive dyadic tiling | Rotor | Cross |
|---|---:|---:|
| Either complete mixed path can do better | 150 | 122 |
| A reachable, eligible proposal does better | 109 | 122 |
| The certified program returns a better layout | 96 | 101 |
| No candidate offer is eligible | 54 | 0 |
| Tasks solved by the final program | 196 | 243 |

The first row uses the entire paths before restricting to a proposed
pair at a tick. The second row checks availability anywhere in the
offer set. The last decision also depends on sharing one program among
eight tasks and stopping at the first success. It need not choose
the smallest passing entry count. This experiment does not establish
optimality over all integer tile shapes or a runtime advantage.

The [subsequent exact search](integer-tiles.md) found 95 cases on
which even the better of these two reference classes missed a feasible
layout with a smaller dictionary. It uses all integer side lengths
and retains the original verdicts and decisions here.

## What failed in the score?

**Post-study diagnostic.** We deleted terms without changing the remaining
weights, giving 128 subsets. We repeated every run with the original
actor and priced all 8,192 batch and rule pairs with a separate
implementation. Five anchors matched the original results on every
batch. No selected subset replaces the released model.

| Intervene on the final seven terms | Change in rotor purchases | Change in cross purchases |
|---|---:|---:|
| Remove the longest first-choice interval penalty | +43 | −362 |
| Remove support | +141 | +1,883 |
| Remove near support | +10 | +231 |
| Remove the retry-share term | −7 | −2 |
| Remove first-position share times a known failed retry | +24 | −90 |
| Remove longest first-choice interval times use on both charts | +25 | +7 |
| Remove near support times a known failed retry | +230 | −19 |

The first penalty subtracts twice a transformed length measuring how
long an offer remains in first place in a chart. Its removal reduced
cross cost to 3,720 but raised rotor cost to 3,186. On rotors the last
interaction saved 230 judgments conditional on the other six terms.
The effects need not add. The [independent reader](../verification/tile_terms.py)
also averages marginal changes over all 5,040 orders of adding terms
and over all 720 orders given near support. The
[results](../results/tiles/terms-check.json) include both averages.
For crosses, near support by itself is a unique minimum over these
128 choices. It was a registered control. Its performance is a reason
to keep simple structural rules in future studies.

## Independence, cost and limitations

The first public [protocol revision](https://github.com/nazeeh111/AlgoFoundry/commit/7319c4d09c0cf98466a17e8e55849cbb44766f89)
was verified before generation. The record binds 924 files. No full
anonymous batch repeated among the 164 training, eight development and
64 scored batches. There were 511 distinct individual schedules among
512 tasks. Three rotor rows matched historical schedules, including a
pair equal to one another. No pilot row recurred. All tasks were kept.

As a sensitivity check, removing the three affected batches leaves the
trained policy first on 29 rotor batches, 2,837 versus 2,861 for its
predecessor and 2,912 for near support. No cross batch changes. See
[identities and retained costs](../results/tiles/overlap.json).
Anonymous schedule equality ignores row order, descriptor values,
tie ranks and physical names. It cannot exclude partial similarities.
The paired tests assume exchangeability of independent batch signs.
The numerical totals for these particular inputs require no such
assumption.

The scorer counted 167,747 paid judgments across the 21 policies.
The independent audit reconstructed 183,749 distinct states within
their batches. This includes hypothetical rejections and full-information
checks. The hybrid evaluated 30,346 hypothetical offers and impact
42,192. The model bought 2,455 fewer labels than the deterministic
shuffle. The bit is an information budget. Replaying it from a table
does not incur the real calibration cost again.

Region construction took 1.79 CPU seconds and calibration 132.60.
Compiling the blind schedules used 1.29 seconds and constructing the
memory table 1.35. The actor processes used 2.22 CPU seconds for the
learned policy, 2.24 for near support, 2.54 for the hybrid and 1.59
for impact. The complete original run, including compilation and
verification, recorded 306.89 user and 21.02 system CPU seconds and
2,041.49 seconds elapsed on a shared host. A second independent archive
replay used 121.15 user and 12.19 system CPU seconds. The term study
used another 304.05 and 120.69 user CPU seconds for generation and
replay. These timings exclude the earlier training campaigns and
development. No clock comparison is a speed guarantee.

## Reproduce

Use Python 3.12, the project dependencies and a C++17 compiler.
The first five commands verify the released logs without extracting
the archive. The last two regenerate the deletion study and compare
all deterministic prices and trajectory digests.

```sh
sh tools/check-tiles.sh study
python3 -IB verification/tile_summary.py
mkdir -p build
c++ -std=c++17 -O3 verification/committee_replay.cpp -o build/replay
python3 -IB verification/tile_terms.py --executable build/replay \
  --prices results/tiles/terms.json --out results/tiles/terms-check.json
c++ -std=c++17 -O3 bench/tile_actor.cpp -o build/tiles
python3 -B -m bench.tile_terms --driver build/tiles --out results/tiles/terms.json
```

Use `sh tools/run-tiles.sh study build/rebuilt` to regenerate the entire
panel in a separate directory. Actor times will differ. The committed
measurements include the complete label tables, schedule commitments,
purchase paths and per-batch states. The main decisions were fixed before
drawing inputs. All subsequent work must treat these two families as
exposed.
