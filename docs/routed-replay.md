# Four bits beyond the weights

Suppose a learner sees every comparison from its history each time
it trains. Can the current weights replace that history? In this
experiment ten histories reach **identical weights**. Every pair
differs on at least one of two one-step probes applied independently
from the starting checkpoints. Four extra bits are necessary
and sufficient to reproduce the exact learner indefinitely.

[Run the model](../model/routed-replay.md) ·
[Read the proof data](../results/routed/replay-witnesses.json) ·
[Diagnose an unknown checkpoint](routed-probes.md) ·
[Original paper](../paper/routed/routed.pdf)

## A case where forgetting changes another learner

Start with the five selected features and zero weights. In one
history observe the signed task $(2,4,1)$, in the other $(2,4,3)$.
Both produce $(-2,0,-1,1,0)$. Next observe $(2,3,4)$.

| Earlier task | New weights after replay | Advice | Student failures |
|:---|:---|:---|---:|
| $(2,4,1)$ | $(-3,2,-2,1,0)$ | 20 above 1 | 0 |
| $(2,4,3)$ | $(-2,2,-1,0,-1)$ | Tie | 4 |

Advice compares the scores of projected symbols 20 and 1.
The margin is $c+e-a$ for weights $(a,b,c,d,e)$ on empty,
A, B, AB and C. The [student](routed-transfer.md) receives only
this direction or an abstention in its fit. The new margin is
one in the first history and zero in the second. On exactly
the same [58-step evolution](weighted-edge.md) the resulting
students score the correct channel at −5. They score silence at
−6 and −4 respectively. Certification rejects the second program.

This is a deliberately chosen contrast. The earlier negative
search trial is unchanged. The code exercises the original
student and reconstructs all 59 boundary samples on an integer
trajectory. All 49 possible teacher outputs are also checked
against an actual fresh fit.

## Reference process

Fix the features selected by the [three-event learner](routed.md).
The comparison set of a solvable signed task is the set of distinct
five-component winner-minus-rival differences. Beginning at $w=0$,
on each arrival union the new differences into the retained set $S$.
While any margin is nonpositive, choose the lexicographically least
pair $(w\cdot v,v)$ over $v\in S$ and set $w\leftarrow w+v$.
Return the five integers after the fit. Do not reselect the mask.
This last convention distinguishes the process from the
[earlier stream theorem](routed-stream.md).

**Why the search is finite.** The known separator $w_* = (-6,3,-3,2,-2)$
has squared norm 62 and margin at least one on every signed comparison.
Every difference has squared norm at most four, as checked over the
complete input alphabet below. Each correction raises $w\cdot w_*$
by at least one and increases $\|w\|^2$ by at most four, since the
old margin was nonpositive. After $k$ updates across the entire stream,
$k^2\le 62(4k)$ by Cauchy–Schwarz. Thus $k\le 248$, below the
256-update cap even if all corrections occur on one arrival.

**All possible inputs.** The compiler generates tasks with magnitudes
1 through 5. A separate verifier considers the 27 signed partial sums.
The only equalities that matter lie on 30 planes meeting the strictly
positive region, with 82 positive intersection rays. The 113 equality
patterns are established [here](routed-stream.md). The nonambiguous
ones project onto exactly the same 25 comparison sets seen through
magnitude five. Signs and routing are exhaustive within each task.
Magnitudes 1 through 4 already supply all 25 individual differences,
but group them into only 13 distinct sets. Grouping changes the
sequence of updates.

**Reachability.** Use $(S,w)$ as the explicit state. Starting from
$(\varnothing,0)$, try each of the 25 inputs at every new state.
There are 710 different unions, 49 different returned vectors and
1,847 reachable pairs. All 46,175 edges are reconstructed using an
[alternate implementation](../verification/routed_replay.py).
Every edge other than a self-loop increases $|S|$. The maximum
number of updates on one edge is 33. Longest-path recursion in order
of decreasing support size gives an exact lifetime maximum of 47.
The [certificate](../results/routed/replay-witnesses.json) includes
a stream of eight tasks attaining it.

## Exact minimality

An output may be the vector itself, its preference, or the resulting
student's success. The initial output is available, as is the
output after each arrival. Distinct states are necessary precisely
when a continuation, possibly empty, gives different output streams.

