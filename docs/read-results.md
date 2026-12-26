# A conditional read order beats a hindsight fixed order

**The advantage of branching transferred. The benefit of continued
training did not meet the registered criterion.** After each task was
given equal weight, a program trained on earlier problems used **3.49%
fewer scalar reads** than the best fixed order selected separately
on each target task with knowledge of every path. The result depends
on which proofs the verifier can use. Obtaining all the scalars from
scratch took longer than direct evaluation.

[Plan](read-plan.md) ·
[Code at registration](https://github.com/nazeeh111/AlgoFoundry/commit/91c4df8f25055e5c156a1ad836cac0f194cdeda6) ·
[Weights](../model/read-order.json) ·
[Scores](../results/read-transfer/summary.json) ·
[Physical audit](../results/read-transfer-check.json) ·
[All tied source optima](../results/read-sensitivity-check.json)

## What transferred

A filter designer needs a yes or no answer on whether an integer
formula fits a noise budget. The [existing forecasts](read-order.md)
supply a store of twelve estimates. A fixed verifier knows 108
inequalities. One learned program purchases the estimated excess
halfway through the last rounding step, in ten-millionths of the
allowance. When it reads at most 9,841,811 it buys a symmetric average
next. Otherwise it buys the estimate three quarters of the way through.
The verifier stops at the first proof. A price is requested only if no
proof fires after twelve reads.

There are 216 tasks in each of two physical domains, each with 72
instruments under three profiles. The paths are all possible decisions
in the binary search grammar, including paths no agent would submit.
Each starts with a fresh store. The actor sees no target history.
For a path with $h$ moves, the weight $256/2^h$ gives each task 256
units of mass. Table entries are summed reads at these weights.
Within each domain divide by 55,296 for mean reads per path. The last
column drops the weights.

| Program | Heat | Aperture | Both, raw |
|---|---:|---:|---:|
| Best proof size on each path | 110,946 | 112,973 | 72,960 |
| Learned, stage five | **111,433** | **114,372** | **73,264** |
| Earlier, stage one | 111,518 | 114,370 | 73,285 |
| Earlier, stage three | 111,524 | 114,469 | 73,302 |
| Balanced training | 111,424 | 114,453 | 73,251 |
| Reset cutoff to one | 111,331 | 114,483 | 73,247 |
| Analytic | 111,455 | 114,903 | 73,393 |
| Integer midpoint | 111,489 | 114,899 | 73,395 |
| Fitted fixed | 116,855 | 118,881 | 74,913 |
| Balanced fixed | 116,777 | 118,480 | 74,790 |
| Best fixed on each target task | 116,443 | 117,529 | 74,646 |

The hindsight oracle may use a different permutation on each task.
It cannot use different permutations on two paths of the same task.
An exact subset optimization over all $12!$ permutations selects each
order. The charge omits all oracle optimization work. The first line
is a lower bound that allows even the choice of proof to see the path.
Unresolved paths are charged twelve reads for every method.

## What the experiment rules out

The plan was published after generating the field inputs, while
the 41-controller study was still running. Its design used the
physical definitions, a tiny pilot and completion information. The
test was scored only after the full panel and its controller audit.
It is a secondary experiment on the same 432 tasks, with a separate
outcome. The 36,288 paths are 36,288 inputs to a verifier. They are
not independent samples of tasks.

Use paired differences in weighted reads, positive for savings.
Sum within instruments, then count sign flips exactly. A criterion
requires all its component comparisons to save reads with a one-sided
tail below 0.05 in both domains. Inference assumes independent,
exchangeable block signs. The literal counts need no such assumption.

| Opponent | Heat savings | Heat tail | Aperture savings | Aperture tail |
|---|---:|---:|---:|---:|
| Fitted fixed | 5,422 | $2^{-71}$ | 4,509 | $7.65\times10^{-16}$ |
| Balanced fixed | 5,344 | $2^{-71}$ | 4,108 | $8.59\times10^{-14}$ |
| Best fixed per task | 5,010 | $2^{-71}$ | 3,157 | $1.22\times10^{-9}$ |
| Stage one | 85 | 0.000122 | −2 | 0.518 |
| Stage three | 91 | 0.000061 | 97 | 0.00366 |
| Reset | −102 | 0.948 | 111 | 0.00552 |
| Analytic | 22 | 0.388 | 531 | 0.000146 |
| Balanced | −9 | 0.656 | 81 | 0.125 |

The fixed-order and hindsight criteria passed. On heat, 71 instruments
improved over hindsight and one tied. On aperture the tally was 60
wins, four ties and eight losses. At the individual task level the
program beat, tied and lost to hindsight on 324, 79 and 29 tasks.
Aperture stage one beat the final checkpoint by two weighted reads.
The cutoff reset saved more on heat. On the signed heat shift alone
the analytic control used 37,085 weighted reads against 37,125 for the
primary program. The cumulative, specificity and shift claims failed.
No secondary model replaces the selected one.

## Sensitivity to ties

The [additional diagnostic](read-sensitivity.md) asks for the exact
range over **all** training minimizers, allowing a separate
extreme choice on each target domain. The lookup models use the
smallest number of intervals that attain the unrestricted empirical
optimum. The endpoint programs use target outcomes and are unsuitable
as prospective choices. The [algorithm](memory-range.md) accounts
for equal readings, integer placements of a threshold between two
training values, and every optimal suffix order.

| Source and target | Fixed | One comparison | Minimum-size lookup |
|---|---:|---:|---:|
| History to heat | 116,843–116,855 | 111,433 | 111,430–119,656 |
| History to aperture | 118,798–118,881 | 114,334–114,660 | 113,848–127,778 |
| Balanced to heat | 116,777–116,841 | 111,418–111,553 | 111,483–116,946 |
| Balanced to aperture | 118,480 | 114,332–114,941 | 114,107–123,297 |

Even the **worst** one-comparison minimizer beats the best
training-optimal fixed order in all four comparisons. It also beats
the per-task hindsight cost in the preceding table. Each lookup range
overlaps its one-comparison range. In every row the best lookup
beats every training-optimal fixed order, and the worst loses to
every such order. Thus picking a smallest program among the lookup
minimizers still leaves consequential freedom. See the
[attaining programs](../results/read-sensitivity).

## Work and independent verification

The [reader](../verification/read_transfer.py) rederived the exact
responses of all 36,288 integer formulas, including 1,905 successes.
Every method requested the same nine direct prices, all on aperture.
All other decisions agreed with reconstruction. Across 435,456
observations the largest error was half a tick. The contract allows
ten. This does not give a uniform floating-point guarantee on other
instruments.

| Operation | CPU seconds |
|---|---:|
| Prepare each problem | 4.285 |
| Generate the store, including tree expansions | 23.561 |
| Prepare bounds | 0.317 |
| Run the learned verifier | 0.093 |
| Run its fixed counterpart | 0.089 |
| Resolve the nine direct requests | 0.005 |
| Compute all prices on a separately expanded tree | 3.945 |
| Compute hindsight baselines | 13.865 |

The 38,897 inequality checks by the deployed program add arithmetic
cost beyond the number of scalars bought. The direct control starts
from expanded parents, with its setup outside the timer. The stored
measurements require extra work. These component clocks cannot establish
a full-pipeline speedup. The result concerns access to an existing store,
as might occur when inference and checking run separately. The
[raw clocks](../results/read-transfer-time) retain elapsed times on
the shared host.

Run `sh tools/check-fields.sh read` to regenerate the deployment and
recheck the physical evidence. Run `sh tools/check-read-sensitivity.sh`
to reproduce the tie intervals and their witnesses.
