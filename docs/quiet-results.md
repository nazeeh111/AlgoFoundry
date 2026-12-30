# The final model used 64 trials. Two controls used 62.

The final selector found a certified program for all **42** primary
instruments. It took **64** trials. A success-frequency model and
a lookup method that retains training cases each took **62**.
The registered decision was negative. Costs decreased at every
checkpoint, meeting one of the two performance conditions.

[Protocol commit](https://github.com/nazeeh111/AlgoFoundry/commit/20dad1660f7fdc5c94592177e7de9693e02f8029) ·
[Registration commit](https://github.com/nazeeh111/AlgoFoundry/commit/891ce15ccd229bf1050975353ef239f4e4ab83fc) ·
[Complete journal](../results/quiet/attempt.jsonl) ·
[All cohorts](../results/quiet/summary.json) ·
[Weights](../model/quiet-rank.md)

## The experiment

The [universal decoder](routed-quiet.md) can skip an assignment
search when the number of events exceeds the number of nonquiet
sites by at most one. We asked for a stronger program that extends
that guarantee to two for a particular unfamiliar instrument.
One trial submits six integer coefficients and receives acceptance
or a failed comparison. Programs are drawn from a library of
14,896 candidates. All methods get at most eight submissions
per book and the same fixed order of counterexamples. The
[plan](quiet-trial.md) defines the exact inference costs, data,
controls and pass criterion.

Training used signed arithmetic with two to four events. The
generator created 128 instruments with five through eight events
using four mechanisms for shared symbols. Six instruments had
fewer shared symbols than requested. All were retained. Of 128
instruments, 110 have a solution in the library. The instruments
induce 61 distinct sets of constraints. None exactly matches a
signed training set, but eight occur in the broader precommitted
exposure list. Of the remaining 53, eleven have no solution
in the grammar. The first occurrence of each of the 42 feasible
sets constitutes the primary comparison.

## What each policy achieved

The score charges the first successful trial number, or nine for
no success within eight trials. The actual calls column counts
only submitted programs. All columns are for the primary cohort.

| Policy | First try | Solved | Cost | Actual calls |
|:---|---:|---:|---:|---:|
| Initial | 0 | 32 | 291 | 281 |
| After two events | 0 | 34 | 277 | 269 |
| After three events | 13 | 42 | 95 | 95 |
| After four events | 27 | 42 | 64 | 64 |
| Frequency | 27 | 42 | 62 | 62 |
| Last block only | 27 | 42 | 65 | 65 |
| Rotated weight lookup | 0 | 23 | 340 | 321 |
| Distance to local score | 13 | 42 | 104 | 104 |
| Distance to alternating signs | 14 | 42 | 120 | 120 |
| Fixed random order | 0 | 32 | 304 | 294 |
| Final ranking without feedback | 27 | 39 | 86 | 83 |
| One-step minimax | 0 | 41 | 224 | 223 |
| Minimax with frequency ties | 27 | 42 | 110 | 110 |
| Training-case retrieval | 27 | 42 | 62 | 62 |
| Minimax with private-symbol constraints | 27 | 42 | 76 | 76 |

All 15 policies ran on all 128 instruments, making 6,496 submissions
over 1,920 searches. The final selector also refuted all 18 infeasible
books by exhausting the compatible program set. The finite library
can be insufficient even on a perfectly solvable instrument.

### Where the two extra trials went

Frequency and the final selector tried the same program first.
On the 15 problems it missed they took different paths. The final
model cost less on two problems and more on three. The other ten
changed paths without changing costs. Instrument numbers below are
one-based in the order of the data rows, excluding the header.

| Instrument | Mechanism | Final | Frequency | Difference |
|:---|:---|---:|---:|---:|
| 8 | Drop | 3 | 2 | +1 |
| 13 | Drop | 3 | 2 | +1 |
| 65 | Triangle | 2 | 3 | −1 |
| 66 | Triangle | 2 | 3 | −1 |
| 77 | Triangle | 5 | 3 | +2 |

The two Drop examples receive the same first correction. The
final selector then proposes program 11324. Frequency proposes
11316 and succeeds immediately. On instrument 77 two candidates
satisfy the complete specification. The final model reaches 5175
after four misses. Frequency reaches the same program after two.
Program identifiers are zero-based indices into the
[fixed library](../algofoundry/quiet_rank.py).

The last-block and final rankings diverged on just two of the 42
proposal paths. Only instrument 8 changed cost, by a single trial.
The evidence for cumulative benefit over last-block training is
therefore particularly weak. Both the value and frequency weights
can be refitted from pooled data in any order.

### How new were the tasks?

Only **six** eligible sets contain a direction absent from the
entire 521-set inventory. On those six, the final model, frequency,
last block and retrieval each cost nine, while informed minimax
cost six. This is a small descriptive check. Most primary tasks
recombine familiar comparisons in a new way. On all 110 feasible
books with repetitions the final model takes 155 trials, frequency
153 and retrieval 152.

## Compute and storage

All programs faced the same verifier-call budget. The experiment
used one CPU process. In the original run, reconstructing all
729 reply masks took 5.345 process seconds and preparing the
controllers took another 0.207. The final policy's searches
including the verifier used about 5.17 ms across all 128 books.
Frequency used 3.32 ms and retrieval 17.06 ms. Minimax with the
common tie order took about 798 ms. These are observations from
one run, sensitive to platform, logging and warm caches. Preparing
the generators, calculating the full feasibility labels and the
independent audit are separate. The entire recording command used
8.26 user and 1.44 system CPU seconds on the recording host.

The [journal header](../results/quiet/attempt.jsonl) records the
fixed-width accounting. The shared program table is 89,376 bytes,
the common reply masks 1,357,398 bytes and one live candidate set
1,862 bytes. The final ordering uses 2,022,132 logical bytes as
a sequence of full tie masks, frequency 396,606 and retrieval
507,968. An alternative representation can be much smaller.
The compressed on-disk weights for all four arrays take 23,510
bytes. The logical sizes exclude interpreter and transient storage.

## Reproduce and interpret

```sh
sh tools/check-quiet-rank.sh
sh tools/check-quiet-trial.sh
sh tools/check-quiet-panel.sh
python3 -IBu tools/quiet_lock.py
```

Use Python 3.12 and the standard library. Only the last command
requires the original Git history. The first three are also
usable in an offline copy containing the input manifest, named
inputs, registration, journal and summary. Each journal line after
the header contains an instrument, its hidden comparison order,
the number of valid actions, the 15 paths in header order and
the process timings. A response index from 0 to 728 is the
zero-based lexicographic rank of a six-entry difference over
$(-1,0,1)$. A null response denotes acceptance.

The independent audit reconstructs comparisons from actual
disjoint placements, recomputes feasibility, checks all choices
and stopping decisions, and recalculates the scores. It checks
the timing records for shape only. The policy for ordering replies and the learning objectives
were fixed before the draw. Other reply orders can give different
proposal paths. These results
support a learned proposal preference within this particular
class. They do not establish superiority over strong frozen
policies, a benefit from training order, or invention beyond the
supplied program grammar.