Start by grouping reachable states with equal output. Refine a group
when any one task leads to different groups. After round $k$, states
in the same group agree on all continuations of length at most $k$,
by induction. When no further split is possible, the next group is a
well-defined function of the old group and the new input. Thus groups
are sufficient. States in different groups have a distinguishing
continuation and cannot be merged by any deterministic emulator.

| Required output | Now | One more task | Two | Three | Minimum bits |
|:---|---:|---:|---:|---:|---:|
| Exact weights | 49 | 101 | 114 | 117 | 7 |
| Advice with abstention | 3 | 24 | 25 | 25 | 5 |
| Correct student recovered | 2 | 14 | 15 | 15 | 4 |

To check the result independently, the verifier first proves that
every raw transition commutes with the proposed group mapping.
It then begins with all equal-output pairs of compact states.
Remove a pair if any task takes it to a pair already distinguished.
All unequal pairs disappear. This certifies minimality without
trusting the compiler's partition search.

**Four bits when the weights are already stored.** Group the 117
compact states by their reported weight. The largest group has
ten members. An index within the group suffices for reconstruction.
For necessity take $w=(-3,2,-1,0,-3)$. The ten short prefixes in
the certificate all lead to $w$. Starting independently at each
prefix, append either $(3,1,1)$ or $(2,4,1)$. The ordered pairs
of resulting weight vectors are all distinct. Two histories assigned
the same private memory would have to respond identically to both
probes. Hence at least ten memory values are required. Three bits
give only eight values. The proof even permits prior knowledge of
the stream length, since shorter prefixes can be padded to three
tasks by repeating the last task, a self-loop.

This is a statement about persistent information per stream. It
allows a shared immutable transition table, transient computation
and no auxiliary history service. The seven-bit representation
encodes both the weights and their hidden distinctions together.
The four-bit result instead keeps the five literal weights and
adds an index. It concerns the given replay outputs. A different
successful solver can use the preexisting universal rule.

## Timing control

Each method sees the same sequence and must return the same five
integers after every step. The direct implementation stores a
bitset for the accumulated differences plus weights and scans the
active margins. The cached control uses the same state and a
precomputed list of prioritized mistakes at all 332 visited weight
vectors, including intermediate iterates. The compiled program
indexes its transition table. The columns below give median process
microseconds per arrival across nine batches with rotating order.
Prepared inputs are already classified. Raw inputs start from
integer triples and use the same set-based classification for all
methods. Preparation is excluded.

| Workload | Inputs | Direct, prepared | Cache, prepared | Compiled, prepared | Direct, raw | Cache, raw | Compiled, raw |
|---|---:|---:|---:|---:|---:|---:|---:|
| Longest update path, 48 streams | 384 | 49.096 | 2.333 | 0.284 | 144.307 | 91.706 | 90.932 |
| One stream with repetition | 384 | 8.281 | 0.745 | 0.266 | 91.135 | 86.815 | 92.383 |
| Two separating probes, 100 streams | 340 | 51.003 | 2.991 | 0.374 | 144.635 | 100.747 | 87.626 |

The compiled step is inexpensive, but classification dominates
the raw comparison. On the long stream the cached control is faster
overall. The original compiler cost 0.29 user seconds including
training every reachable update, excluding system time. Building
the priority lists from the saved fits took 43.505 process milliseconds.
These single-machine readings do not establish a portable speedup.
The [workload and samples](../results/routed/replay-cost.json) use
a shared Arm CPU. Repeated structures are intentional.

```sh
sh tools/check-routed-replay.sh
python3 -IBu bench/replay_cost.py
python3 -IBu bench/replay_cost.py --measure
```

The last command prints fresh timings without replacing the record.

## Prior work and scope

The finite-state reduction is a classical technique from
[Moore's experiments on sequential machines](https://www.cs.cmu.edu/~cdm/resources/Moore1956-gedanken-experiments.pdf).
Continual learning has important memory lower bounds for
[general task retention](https://arxiv.org/abs/2204.10830) and for
[optimal continual learners](https://proceedings.mlr.press/v119/knoblauch20a.html).
The quantity here is different. We measure the state needed to
reproduce the future behavior of one specified training algorithm
exactly. The proofs use an exposed finite abstraction. They provide
neither a blind benchmark win nor a lower bound for arbitrary
ways of solving signed signal tasks.
