# Can a different order of counterexamples rescue the result?

**No.** On the [42 primary tasks](quiet-results.md) the value
model needs 64 proposals under every ordering. Frequency needs
either 62 or 63. The direction of that comparison is independent
of the verifier order.

This is a follow-up analysis of the same frozen instruments.
The primary score, criteria and all original outcomes remain
unchanged. We also tested the [seven-proposal controller](quiet-game.md)
developed after seeing the panel.

[Recorded paths](../results/routed/game-orders.zlib) ·
[Enumerate them](../bench/quiet_orders.py) ·
[Independent count](../verification/quiet_orders.py) ·
[Executed arrays](../results/routed/game-deploy.json)

## All possible orders

A verifier has a list of required comparisons in some order.
For each proposed program it returns the first failure in this
same list. Its order may differ across instruments. The minimum
and maximum below sum the separate extrema on each of the 42.
The mean uses a uniformly random permutation per instrument,
drawn once and then reused throughout that search.

| Policy | First tries | Tasks whose cost varies | Best total | Uniform mean | Worst total |
|:---|---:|---:|---:|---:|---:|
| After three events | 13 | 11 | 91 | $581/6$ | 104 |
| After four events | 27 | 0 | 64 | 64 | 64 |
| Last block only | 27 | 1 | 65 | $131/2$ | 66 |
| Frequency | 27 | 1 | 62 | $187/3$ | 63 |
| Retrieval | 27 | 1 | 62 | $507/8$ | 64 |
| Seven, value ties | 27 | 0 | 64 | 64 | 64 |
| Seven, frequency ties | 27 | 0 | 62 | 62 | 62 |
| Seven, simplicity ties | 7 | 7 | 86 | $25237/280$ | 94 |

Each of these eight policies found an accepted program on every
branch. There are 450 full transcripts in total. Variation in a
proposal or reply need not change the number of steps.
Among the three compiled policies the choice of learned priorities
matters on this panel, even though all have the same worst-case
bound. Their comparisons were made after inspection. They cannot
replace the original prospective experiment.

**Why every branch can happen.** Each policy passes all earlier
counterexamples. In the compiled game, a repeated failure would
leave the current state unchanged, contradicting strict depth
decrease. For a given path put its failure replies first, in the
order they occurred. All later proposals pass those earlier
replies, so the fixed list reproduces the path exactly.

**How often a path happens.** At each failed step record its
reply $d$ and the set $B$ of all comparisons failed at this step.
The required condition is that $d$ comes first within $B$.
Condition on which comparison is earliest in the union of the
remaining sets. It is uniform in that union. To be possible it
must be the required first element in every set containing it.
Delete those sets and recurse on the others, whose relative
order remains uniform. This uses one shared permutation.
Choosing a fresh failure uniformly after every proposal would
in general give a different distribution.

The independent implementation encodes each condition as
precedence edges from $d$ to every other member of $B$. It
counts permutations respecting the resulting partial order,
then divides by the factorial of the number of involved
comparisons. It reconstructs the proposals from the prior
replies and checks that all distinct transcript probabilities
are positive and sum to one on each instrument.

## Executing the programs

The [deployment check](../bench/quiet_deploy.py) uses the
controller's own public interface. Against the lower-bound
certificate it fixes a real four-event instrument and a priority
order that force seven submissions. The value policy ends at
$(2,-2,2,-1,1,1)$. All 2,812 legal histories on four sites,
giving 2,752 distinct observations, return the correct location
without a silence query or disjoint-union search. The test does
this for all three tie rules, with an order chosen for each.

For each primary instrument we also construct one actual array
per distinct required comparison. The two involved sites receive
the selected causes, all remaining events have their own private
sites and unused sites are quiet. The 561 arrays include 323 with
two excess events, 184 with one and 54 with none. The original
value policy's accepted programs and the accepted programs of
each compiled policy return the correct site on all of them.
The compiled value policy also works after extending each array
to 64 events with private singleton readings.

The universal three-term rule plus its completion search tries
1,943 unions on this workload. The specialized rule tries zero.
Neither method asks any questions about silence on these
observations. Over nine alternating batches, median process time
was 19.547 microseconds per array for the universal method and
16.672 for the specialized value policy. The timing starts with
the observations, public symbol lists and calibrated rules already
in memory and includes checking the selected site. It excludes
training, synthesis and verification calls. This is a selected
workload close to the occupancy cutoff. No broad speedup is
inferred.

The new controllers also ran on all 128 frozen instruments with
the original reply orders. Value and frequency ties each used
183 total calls and the simplicity rule used 252. These counts
include refutations of infeasible specifications.

Run `sh tools/check-quiet-game.sh` with Python 3.12. To take new
timings without modifying the archived run, use
`python3 -IBu bench/quiet_deploy.py --measure`.
