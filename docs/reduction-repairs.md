# When one correction has to be used twice

A counterfactual analysis after the [registered study](reduction-results.md).

In [the first sparse array](../demo/sensors/) the first fit recommends
sensor 7 at the second probe. The signed contributions on a clear
pool are $20,-40,20$. They cancel. The search mistakes the silence for
a hit and ends with the fallback directory of 17,179,802,769 entries.
Replacing that one probe with sensor 17 gives a clear reading, but **the
search still fails**. At probe six it makes the same mistake on another
two-axis pool. Reusing the sensor for both questions reaches the exact
8,589,934,592-entry optimum.

[All interventions](../results/reduction/repairs.json) ·
[Exhaustive check](../verification/reduction_repair.py) ·
[Open the offline experiment](../demo/sensors/index.html)

## What is the minimum number of repairs?

A pool is a set of axes. It is clear if it contains no marked axis.
An active sensor reports a nonzero change on every clear pool of its
specified size. Every sensor reports zero when a mark is present.
The search reads any zero as a hit. The only possible mistake is
a false hit on a clear pool.

Consider the execution that always answers these intersection
questions correctly. For a deterministic sensor policy that depends
only on pool size and the public instance, mark the **clear probes
on that execution** on which its chosen sensor would give zero.
They need not have been reached in the original faulty run.

**Claim.** The minimum number of single-probe replacements allowing
success is the number of these marked visits. The minimum number
of replacements of rules for a whole pool size is the number of
different sizes among those visits. This assumes the same bisection
controller, without retries, and at least one responsive sensor at
each size in question.

To see necessity, consider a first wrong answer on the correct path.
A false hit at the start of a pool makes the controller search for one
marked index inside an entirely clear pool. A false hit on a left half
does the same inside that half. From this moment it will select an
unmarked index. No subsequent answer can remove that choice. Since it
returns exactly the prescribed number of marks, verification must
fail. A hit on a truly marked pool cannot be changed by switching
sensors. Thus every successful run follows the same intersection
decisions. Replacing just the defective choices on this path by active
sensors suffices. So does replacing one rule for each affected size.

This also gives an exact probability for a control that independently
chooses a uniform sensor once per size. If $g_j$ of the six sensors
respond at size $j$, multiply $g_j/6$ over **distinct** sizes that
have at least one clear probe on the correct path. Repeated visits do
not incur new independent probabilities.

## All recorded arrays

We tried 14,336 subsets of size replacements across seven methods
and 128 arrays, including changes that lead off the correct path.
Every predicted successful subset was sufficient, and no other
subset succeeded. The counts below concern the 64 sparse arrays.
The last two columns include the initially successful cases.

| Rule | Visits to change | Size rules to change | Solved with at most one visit changed | Solved with at most one size changed |
|---|---:|---:|---:|---:|
| Initial | 297 | 138 | 9 | 13 |
| First fit | 276 | 131 | 10 | 18 |
| Retrieved ratios | 289 | 137 | 6 | 16 |
| Neural | 261 | 115 | 16 | 29 |
| Rounded neural | 213 | 91 | 27 | 36 |
| Shifted coefficients | 300 | 140 | 7 | 12 |
| Learned | 0 | 0 | 64 | 64 |

The sparse cases contain 350 clear visits at 174 distinct within-task
sizes. One instance needs no informative clear measurement at all.
With a fresh uniform choice per size the expected number of exact
solutions across all 64 is $1237/648$, about 1.91. The single
registered shuffle solved three. All seven policies above need no
repairs on the diffuse cases. The policies are frozen and no observed
case is used to update them here.

This minimum is a diagnostic with full knowledge of the hidden set.
Finding a repair without that knowledge is a separate search problem.
The counters concern the action taken within
one search, not the number of new parameters needed for a whole family.

```sh
python3 -IB verification/reduction_repair.py
```
