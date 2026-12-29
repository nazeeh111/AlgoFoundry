# Later training lost ground on unfamiliar instruments

**The registered test failed.** The final 47-weight policy saved 110
site reads relative to its untrained starting point after one purchase.
It needed 31 more than its previous checkpoint, 34 more than training
on paths alone and seven more than a fixed shift comparison. None of
the eight component decisions or their conjunction passed.

[Plan](response-plan.md) · [Model](../model/response.md) ·
[First journal](../results/response-test/attempt.jsonl) ·
[All searches](../results/response-test/panel.zlib) ·
[All 440 comparison rows](../results/response-test/comparison.csv) ·
[Paired outcomes and decisions](../results/response-test/decisions.json) ·
[Process times](../results/response-test/times.json)

## What was measured

A **purchase** reveals how the instrument responds at a chosen time.
The policy uses only the final coefficients to choose its first
measurement. A shared compiler looks for a correct program requiring
fewer **reads** of initial sites each time it runs. A site holds one
integer vector. Every candidate must identify the last active channel
for every input satisfying the [signal promise](../model/response.md).
The experiment counts these two costs separately.

The [trained weights](https://github.com/nazeeh111/AlgoFoundry/commit/9587099ae411497550946f9781941c83469c2f3d)
precede the [protocol and evaluators](https://github.com/nazeeh111/AlgoFoundry/commit/5040929c354093c0a98b852b6dcc2f77d178df34)
and a separate [seed registration](https://github.com/nazeeh111/AlgoFoundry/commit/a5dbc3ddfa73d0cb061124525213a264cd338ecb).
The first draw completed. All 256 distinct terminal inputs were accepted
at nonce zero. All orders exceeded the fitting range. The four mechanisms
were held out of fitting. They share mathematical structure with
development tasks, and the seed commit was controlled by the author.

## Primary comparison

At a period cap of 59 the best terminal-only programs used 3,157 reads.
The known step-zero coefficients improved 34 cases, bringing the free
starting total to 3,123. This row is free in the panel. The original
development search charges for each earlier time it inspects.

There were 6,229 potentially useful rows across 214 cases. All policies
made 214 first purchases. Only **51 of 256** cases could actually improve.
The best attainable total in the declared class was 2,846. The final
policy captured 199 of 277 available savings on the first try. It
improved 40 cases and reached the optimum in 32 of the 51. Four
purchases raised that to 42. The 205 cases where no improvement was
possible count toward every method's hits.

The first two numeric columns give total site reads after at most
one or four purchases. Hits count cases reaching the optimum. Paid
counts actual purchases in the four-purchase search. Proof counts
purchases in a separate run to certify optimality. The last column
counts paired first-purchase wins, ties and losses **for the final
policy** against that row. A cheaper program wins.

| Method | One | Four | Hits 1 | Hits 4 | Paid | Proof | W / T / L |
|:---|---:|---:|---:|---:|---:|---:|---:|
| paths_alone | 2890 | 2879 | 242 | 248 | 761 | 5609 | 1 / 248 / 7 |
| paths | 2893 | 2873 | 241 | 249 | 762 | 5609 | 2 / 247 / 7 |
| no_time | 2907 | 2871 | 241 | 247 | 762 | 5609 | 3 / 246 / 7 |
| shift | 2917 | 2888 | 232 | 237 | 759 | 5608 | 16 / 233 / 7 |
| final | 2924 | 2882 | 237 | 247 | 763 | 5609 | — |
| pooled | 2924 | 2882 | 237 | 247 | 763 | 5609 | 0 / 256 / 0 |
| reverse | 2924 | 2881 | 237 | 247 | 763 | 5609 | 0 / 256 / 0 |
| hybrid | 2929 | 2900 | 229 | 236 | 760 | 5609 | 16 / 236 / 4 |
| products_alone | 2932 | 2877 | 235 | 248 | 765 | 5609 | 3 / 253 / 0 |
| forecast | 2943 | 2917 | 229 | 236 | 760 | 5608 | 17 / 232 / 7 |
| adaptive | 2943 | 2929 | 229 | 234 | 760 | 5608 | 17 / 232 / 7 |
| counts | 2959 | 2882 | 233 | 245 | 766 | 5613 | 7 / 246 / 3 |
| counts_alone | 2969 | 2882 | 233 | 245 | 763 | 5611 | 7 / 246 / 3 |
| no_shift | 2993 | 2913 | 231 | 243 | 771 | 5610 | 9 / 245 / 2 |
| neural | 3008 | 2941 | 226 | 237 | 769 | 5610 | 18 / 237 / 1 |
| floor | 3028 | 2886 | 228 | 242 | 760 | 5609 | 16 / 235 / 5 |
| strict_floor | 3028 | 2886 | 228 | 242 | 761 | 5610 | 16 / 235 / 5 |
| initial | 3034 | 2915 | 226 | 238 | 760 | 5608 | 19 / 230 / 7 |
| retrieve | 3046 | 2927 | 223 | 242 | 762 | 5608 | 20 / 231 / 5 |
| permuted | 3047 | 2963 | 212 | 224 | 779 | 5611 | 33 / 217 / 6 |
| period | 3054 | 2963 | 214 | 231 | 769 | 5609 | 30 / 225 / 1 |
| shuffle | 3095 | 3026 | 208 | 215 | 780 | 5610 | 37 / 219 / 0 |

## Which claims failed?

* **Best first purchase and refits.** A fit on paths alone spent
  2,890. The chronological final fit tied both pooled and reverse
  training on first-purchase cost in every case. Compared with pooled
  training it changed two first choices and zero returned programs.
  Reversing the curriculum changed five first choices and one program.
* **Improvement beyond controls.** The final policy beat its starting
  point, the permuted labels, the small network and retrieval. The
  fixed shift rule beat it on total reads. Against that rule the
  final policy saved 28 reads across 16 wins and lost 35 across seven
  losses. Counting wins alone reverses the ranking.
* **Progress at every checkpoint.** First-purchase costs went from
  3,034 to 2,959 to 2,893 to 2,924. Later training erased part of
  the gain. Removing the time and period feature group from the pooled
  fit improved 2,924 to 2,907. Removing the prefix and suffix comparison
  group worsened it to 2,993. The interventions retrain the model.
* **Four purchases.** The fit without the time and period group won
  with 2,871. In the separate expanded comparison it reached the
  global optimum on every one of the 128 inputs within four purchases.
* **Purchases for a proof.** All 22 methods certified the same minimum
  cost. Of the instance-wise floor of 5,608 purchases, 5,601 were
  mandatory by the lower-bound argument in the plan. Five methods,
  including the untrained policy, hit the floor. The final policy
  spent one extra purchase on `series-20`. It inspected times 44 and
  54 while the initial rule opened 54 immediately. The certification
  test had little room to separate good methods.
* **Family and distribution shifts.** The final rule won none of the
  strict comparisons below. The higher orders at the larger cap are
  the same 128 inputs with a widened compiler search. The two versions
  of those inputs count once each in separate comparisons.

| First purchase | Cases | Free | Optimum | Final | Best | Lowest cost method or methods |
|:---|---:|---:|---:|---:|---:|:---|
| Series | 64 | 932 | 785 | 812 | 787 | forecast, adaptive |
| Nodes | 64 | 841 | 803 | 822 | 819 | paths, paths_alone, no_time |
| Layers | 64 | 1159 | 1075 | 1106 | 1079 | paths_alone |
| Mixture | 64 | 191 | 183 | 184 | 183 | shift, hybrid, forecast, adaptive |
| Orders 45–60 | 128 | 1436 | 1295 | 1351 | 1318 | paths, paths_alone |
| Orders 61–76 | 128 | 1687 | 1551 | 1573 | 1570 | no_time |
| Orders 61–76, cap 97 | 128 | 1473 | 1345 | 1358 | 1356 | paths_alone, no_time |

## Where later training hurt

This is a post hoc diagnosis. The last update block changed 55 first
choices. Nine cases changed cost. Two improved by four reads in total.
Seven worsened by 35. The following three failures alone cost 27 reads.
All three recovered by the fourth purchase with the common compiler.

| Case | Second checkpoint, time → cost | Final, time → cost | Cost by four, both |
|:---|:---|:---|---:|
| layers-00 | 44 → 15 | 41 → 27 | 14 |
| layers-06 | 46 → 6 | 34 → 15 | 6 |
| layers-29 | 58 → 33 | 57 → 39 | 33 |

In the opposite direction, on `layers-52` the last block moved the first
choice from time 70 to 49 and cut the price from 21 to 18. Excluding
all four layered reversals would still leave a seven-read deficit.
There is no evidence here of a uniform advantage from more experience.

## Verification, resource use and limits

The [second implementation](../verification/response_panel.py)
rebuilt every matrix using separate formulas. It enumerated allowed
scales, checked each candidate price, reconstructed every selection
and replayed both purchase schedules. It checked 8,448 policy runs
and 217,007 purchases across 384 instrument and cap combinations.
The 579 checked program specifications count each distinct specification
once within an input and cap, including the free program. Each was
also executed on a constructed legal input. The [coefficient and margin
argument](../model/response.md) covers all legal trajectories.

Fitting and controls took 5.70 process seconds in the recorded training
run. The panel recorded 18.661 process seconds including shared
preparation (1.486), ranking and both schedules for all policies,
the price simulator, compilation and recording through serialization.
The final policy's ranking and two schedules used 0.445 seconds in
total, the shift rule 0.142 and the neural comparator 5.295.
The independent reconstruction took 50.48 user and 1.58 system seconds.
Elapsed times for the original panel, reconstruction and reporting
commands were 496.39, 1,426.59 and 11.71 seconds on a shared machine.
These are process observations, with no speed ranking claimed.
Information budgets were matched. Compute time, upstream research,
development runs and training costs differ.

This is a finite census of four constructed families. The network
has 392 parameters. The adaptive agent uses recent errors in its
forecasts. No general-purpose language agent or large pretrained
model was tested. The model learned to rank supplied features in
a fixed program class. The trial does not establish open-ended
invention, superiority to general agents or discovery of the
[boundary theorem](boundary-signal.md) by weight updates.

## Reproduce

Start from a checkout with full Git history. The first command uses
NumPy to reproduce training and verify the development results.
The second uses the Python standard library, checks the frozen
history and replays the completed attempt without changing it.

```sh
sh tools/check-response-search.sh
sh tools/check-response-panel.sh
```

The [report checker](../verification/response_findings.py) adds
case-level checks after the original registered evaluator runs.
The input archive is a zlib-compressed UTF-8 JSON list. Each item
contains the case specification and one or two evaluations in cap
order. Every evaluation stores the terminal-only cost, free program,
optimum, certificate floor, all eligible row prices and all methods.
Each method stores its two purchase paths and its programs at one,
four and certification. The program fields are read count, time,
period and multiplier. A time of −1 denotes the terminal-only program.
