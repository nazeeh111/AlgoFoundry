# Can dispersion alone teach the transferable transition?

Exploratory falsification following the charge fits
[8648bb4](https://github.com/nazeeh111/AlgoFoundry/tree/8648bb4804098517771f9643c18083a27ce68a1f).
We know that reversing the two earlier source labels recovers a bad
selector but a useful transition. On the two selected five-junction
examples *either polarity* leaves the same two possible transition
fields. So the old supervision might contain much more information than
learning the new algorithm needs. The input family itself is engineered
and was studied earlier. This is a planned ablation on familiar inputs.

Take the existing 4,608 programs. For each skeleton and number of long
links, compare **all unordered pairs of distinct masks** with that
number. Ignore optima and required moves, including during grouping
and pair selection. Calculate the number of pairs the final binary
output distinguishes. Give each pair equal weight. Primary score is
the total across the previously specified shapes on one to five
junctions. Also report each shape and all prefixes by size. The
criterion uses neither the source bit values nor their equality. It
rewards an ability to perceive that moving a link can matter. An
irrelevant parity cue might score just as well or better.

Report which of the 24 transitions can distinguish any pair, which are
consistent with a different output on the first distinguishable pair
(by junction count, chain before fork, then number of long links, then
mask IDs), and which achieve the maximum score. Do not choose a
criterion by target correctness. Compare every resulting projection
with the complete charge certificate. Optimize **log probability mass
on the score maximizers** with the same 26-logit architecture and five
seeds, no tie repair, 96 Adam steps at 0.12, and evaluate the frozen
transition after one three-site cost observation. Report the discrete
maximizers and the actual fitted parameters even if they diverge.
Also measure whether this objective learns the earlier selector's
answers. Distinguish representation transfer, output accuracy,
engineered invariances, oracle labels and total enumeration cost.

This ablation will not change which checkpoint is released as the
primary charge model, the earlier predictive test or its held-out seed.
