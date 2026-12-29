# Exactly when the teacher can forget its examples

[Fit the transitions](../bench/routed_stream.py) ·
[Verify independently](../verification/routed_stream.py) ·
[History](../results/routed/stream.zlib) ·
[Tests](../tests/test_routed_stream.py)

A teacher sees a stream of tasks. Each task routes three signed
signals, with magnitudes $(T,U,V)$, to three channels. We need the
channel of the first signal. We already know the [learning rule](../model/routed.md)
and the [preference the next learner needs](routed-transfer.md).
What happens if the teacher itself keeps only its weights and mask?

**With equal nuisance magnitudes, the teacher can match full replay
after every prefix of every stream.** Try the current model on the
incoming task. If it passes every comparison, keep it. Otherwise
run the original mask search and fit on just that task, starting
with the current weights. The teacher never retrieves an old example.
This result is about a particular supplied update rule on an
exact domain. All these analyses followed inspection of the course.

```python
from bench.routed_stream import empty, retain
from bench.routed_student import train

teacher = empty()
for magnitudes in [(1, 2, 2), (9, 3, 3), (11, 7, 7), (4, 1, 1)]:
    teacher = retain(teacher, magnitudes)
assert teacher["weights"] == [-2, 1, -1, 0, 0, 0, 0, 0]
assert train(teacher)["model"]["weights"] == [-6, 3, -3, 2, -2, 0, 0, 0]
```

The implementation expects positive integers. The proof applies
to exact positive ratios, with independent signs and every routing.
The amplitude sets and all comparisons on a current task are available.
An ambiguous task is rejected.

## Which examples force a transferable score?

For the [five selected features](routed.md), the following three
kinds of solvable task together are necessary and sufficient to
force every strict linear fit to work universally.

1. $U=V$ and $T=3U$.
2. $T=2U$.
3. $T=2V$.

To see necessity, the proof of the five-margin theorem requires
the projected pairs $(20,1),(12,16),(16,4)$. No extra bits can
be shared by either end of these three differences. A winner
cannot match silence, a rival cannot match A alone, and the AB
and C tests cannot both hold. The first pair requires a common B
and C symbol at an ABC channel. Thus $U=V$ and $T=3U$, since
$T=U$ is ambiguous. The second needs AB to produce a B symbol,
and the third needs AC to produce a C symbol. These force $T=2U$
and $T=2V$, respectively.

For sufficiency the first kind gives both the quiet comparison and
the A versus BC comparison by scaling $(3,1,1)$. If $T=2U$,
solvability excludes $V\in\{U,2U,3U\}$. Compare $T-U$ against $V$
and $T+V$ against $U$ to obtain $(12,16)$ and $(0,12)$. Similarly,
when $T=2V$, compare $T-V$ against $U$ to obtain $(16,4)$.
All five margins follow. No solvable task satisfies two kinds.

In particular, the wrong score $(-4,3,-3,2,-2)$ fits every
solvable positive signed triple except multiples of $(3,1,1)$.
Of the four universal errors it makes, **only** $(148,65)$ is
possible in this arithmetic setting. No number of tasks avoiding
that ratio can force the missing strict direction in this class.

The independent checker enumerates all possible equalities among
the 27 signed partial sums. Subtract their coefficient vectors,
discard zero and single-sign differences, and identify proportional
differences. This leaves 30 planes through the origin. A positive
triple lies on none, just one or the intersection ray of two
independent planes. There are 82 such positive rays. The verifier
checks that triples with coordinates 1 through 8 actually realize
all 113 patterns, rather than assuming a finite grid is representative.
Of these, 29 are ambiguous. The other 84 produce 63 distinct
comparison sets with 143 pairs in their union.

## Why retaining the weights works on one domain

For $U=V$, normalize $U$ to one. Two signed partial sums with
different coefficients of $T$ can become equal only at ratios $T/U$ of
$1/2,1,3/2,2,3,4$. Ratios 1 and 2 are ambiguous. The other four
and one ordinary ratio give five input types. They produce four
nonempty teacher states. In the table, tests not listed have
weight zero.

