# Learning a simultaneous effect from ordinary measurements

## Origin and status

We observed 14,959 individually harmless pairs that jointly lost a
saving in 530,148 previously tested pairs. This led us to ask whether
all interaction orders can be learned without observing interactions.
This is an extension after the [earlier study](edits.md). Its lake
counts and classical target are known. They are regression tests only.
The conjectures, architecture and ablations below were developed by
analysis before running this new synthesis experiment. A result here
cannot change the outcome of the locked AF3 trial.

## Claim to try to break

Let F be an isomorphism-invariant real statistic, additive over
components. For a set D of marked edges, predict the alternating sum of
F after deleting each subset of D, including the empty subset, with
coefficient minus one to the power of the number deleted. When D is
empty the target is F itself. The gluing matrix has these marked
answers as entries on pairs of rooted, edge-marked trees joined by
identifying their roots. Dimension refers to its rank over the reals.

We hypothesize that five ordinary values suffice in dimension at most
three. Use one vertex, paths on two to four vertices, and the four-site
star. No marked answers are provided. Test necessity as well as
sufficiency, including the case when the third dimension disappears.
We expect the full rank to exceed the ordinary rank by at most two.
We suspect that the additional assumptions can be expressed through
a constant observable and the bilinear form on rooted trees.

The analytical lead is a representation built from a root unit, a
formal increment of detached cost and an automatically added independent
context. Fit a commutative bilinear composition, ordinary parent map
and output weights from scalar queries. A marked parent should be
learnable from the ordinary map and the semantics of deletion with
no extra labels. Try to characterize what invariants are possible.
The classical bivariate subtree polynomial is a plausible description.
Neither the proposed rank constraint nor this method of transferring
edge semantics was invented by the trained network.

For matching savings we conjecture that the answer for any nonempty D
in one tree is zero unless each vertex in the minimal connecting subtree
has no available external neighbor. In the remaining case the answer
should be the sign given by the parity of the number of subtree
vertices. If the marks span components the answer should vanish.
Investigate whether this gives a simple application beyond individual
queries. Count the two kinds of nonadditive pairs for every edge in
linear time and compute products of the matrix of distinct-edge
interactions with arbitrary weights. A full matrix has quadratic size.

## Implementation constraints

* Derive parameters from actual evaluations. An oracle based on the
  previously transferred counter supplies unmarked matching totals.
  Do not pass its formula, states or tables to the synthesis learner.
  Store every observation, fit and disagreement. Run inference from
  exported weights without an oracle, stored instances or graph names.
* Make one training routine work across statistics. Learn the basis
  from gluing residuals and solve for its maps using exact arithmetic.
  Compare keeping the fitted ordinary weights with redoing synthesis,
  and directly fitting the new edge operator using single-edge labels.
  Also test an ordinary-only fit with no detached context, freezing
  the ordinary map on marked edges, and swapping learned parameters.
  Charge preparatory samples as well as downstream samples. Include a
  hand-written mathematical baseline and the same five observations
  with the rank assumption relaxed. Extra samples in an ablation
  must be reported separately.
* Include a strong classical matrix reconstruction using rooted path
  probes and direct polarized products. Use distinct scalar queries
  up to unrooted isomorphism as the main discovery cost. Report exact
  labels and CPU time. A direct formula with no observations is a
  legitimate competitor for a known statistic. Do not equate data
  efficiency with superiority over a specialized algorithm.
* Use ordinary matching savings, expected matching savings under
  independent edge retention with probability 2/3, and the expected
  number of connected unordered vertex pairs under retention with
  probability 3/4. Check these by different combinatorial methods.
  Include at least one blinded mixture of subtree coefficients with
  rational weights. The sum of pairwise distances is a negative
  control expected to need an additional dimension. Try to repair a
  failed rank hypothesis by eliciting a witness and adding a state.
  These tasks were selected by analysis. They are not unseen to the
  designer. Withhold every larger tree and every marked label from
  the five-observation fit.

## Evaluation and falsification

Freeze the implementation and fit outputs before drawing new large
cases. Publish the seed rule and denominators with that freeze. Preserve
every exception or mismatch. Compare integer or rational values, not
floating point tolerances. Include exhaustive small trees with all
markings, random permutations, rerootings and disconnected components.
For the matching task use independent subset enumeration or minimum
covers. For the real lake regression compare the complete earlier
table, including ordinary pairs. Test signed, nonuniform row weights.
For large cases include paths, high degree and irregular branching.
Compare work, storage, setup and practical performance with an exact
per-pair implementation and a direct strong aggregate baseline. Keep
the costs of building the labels separate from executing an algorithm.

The central claim is exact learnability conditional on a rank constraint.
To refute a broader claim, actively look for two simple natural
statistics with identical data and different later predictions. Distinguish
what the chosen architecture enforces from what it identifies from
observations. Even a complete positive result in this test would not
establish improved general ingenuity relative to foundation models.
