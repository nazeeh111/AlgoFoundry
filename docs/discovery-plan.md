# Can the observation itself be synthesized?

This follow-up began after the paper and the published primary and teaching
results. It does not change them. The observation that made transfer
possible in the teaching experiment was supplied explicitly. Here the
learner gets no cycle, block, unique-junction or shortest-path routine.
The designer already knows the desired semantics. We deliberately supply
a more elementary expression language capable of representing them.

## Program space and fit

Use only the 225 prior scalar supports and their exact first-move savings.
Ignore all recorded features. Reconstruct the anonymous graph of reuse
opportunities from the taps. Each candidate tests a root of degree g in
{1,2,3,4}, returning zero for all other roots. Start with that root and
grow the set through adjacent vertices of the same degree. Allow zero,
one, two, four or eight simultaneous expansions, or iterate until stable.
Compare two different entries of the tuple (one, g, number of crossing
edges, number of distinct external neighbors) by less, equal or greater.
Use pairs of entries in lexicographic index order. With a constant-zero
program as well, this gives 433 syntactic programs, including duplicates.

Rank by the same four integer coefficients in −2 through 2. Maintain the
cumulative number of unsafe-maximizer mistakes for all 270,625 settings.
Prefer lower loss, then fewer rounds (the no-op precedes every probe and
convergence comes last), smaller coefficient L1 norm, earlier generator
order (rounds, degree, comparison pair, relation), then lexicographic
coefficients. Keep all perfect fits for uncertainty estimation. A
prediction is a full set of maximizing vertices. No target solver or
teaching comparisons enter the model.

## Choosing experiments

Offer the nine unlabeled scalar lifts of the three-arm obstruction U(k)
from the paper for k in 1 through 9. The pool and semantic family are
known by design. The collector computes attainable savings using exact
independent-set optimization only for queried examples. Choose the unused
task with maximum disagreement, defined as the number of unordered pairs
of currently perfect settings predicting different maximizing sets.
Break ties by the fewest choices, then ascending k. Update with all
first-move savings, retain the new winning weights and program, and exhaust
the pool. If there is no perfect candidate, report failure.

For a sensitivity check count one vote per distinct prediction profile
across the pool, limiting the effect of syntax duplicates. Compare ascending
size, descending size, repeating the smallest example, and uniform sampling
without replacement over all orders. Report both acquired examples and
number of labeled choices. Every policy pays for the initial 225
examples. Record inference work for choosing experiments separately.
An active strategy using fewer queries may still cost more overall.

## Decision and checks

Freeze the full trajectories before checking for universal transfer.
For any finite maximum radius r, U(r+1) contains indistinguishable
interior paths at the first step. Check one unsafe highest-scoring action.
A converged program restricted to degree other than two cannot resolve
U(1). On a degree-two run reaching distinct ends, the number of crossing
edges and external neighbors is (2,2). On a run returning to one junction
it is (2,1). Ignore pure cycles when testing hazards as all their vertices
are safe. Reduce the ranked outputs to the previously verified 191
inequalities. Check the reduction independently against concrete examples.
Count the first universally correct selected setting, including misses,
and the fraction of surviving settings with the guarantee. Compare the
expected first hit for uniform order by subset counting, without sampling.
Report any ambiguity that remains. Distinguish the model's result from
the post hoc certificate.

Finally test seven unseen degree-four variants with four arms, k=10 to
16. Emit complete matrix programs using the frozen expression, recomputing
its sets after every selection. Check exact coefficients and compare with
the analytical maximum of 8k+1 savings. Training has no degree-four graph,
four-arm graph or scale this large. The construction is a deliberate
structural relative. A win here means limited compositional transfer.
No gain over all acquisition orders, truly open language, or speed
advantage over the end-block solver is presumed.