| Level | Arriving ratio | Nonzero coefficients | Mask |
|---:|:---|:---|---:|
| 0 | Empty history | None | 0 |
| 1 | $1/2$ | ABC $+1$ | 128 |
| 2 | $3/2$ or ordinary | B $-1$, BC $-1$ | 68 |
| 3 | $4$ | Empty $-1$, A $+1$, B $-1$ | 7 |
| 4 | $3$ | Empty $-2$, A $+1$, B $-1$ | 7 |

The checker reconstructs every rejection and coefficient change
for all 32 subsets of the five input types and all five arrivals
after each. Starting at the fit for a subset, replay on the enlarged
set yields the higher of the old and arriving levels. So does the
rule that retains the weights on success and fits just the current
task on failure. This is a finite transition proof for arbitrary
streams, including repeated tasks. The levels in this table are
an explanation of the learned states. The update code never reads
the levels or computes the ratio.

Over any length, at most four searches, 112 mask trials and eight
updates are needed by the guarded rule. These are separate maxima.
The rule still observes each current task and checks its comparisons.
The bound does not apply to the cost of reading a stream.

## What the student inherits

The five solvable tasks through magnitude three have 31 nonempty
subsets. All 16 containing $(3,1,1)$ give the right advice to a
fresh student. Fourteen others reverse it and one ties. A strict
fit to just the earliest block need not give the advice. On mask 7,
$(-1,1,-2)$ fits all four other early tasks and reverses the
comparison. The true through-three checkpoint includes the task
that excludes this counterexample.

The next table follows every order of those five tasks. Each policy
sees the same 1,080 signed placements per order. All reported teacher
work is summed over orders. A success means the resulting teacher
allows a fresh student to recover the exact released weights.
A guard skips a fit on a task already solved. Replay keeps *all*
tasks, even those that caused no fit.

| Teacher update | Successful orders out of 120 | Mask trials | Updates |
|:---|---:|---:|---:|
| Always fit the current task | 24 | 15,360 | 1,080 |
| Replay at every step | 120 | 19,728 | 804 |
| Guard, current task only | 120 | 7,206 | 804 |
| Guard, full replay | 120 | 7,206 | 804 |

Always fitting the current task works exactly when the decisive
example comes last. The guard explains the drop in mask trials.
Both guarded methods have the same totals. The gain over guarded
replay is the ability to discard the old tasks. These counts exclude
guard comparisons and the subsequent student fit. No runtime
advantage follows from this table.

## When unequal nuisances are allowed

History one consists of $(1,2,2)$ and history two of $(1,2,4)$.
The original learner returns identical mask 128 and weights.
Give both $(3,1,1)$ next. Replay now produces masks 7 and 35.
No deterministic update given only the former model and this new
task can reproduce both replay outputs. The guarded rule returns
mask 7 and forgets $(168,16)$ on the second history. This lower
bound is for exact reproduction of this learner. A different
procedure could encode additional information or begin with a
universal solution.

There is also an example where **every** task has unequal nuisances.
Start with either $(2,1,4)$ or $(2,3,4)$. Both return mask 160 with
weights 2 on AC and 1 on ABC. Present $(4,1,2)$ next. Full replay
returns masks 85 and 15 respectively. The guarded rule returns
mask 15 and loses $(32,140)$ and $(140,16)$ on the first history.
The tests reconstruct and independently check all these searches.

## An extra task can reduce wasted fitting

Fit $(3,1,1),(2,1,4),(2,4,1)$ together from zero. Masks 170,
172 and 184 each pass the cycle test but spend all 256 allowed
updates without finding a linear score. For each of these masks
the following full comparisons have projected differences summing
to zero, ruling out a strict linear fit.

| Mask | Comparisons, with multiplicity |
|---:|:---|
| 170 | $(8,176),(32,140),(192,1),(192,1)$ |
| 172 | $(10,1),(34,192),(130,104)$ |
| 184 | $(10,4),(34,192),(130,104)$ |

Adding $(4,2,1)$ turns all three failures into immediate cycle
rejections. There are still 164 masks attempted and exactly the
same 21 distinct differences at the accepted mask 31. The fitted
weights and the 57 updates on that mask agree. Total updates fall
from 825 to 57 and total distinct margin evaluations from 15,096
to 1,218. The extra task costs 216 more simulated histories.
This is a post hoc study of a supplied search strategy. The
zero-sum certificates also show why a stronger feasibility test
could avoid those wasted iterations without the extra task.

```sh
sh tools/check-routed-stream.sh
```
