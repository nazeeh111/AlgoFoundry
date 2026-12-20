# Prospective follow-up on the cost of joint restrictions

This extension follows the 39-page manuscript, its two-answer training
study and the first mesh panel. On 568 meshes the easiest ordering already
gives the optimum. Consequently a single optimal program can be weak
evidence of learning. We will ask a different question. If a user forbids
several opportunities to reuse sums at once, can the algorithm predict
the new optimum without compiling every alternative?

This file records the analytical motivation and test design before fitting
or scoring the new model. It is informed by prior results. We know the
mathematical solution. A favorable result here would not demonstrate that
an unaided model discovered the reduction.

## Supervision and hypothesis

Use a finite simple forest F. For each vertex the requested row is the
sum of its own input and those of its neighbors. Disabling an edge
forbids sharing its two-input sum between the two endpoint rows. It does
not change the requested outputs. Under binary addition with independent
inputs, maximal savings are the matching number of the forest of allowed
edges. This follows by the same expansion argument as on mesh trees.
We can therefore measure regret and construct independent labels.

We conjecture that **two bits about whole filters followed by one scalar
cost from a three-site chain** can determine exact costs under arbitrary
joint restrictions at every size, in a specific compositional language.
The source labels concerned unsafe individual choices, combined by an
unknown operation. Here only the learned transition is reused. No earlier
answer, vote or test record may be consulted by the target predictor.
In particular the second task asks for an integer and does not receive
individual danger bits. Earlier source checkpoints may already suffice.
The previous negative XOR control could transfer equally well if its
internal states are correct.

Material analytical pilot. On a rooted tree let q be 1 at leaves and
the negation of OR on child messages. A node can gain one matched edge
by joining a child exactly when at least one child is available. Charging
1−q at every node therefore counts a maximum matching. This is the
classical tree recursion up to state renaming. It appears in the prior
trained code for a different reason. The count on the endpoint-rooted
three-vertex path is one, with state multiplicities one and two. It
fixes both binary charges if the transition is correct. An alternative
transition using XOR in place of OR agrees on all endpoint-rooted paths
but can fail on the first fork. This rules out forcing correctness by
such paths alone in the unrestricted class, even with unlimited data.

## Language and comparison

Each node reduces the bits from its children by one of the six
commutative associative Boolean operations from the source study and
applies one of the four unary maps. Use the same identity convention as
the source. The node emits a binary charge depending on the outgoing
state. Sum the charges, including roots and isolated vertices. There are
96 discrete settings and 14 categorical logits. The reference rooted
recursion, which charge to use, matching labels on individual edges, and
the size of the optimum are unavailable to inference. We supply the
postorder reduction, one-bit width, sum of charges and forest encoding.
The target label is one exact integer giving the total savings on one
chosen tree. No matching or intermediate state is shown.

1. Enumerate unlabeled rooted trees through order nine. Include the
   size-one tree. Offer three pools, endpoint-rooted paths only,
   all rootings of paths, and unrestricted branching. The learner
   chooses a tree maximizing the number of pairs of still possible
   programs predicting different counts, breaking ties by size then
   canonical parenthesis string. Stop after exhausting informative
   questions or nine queries. Obtain labels only on selected trees by
   exhaustive matching enumeration. Do not prefilter candidates using
   overshoot, invariance or other correctness knowledge.
2. Compare a hard transfer of the two decoded transition fields of
   the released 26-logit model with a uniform search over all settings,
   as well as the earlier source checkpoints for both lesson orders,
   misplaced feedback, the XOR control, and all 24 fixed transitions.
   Keep the four charge settings equiprobable initially. For an
   incorrect prior the answer may be inconsistent. Log failure, never
   discard the prior and silently retrain. Include a shuffled label
   or deliberately incorrect count on the three-site path as a
   falsification. Report both pure identification and gradient fitting.
3. Use seeds 101, 211, 307, 401, 503. Initialize trainable logits by
   independent Gaussian noise with standard deviation 0.02. Optimize
   negative log mass of jointly consistent programs by 96 Adam steps
   per observed count with learning rate 0.12, betas 0.9, 0.999 and
   epsilon 1e−8. Fix transferred transition choices. Decode by the first
   maximum per field. Score predictions as emitted, without projection
   to a valid algorithm. Report the entire query path and all weight
   updates or their reproducible histories.
4. Compare at one new label, report later labels and charge total
   candidate work separately. Give scratch the very same path
   observation as another control. Also calculate the strongest
   single labeled tree through order nine, and minimum teaching cost
   on the finite pool if several are needed. This last comparator
   can use all labels and is an oracle. A hand-coded matching program
   requires no supervision and must be included. Do not claim a
   reduction in total compute from fewer new labels.
5. Separate semantic equivalence from predictive error. Compute which
   settings are correct on *all* finite rooted forests by closing the
   finite set of pairs of reachable hidden bits and the child folds
   under composition. Return an explicit rooted counterexample when
   a local charge differs. Check minimal examples by direct enumeration.
   In particular report the number of distinct valid transitions, and
   how many are forced by each stage of source learning.

## Independent verification, shifts and practical cost

Use a separate implementation to verify group codes, total charges,
correctness on all small shapes and behavior of the trained checkpoints.
After freezing the new training outputs, use the resulting full Git
revision to seed random tests. Challenge the learned algorithms with
new trees outside the nine-node search, including long paths, branching
trees, high arity and random labeled trees. The generators are known.
These are unseen instances within the same forest theorem, not unseen
scientific disciplines. Test root and ordering changes. Reuse the earlier
mesh trees explicitly for a retrospective diagnostic. Test individual
and simultaneous restrictions. Check all single and double deletions
on these meshes, including cases where neither deletion alone costs
anything but the pair does. Compare against a separate solver. Include
examples with actual optimal addition circuits and lower bounds.

We will attempt a specialized compiler. If the learned transition along
a chain of affected ancestors is either constant or a flip, a change
should propagate only to the first insensitive step. The signed change
in the total charge should alternate and cancel on even-length runs.
We will try to combine such runs with lowest common ancestors of the
affected sites. This shortcut is **human designed** in response to
the learned program. Report construction and query time, working
storage, throughput against full scans and a direct incremental update,
and failures on short or dense workloads. Measure CPU separately from
elapsed time. Use independently checked results for each timed query.
Retain negative outcomes and distinguish program learning, compilation,
asymptotic analysis and end-to-end cost. The primary frozen study,
the 39-page manuscript and its own conclusions stay unchanged.
