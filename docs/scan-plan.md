# Can a learned measurement rule be inverted to build a difficult example?

This is a follow-up to the [graph test](hosts.md) and [weight intervention](laws.md).
Both earlier studies and their test sets are public. This study has a new
training domain, learner and target. It cannot change those earlier results.

## Hypothesis before training

A learner may acquire a compact change of representation from responses
on small counting problems. Running its local update backwards may give a
constructive search algorithm for hard graph tests. Training must see
neither graphs nor a formula for the change of basis. The researcher
knows that repeated summation is a candidate solution and that adjoining
a finite difference can raise an order of cancellation. This prior
influenced the grammar. The bridge to graphs and proof below are analytic
hypotheses, independent of learning. The comparison must include this
analytic candidate.

## Source experience

A record is a box containing a small nonnegative number of objects.
Given two collections, the teacher asks about forming an unordered subset
of a prescribed size inside one of the boxes. It tries increasing sizes
from zero until the total numbers of choices differ. It returns only the
first such size. Count the actual subset experiments and enumerate the
choices directly. The input is a signed vector of box frequencies, one
bin per possible occupancy starting at zero. Supply no moments, transform
entries, transition labels, degree threshold or output amplitude.

Learn a recurrent scan. At one site it sees a scalar state h, the next
entry x and the additional features |h|, |x|, |h+x|, |h-x| and the
indicator h=x. Its seven integer coefficients take values minus one,
zero or one. Try both directions. Begin a pass with zero. Emit the state
at each position. If the final state is nonzero, predict the index of that
pass beginning at zero. Otherwise discard the final position in scan
order and process the shorter array of emitted values in the same
direction. An empty array means no distinction. All 4,374 assignments
initially have equal mass. Update weights on the programs by the exact
likelihood of the observed integer result, without retaining a training
record at deployment. Export surviving transitions and one deterministic
choice by number of nonzero terms, then lexicographic order. Report any
ties and determine whether surviving transitions are equivalent.
This is a finite discrete posterior and recurrent integer model.

First use input pairs with one box per side. Then permit two to four
boxes per side with identical total box counts. Bin occupancies are
bounded by four throughout training. Identical signed vectors count once.
Select a new input from the current phase by maximum pair disagreement
under the remaining weights. Stop a phase when all surviving hypotheses
agree on its entire pool. Save all posteriors and the transferred
transition. Include fresh learning on phase two alone, replay of phase
one only, and fixed-order and shuffled feedback controls. Compare with a
simple way to select a large query first. Charge hypothesis evaluation
inside the selector separately. Report success of the chosen transition
and the range over surviving alternatives. A gain over all compatible
earlier programs is not expected. If the initial simple choice already
works, record it.

## Inversion and graph application

Represent a module by two nonnegative frequency arrays with equal total
g on bins 0 through r. A middle vertex of type j has j neighbors from
one group of r incoming relay vertices and r−j from another. For the
first module use only the first group. Its r outgoing neighbors are
all in the relay group specified by the array it belongs to. Keep
the incidence balanced within each type and sign. This needs r to
divide j times each multiplicity. At the end vary the assignment to a
pair of cap vertices from aligned groups to one exchanged member per
group. Require simple connected bipartite hosts, equal degree sequences
and no colors. A family may use more than degree three. The earlier
subcubic theorem remains separate.

A conjectured bridge is that the first differing subset size k controls
the least arity of a successful experiment in a repeated chain.
At the entrance of the first module a path signal costs one edge.
If the incoming signal costs t, the next should cost kt+2, as all
lower powers cancel in the two outputs. Doubling the last signal at
the cap should expose it. Check this including mixed choices of the
host on different edges, the maximum degree of distinguishing patterns,
and the possibility of an earlier tree using unequal branches.

Solve the inverse problem by fixing a latent array after k zero
readouts. At a pass boundary insert the missing zero and solve each
local recurrence for its input. This inverse must be derived from the
deployed coefficients. Reject noninvertible or ambiguous local updates
unless an explicit search rule and budget are declared. Compare the
result against direct count experiments and the known finite difference
solution. Clear common factors and take the smallest scale allowed by
balanced wiring. Search short latent arrays to reduce the number of
vertices per module, 2g+2r. A single impulse at r=k gives the analytic
binomial control with 2^k+2k vertices. The case k=2 with the two
histograms {0,2} and {1,1} is already known in this study design. A
degree-four host with eight vertices per repeated module is therefore
a supplied control, not a discovery by the learner.

We will freeze weights and test generation in another public revision
before measuring transfer on unseen occupancies and designing the final
graph panel. Include strong frozen analytic rules, an untrained
transition, earlier checkpoints, direct search and adaptive search with
the same final validation budget. Distinguish transfer of the learned
transformation from an improvement obtained by searching latent
coefficients. Verify the strongest new examples by an independent
implementation, explicit graphs, rank or layer certificates and direct
counts. Compare with prior work on equal power sums and bounded-degree
tree homomorphisms. Do not claim priority or that any of the theoretical
bridge was learned. If the generator only reproduces a known algorithm,
report that outcome and investigate the actual effect of training.
