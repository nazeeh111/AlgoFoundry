# What changed when the weights changed?

On 64 synthetic arrays with deliberate cancellation, a signed reduction
learned from two kinds of counting experiment selected useful measurements
and recovered **64 optimal layouts**. The first checkpoint recovered
four. The neural comparison recovered seven. This difference disappeared
on the 64 arrays with ordinary random signatures.

The strongest explanation is unusually simple. The first checkpoint
learned the right relation on a particular input scale. Change that
scale before applying it and every decision matches the final weights.
The last training block alone also recovered those weights.
**The registered criterion for strong cumulative superiority failed.**

[Protocol](reduction-plan.md) · [Input geometry](calibrated-layouts.md) ·
[Model card](../model/cancellation.md) · [All 17 methods](../results/reduction/comparison.csv) ·
[Every paired decision](../results/reduction/decisions.json) ·
[Complete compressed history](../results/reduction/history.zlib)

## What was learned

An experiment placed two opposing pulses at adjacent positions and
returned one bit indicating whether they cancelled. Ten weight changes
over 133 observations produced a program with four nonzero integer
coefficients. It computes successive ratios of terms in a binomial
expansion. The [training and rank audit](cancellation.md) gives the
independent recovery of the coefficients. The identity is classical.

Consider a new sensor with a local signature of signed changes. Several
large terms can sum to zero, in which case the sensor will be silent
whether or not the probe found the hidden coordinates. The learned
program ranks the six sensors by absolute predicted response. A common
search bisects groups of axes, then verifies the layout. A wrong
proposal leads to a known feasible fallback that needs nearly twice
as many entries. In a second domain the same program selects a
component of a curve with the largest change at a specified point.

The training data include no deployment arrays or curves. We supplied
the sensor interface, search procedure, the two representations and
their mapping to the same arithmetic. In particular, the sparse
generator uses the inverse binomial transform to leave **one**
responsive sensor at each order. Exact reuse under the correct mapping
was an algebraic prediction. The test measures whether the implementation
realizes it and which controls also do.

## Same allowance, different outcomes

Entries below count exact solutions out of 64. “Raw” uses the
unweighted signed changes on a rational curve. “Weighted” supplies
the control weights in the input transformation.

| Frozen method | Sparse layouts | Diffuse layouts | Polynomial curves | Raw | Weighted |
|---|---:|---:|---:|---:|---:|
| Initial | 3 | 64 | 26 | 14 | 13 |
| First checkpoint | 4 | 64 | 14 | 19 | 18 |
| Neural, 36 parameters | 7 | 64 | 59 | 46 | 59 |
| Neural with rational rounding | 22 | 64 | 59 | 46 | 59 |
| Retrieve past ratios | 3 | 64 | 48 | 37 | 41 |
| Shift learned coefficients by one position | 3 | 64 | 41 | 35 | 41 |
| Seeded shuffle | 3 | 61 | 7 | 16 | 16 |
| Final program | **64** | **64** | **64** | 44 | **64** |
| First checkpoint after rescaling | 64 | 64 | 64 | 44 | 64 |
| Last block alone | 64 | 64 | 64 | 44 | 64 |
| Classical adjacent reduction | 64 | 64 | 64 | 44 | 64 |

The preceding checkpoint, both word blocks alone, the reversed course
and the fit without predictions also matched the final program.
We checked equality of the actual choices and trajectories in these
controls, including the mistakes under the representation shift.

The cap on target measurements was the same per instance. The numbers
actually used differed. Across the sparse arrays the final program
spent 877 target readings, the first spent 618 and the neural comparator
spent 610. An incorrect inference can finish early. It would be wrong
to attribute the difference in optimal layouts to fewer target readings.
The more controlled comparison below requires every method to recover
the same optimum.

### First checkpoint and scale

Write $n$ for the number of reduction steps, $i$ for the current
position and $p,q$ for the two settings. The first checkpoint's ratio
is $(n-i)(3-p)/(p(i+1))$. It has a positive transition only for
$p<3$. At the other settings it abstains. All six scores tie and the
first component is selected. Of 32 polynomial cases with a defined
transition, it got six right, including one of the 16 shifted cases.
The 32 abstentions yielded eight right by the tie rule. This satisfies
the comparison on applicable cases separately.

