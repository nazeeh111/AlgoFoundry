# Which failure can the learner make visible?

The [original comparison](scan-source.md) used only answers equal to
one. The [expanded plan](scan-extension-plan.md) therefore permitted a
shortcut returning the pass index at a hard cap. It also admitted
state saturation at six different bounds. The uniform prior on 214,326
settings contains only four unbounded solutions selected by the data.
A posterior weight is either zero or the reciprocal of the number
still compatible. These updates change both the selected coefficients
and whether storage and iteration limits are active.

## The actual trajectory

| Evidence | Queries added | Tested subset sizes added | Remaining settings |
|---|---:|---:|---:|
| Original comparisons replayed | 5 | 10 | 1,808 |
| More one-box contrasts | 3 | 6 | 1,338 |
| Larger source pool | 3 | 9 | 80 |
| First generated contrast | 1 | 6 | 24 |
| Second generated contrast | 1 | 8 | 4 |

After the single-box phase the selected predictor always returns one
on balanced inputs. After the larger source phase it uses the correct
two nonzero coefficients but saturates at four and stops at pass three.
All 80 remaining settings agree on **every** source input. More copies
of those inputs cannot resolve the ambiguity.

The [inverter](../algofoundry/scan.py) works on the seven trained
coefficients. It inserts a required zero terminal and solves the local
update for each unknown input, rejecting ambiguous and impossible
steps. The learned transition proposed 28 balanced differences of box
populations. The larger model selected these two by disagreement.

| Signed frequencies by box size | First differing size | Remaining settings |
|---|---:|---:|
| `−1, 5, −10, 10, −5, 1` | 5 | 24 |
| `−2, 14, −42, 70, −70, 42, −14, 2` | 7 | 4 |

A second implementation [reconstructed the 24 proposal streams](../verification/scan_extension.py),
the posterior decisions, every vote on each selected input and the
subset counts. Each of the four survivors implements repeated signed
summation without clipping or early exit. The [proof by polynomial
division](scan-source.md) works on arbitrary finite integer arrays.

## Why this is a conditional transfer result

The initial transition and the next three checkpoints yielded no legal
new input. The fourth and fifth both reached four survivors under the
same 28-attempt budget. All 16 random streams and the endpoint control
left 20. Swapping the two new outcomes eliminated every program. Fixed
lexicographic order used four queries, versus two under disagreement.
A supplied finite-difference formula tied the learned generator exactly.
The stronger single query of size seven sufficed on its own, as a
retrospective exact search over the 28 examples confirms.

An unrestricted accumulator was already a correct member of the
original smaller class. The later experience only makes the extra
constraints identifiable in the larger one. No finite training set
can rule out every possible larger cap or register, since a bound
above all encountered values will be invisible. The choice of a
finite grammar, inverse solver and acquisition criterion is supplied.
These results were obtained after the first trial exposed its
constant-label weakness. They are separate from the held-out graph
experiment.

[All histories](../results/scan-expanded/history.json) ·
[Recorded fit cost](../results/scan-expanded-cost.json) ·
[Selected weights](../model/scan-expanded.json)
