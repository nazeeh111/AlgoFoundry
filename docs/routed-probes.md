# Teaching a correct rule and identifying its memory require different experiments

[Diagnostic policy](../model/replay-probes.json) ·
[Synthesis](../bench/replay_probes.py) ·
[Independent check](../verification/replay_probes.py) ·
[Results](../results/routed/probes.json) ·
[Certificates](../results/routed/probe-certificates.json)

In the [fixed-feature replay model](routed-replay.md), three signed
tasks suffice to teach a universally correct score. Do those same
experiments reveal what the learner will do in the future? No.
Even after arbitrary sequences of the three tasks, five pairs
of states remain indistinguishable. Adding either $(2,3,4)$ or
$(5,2,1)$ fixes this. Adding $(4,2,1)$, the task that previously
[avoided 768 unproductive updates](routed-stream.md), does not.

## Experiment contract

An unknown starting checkpoint belongs to the specified replay
learner. Read its five weights for free. One paid trial feeds a
solvable triple and reports the new weights. A trial may first
restore the **entire** original checkpoint at no charge. The
history stays hidden throughout. The output is the initial
state among 117 possible future behaviors. Indistinguishable raw
histories need never be separated.

This requires a resettable copy, or an equivalent service with
access to the full starting state. It is impossible to recover
lost history by restarting with bare weights. A trial changes
the copy. The diagnostic should never run on a unique original.

**Two costs.** A menu is the set of distinct task types the
experimenter can use. Its width measures the repertoire needed
across all possible starting weights. Within one diagnosis count
each trial, including repetitions. A new trial can depend on every
previous answer. Initial output and menu construction are separate
from this cost.

| Available menu | Identifiable | Optimal worst trial count |
|:---|:---|---:|
| Three teaching tasks | 112 classes among 117 states | Impossible for all states |
| Any of the six smallest complete menus | 117 | 5 |
| Best five-type menus | 117 | 4 |
| All 25 task types | 117 | 4 |
| All types, without reset | Incomplete | Impossible for all states |

There are 144 complete menus of width five, of which 18 attain four
trials. The synthesized policy uses $(3,1,1),(2,1,4),(2,3,4),(2,4,1)$
and $(4,2,1)$. With this repertoire it attains the unrestricted
minimum for every visible weight tuple.

## A criterion for complete menus

The 117-state machine has no directed cycles except self-loops.
On raw states every proper transition enlarges the comparison
set. A cycle between distinct compact states could be repeated
forever and lifted to an infinite sequence of proper transitions
in the finite raw graph, a contradiction.

The following argument works for any **finite deterministic machine**
with an output at each state and no proper cycles. For each pair
of distinct states displaying the same output, list the inputs
that send them to two different states and move at least one
of them. A menu distinguishes all states precisely when it hits
every list.

* If it misses a list, any allowed action fixes both states or
  merges them. No sequence or sequence of resets can tell them
  apart.
* If it hits every list, pick one such input for a pair still
  displaying the same output. Their successors remain different
  and their summed heights strictly decrease. Height is the
  maximum number of proper transitions remaining along a path.
  Repeating must eventually give different outputs. With reset,
  these pair experiments can eliminate candidates one by one.

For this machine, after removing redundant supersets, there are
only six lists. Here each three-digit string abbreviates a triple
of magnitudes. For example 214 represents $(2,1,4)$. Each entry
stands for its projected comparison set.

| Requirement | Choose at least one of |
|---:|:---|
| 1 | 311 |
| 2 | 133, 142, 214 |
| 3 | 214, 215, 425 |
| 4 | 234, 125, 521 |
| 5 | 234, 513, 521 |
| 6 | 241, 251, 452 |

Requirements 1, 2, 4 and 6 are disjoint. Thus at least four types
are necessary. At width four, requirements 2 and 3 force 214,
and requirements 4 and 5 force either 234 or 521. The final choice
can be any of 241, 251 or 452. These give exactly six menus.
The three teaching tasks are 311, 214 and 241. The independent
checker confirms the 112-class result by partition refinement
over that restricted alphabet and tests every single addition.

## Diagnosing an unknown state

Keep a set of possible pairs $(s,t)$ of initial and current
states. Initially $s=t$ and all candidates have the observed
weights. A trial maps $t$ forward, starting from $s$ instead if
resetting. Split the possibilities by the observed successor
weights. A leaf is valid when only one starting state remains.

For each menu, try budgets in increasing order. A budget of zero
suffices only at a leaf. At a positive budget an action succeeds
if every nonempty answer group can be solved with one fewer trial.
This induction gives an exact optimum. The verifier reverses the
quantifiers and searches for an adversarial answer to each proposed
trial. It also runs the policy against all 117 states and checks
all possible observations and the reported costs. The tests drive
the actual integer fitter from a representative history of each
state, without giving the diagnostic tree access to the archive.

| Worst number of trials | 0 | 1 | 2 | 3 | 4 |
|:---|---:|---:|---:|---:|---:|
| Starting weight tuples, adaptive | 27 | 9 | 8 | 3 | 2 |
| Starting weight tuples, fixed after the first read | 27 | 9 | 8 | 2 | 3 |

The fixed schedules in the certificate apply to the selected
five-type menu. A breadth-first search checks possible transcripts
and reset schedules chosen after observing the initial weights.
This control already achieves the same worst-case cost of four.
Only at initial weights $(-2,1,-1,1,0)$ does adaptation lower the
cost from four to three, even allowing the fixed schedule all 25
types. These counts weight distinct outputs equally. They are
not estimates for a random stream.

**Without reset.** At $(-3,2,-1,0,-3)$ there are ten possible states.
Only 122, 133 and 425 avoid merging two or more candidates. Each
fixes all ten. Every first informative step therefore destroys
information needed to distinguish a pair. This also proves that
choosing actions adaptively cannot rescue the no-reset protocol.

## Run it

```sh
sh tools/check-routed-replay.sh
sh tools/check-replay-probes.sh
python3 -B -m algofoundry.replay_probes
```

The default demonstration starts with histories 241 and 243. Both
report $(-2,0,-1,1,0)$. In one case the first probe 214 identifies
the state. In the other, the policy asks for 311 as well. The
[earlier comparison](routed-replay.md) explains why these
starting states matter to another learner.

These diagnostics are a post hoc experiment. The original
hypothesis that the teaching set suffices failed. The six
requirements and the program were computed from the learner,
using full access to its compiled graph during design.
The reset oracle, action costs and optimization criterion were
supplied. No advantage over general autonomous experiment design
is established.

For background see [Moore on experiments with finite machines](https://www.cs.cmu.edu/~cdm/resources/Moore1956-gedanken-experiments.pdf)
and [Türker, Hierons and Jourdan on minimizing characterizing sets](https://doi.org/10.1016/j.scico.2021.102645).
The distinct task types here limit the alphabet of all possible
experiments. The separate minimax count charges trials on the
realized branch of a diagnostic tree.
