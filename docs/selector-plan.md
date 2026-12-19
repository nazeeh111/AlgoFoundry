# Can a learner discover which experiment to run?

This study follows the growth experiment. It uses a new one-bit
supervision problem. A teacher may ask whether **any** first choice
of a frozen student could lose a saving on a proposed filter.
Can it learn from a few such answers to identify a decisive experiment
for the student on new topologies, even when all student votes tie?

This is a controlled teaching problem. The designer knows an efficient
tree recurrence and has already found the universal solution in the
earlier growth study. A pilot on four hand-analyzed star patterns
suggested a sufficient subset of three. These examples, the grammar,
the new test construction and the theoretical prediction were designed
together. We register them before training the new weights, generating
the new pools or evaluating the fitted models. This is not a blind
test of the researchers' ability to guess the answer.

## Inputs and budget

The student starts from the [225 source results](../results/growth/source.json),
with 822 candidate settings and initial selection 1338. A teacher can
see the unlabeled conflict graph, the student's possible first actions,
and the earlier [learned boundary observation](../model/boundary.json).
It may not see forced values or results of testing other candidates.
After selection the student receives all conditional optima of **one**
matrix. It refits in the frozen priority order. Success means its
selected program now has the universal guarantee on subquartic cactus
graphs. The teacher and student are separate. If allowed simply to
transmit the earlier certified solution, the teacher could do so with
zero queries. This study tests acquisition of new information under
the stated interface, with no claim that coaching costs less than
sharing the known answer.

Every candidate in a pool has the same number of first-move choices.
Time proposal scoring and label generation separately. Candidates are
presented in randomly permuted order. Resolve query ties uniformly,
reporting the exact mean over these ties. Evaluate the other options
offline only for auditing and counterfactual comparisons. No training
on these evaluations. Separately evaluate whether the learned messages
predict individual hazards on ordinary trees, where no boundary feature
is present.

## Program and training

Remove the vertices marked by the earlier observation, leaving a tree
or forest. A vertex touching a removed one is a boundary input. Send one
bit in each direction on each remaining edge. A boundary input sends
a constant. Other vertices combine incoming bits except the recipient
with any associative commutative Boolean binary operation, followed
by a unary truth table. A singleton folds to itself. Empty input uses
the identity, or zero for the two constant operations without one.
Predict danger for any proposed degree-two move from its two incoming
bits, by one of eight symmetric truth tables. Use an independent constant
for removed proposals. A query is useful if at least one proposal is
predicted dangerous. The operation, unary table, boundary constant,
three count outcomes and removed outcome are learned. There are 768
settings. The language supplies an undirected tree traversal and a global
OR over proposals, with no instruction for parity, independent sets,
matching, link length, arm shape or optimal substructure.

Each training filter is the scalar lift of a three-spoke star with an
end cycle of length seven at each tip. Use j spokes of length five
and 3−j of length six, in order j = 1,2,3. Obtain a single binary
answer per filter from an exact independent-set calculation. The new
learner sees no individual action labels. The pilot identified these
examples by trying all subsets of j = 0,1,2,3 using the analytical
star outcomes. Report that subset search and count all perfect programs.
Do not claim minimality outside this pilot pool.

Learn 20 real logits in seven categorical groups of widths 2,6,4,2,2,2,2.
Minimize the negative log probability assigned to settings matching
**all** answers so far under the product of the seven softmaxes.
Use exact finite marginalization and full-batch Adam with learning rate
0.12, coefficients 0.9 and 0.999, epsilon 1e−8, and 96 steps per
example without resetting moments. Initialize from NumPy default_rng
normal with standard deviation 0.02, seeds 101,211,307,401,503.
Decode the independent maximum of each group without projection or
repair. Release seed 101 regardless of fit. Compare each earlier
checkpoint, an equal-update repeat of the first lesson, a label control
with the positive answer moved to j = 2, and a discrete perfect-fit
search. If the optimizer fails, retain failures and separate claims
about the language from claims about learning. Freeze all checkpoints
and the test generator publicly before generating outcomes.

## Test families and anticipated falsification

A pool contains four equal-size matrices from the cactus lift. Take
a tree of degree-three junctions, with missing branches filled in by
links to new terminal junctions carrying odd cycles. Replace each
junction link by a path. Link lengths are at least five and terminal
cycle lengths at least 19. Hold the entire multiset of lengths and
the unweighted topology constant within each pool. Hold the number of
terminal cycles fixed as well. No training star has two internal
junctions. There are three new families.

1. A chain of 11 to 13 internal junctions.
2. A fork, with a center and three arms of 4 or 5 junctions each.
3. Two adjacent branch points each with two arms of 3 or 4 junctions.

In each family generate eight structured pools. All internal links
are odd. Leave designated internal vertices with only odd links.
At every other internal vertex use one even terminal link. For a
chain, arrange the designated vertices in two separated internal runs
with lengths 3 and 3 in one option, 2 and 4 in the other three. For a
fork designate the center and consecutive arm prefixes of lengths
1,1,3 in one option and 1,2,2 otherwise. For the double fork, designate
both branch points. Use prefixes 1,1 on one end and 2,2 on the other
in one option, and 1,2 on both ends otherwise. Permute symmetric arms
and physical lengths. These arrangements are expected to disagree in
whether the designated subgraph has a perfect matching. We predict
exactly one decisive option, despite identical vote statistics. A
separate mathematical analysis must justify this prediction.

Generate a further eight unconditioned pools per family by randomly
permuting lengths over internal and terminal links, with no guarantee
of a useful option. Include both impossible and trivial pools. Never
discard them. Compare the average success probability on the structured
pools first, on unconditioned pools separately. Report oracle ceilings.
Do not treat permutations of one topology as independent evidence
for a population of unknown tasks.

Controls include uniform choice, largest first, vote disagreement, a
vote profile that removes duplicates, a structural count of junctions
with only odd links, and an analytical contraction and matching
algorithm. Strong classical graph analysis is expected to match the
best possible outcome. For any bound against committee policies state
exactly what information they may use. None of these comparisons
measure frontier language-model agents. Finally generate 128 fresh
ordinary degree-at-most-four trees with 32 to 159 vertices and at
least one degree-two vertex. Test all degree-two moves individually
against an independent optimizer. Report both errors and total moves.
No label for a separate move was provided to the teacher in training.

The decisive evidence would be accurate prediction with the learned
weights alone on the new trees, and selection under identical votes,
with a proof covering every perfect fit. A positive result would
still concern a narrow, explicitly programmable hypothesis class and
a precomputed structural observation. The tree dynamic program is
classical. Prioritize possible novelty in the information and transfer
statements and check their limits independently.