The first stage saw only $p+q=3$. Put $p'=3p/(p+q)$ and
$q'=3q/(p+q)$. Since $(3-p')/p'=q/p$, the early ratio becomes exactly
the final one for **every** positive input. A scalar normalization
recovers the apparent gain of the later updates. The updated program
uses the supplied variables directly. The run does not show that a new
computational principle was impossible for the early weights.

## Cost at equal certified quality

A paid control is a measurement on a reference array whose marked
axes are known. Every comparable method has the same control budget
and the same opportunity to reuse responses within a search. A
responsive control must be obtained before using that sensor on
the target. Every method succeeded on every case.

| Policy | Sparse control readings | Sparse total | Diffuse total |
|---|---:|---:|---:|
| Final program | 225 | 1,102 | 1,096 |
| Classical or normalized early rule | 225 | 1,102 | 1,096 |
| First checkpoint | 612 | 1,489 | 1,096 |
| Neural | 565 | 1,442 | 1,096 |
| Rounded neural | 505 | 1,382 | 1,096 |
| Retrieval | 654 | 1,531 | 1,096 |
| Total unsigned magnitude | 705 | 1,582 | 1,098 |
| Adaptive feedback | 717 | 1,594 | 1,098 |
| Shuffle | 783 | 1,660 | 1,101 |

All rows in this table include 877 target readings on sparse and
871 on diffuse arrays. The final program chose a responsive control
first at all 225 distinct task and pool-size combinations per family.
It saved 280 readings over the rounded neural comparator on sparse
arrays. The prescribed control requirement is a feature of this
comparison. A solver that knows the response law can skip calibration.

The [neural fit](../bench/cancellation_net.py) used the same 73 measured
cancelling pairs. With 12 hidden units and 960 batch updates its mean
squared training error on the log ratios fell from 2.77 to about
0.00012. Its direct integer implementation exactly cancels none of
the 73 pairs. Projecting to bounded rational ratios recovers 67.
On the shifted sparse half both neural implementations recovered
zero of 32 layouts directly. On polynomial curves, the neural method
still retained 99.49% of the best response averaged over all 64.
Small approximation errors matter differently for a zero test and
for a maximum.

## A change of representation

On rational curves the correct weighted input recovers all 64 winners.
Without the transformation the learned program gets 44 and retains
about 90.69% of the best response. The neural comparator gets 46 and
retains 92.28% on these raw inputs. This is a concrete loss for the
exact learner. The extra control-point weights are supplied by the
investigator. The learned rule did not infer them.

## Timing and verification

The [measured ranking times](../results/reduction/clock.json) cover
three rotated runs and separate coefficient caches per method.
The final program used median process time of 13.89 ms to make 900
array rankings and 29.30 ms for 256 curve rankings. Direct repeated
summation took 29.88 and 71.21 ms. Precomputing coefficients can
equally benefit an explicitly written binomial routine. No speed
advantage over that approach is established. The full 256-task run
used 2.06 process seconds on a busy host and 63.78 seconds elapsed.
The neural fit used about 0.51 user CPU seconds. Replaying the five
exact training schedules took about 1.13 process seconds. The separate
active experiments are costed in the [training study](cancellation.md).

The [protocol commit](https://github.com/nazeeh111/AlgoFoundry/commit/4a13e98efacd54b010a097960ef21bea1b946a2b)
was verified against the authorized remote before the
[seed and file digests](../results/reduction/registration.json)
were committed. The [first attempt](../results/reduction/attempt.jsonl)
has both endpoints and all 512 input and result digests. Independent
replay checked 8,704 decisions, 68,583 array readings, 4,352 curve
choices, the input roster, all paid control and verification prices
and the summary. The four narrower registered checks passed. The
fifth, strong cumulative superiority, failed as anticipated.

Use a full Git checkout with the registered history and Python 3.12.

```sh
sh tools/check-reduction.sh
```

The [separate verifier](../verification/reduction_panel.py) reconstructs
the inputs and uses a different price calculation and pool traversal.
For small instruments, [physical checks](../tests/test_reduction_physics.py)
construct the individual rows and evaluate 2,912 counts. The large
instances are implicit. No dense allocation is required.

This study has a fixed controller and an exact classical ceiling.
It does not compare with external language agents, natural sparse
array corpora or hardware throughput. Its strongest positive
conclusion is exact reuse on an intentionally shared algebraic
structure. Its strongest negative result is that an input rescaling
alone reproduces the entire apparent checkpoint improvement.
