# Follow-up experiment on learning a sufficient rank function

This is a new, deliberately small test following the obstruction, feature
search and cutoff analysis. The architecture designer already knows a
solution. Nothing in this experiment can rescue a negative primary result.
The question is whether a general-purpose discrete fitting rule can recover
a provably sufficient priority from exact outcomes on two restricted source
classes and retain both capabilities. This isolates what additional
feedback can do within a deliberately adequate representation.

## Information boundary

Use scalar taps obtained by the cost-preserving reduction from two families
of subcubic conflicts. Extract witnesses from the taps and compute the
best attainable savings conditional on each possible first commitment.
Use only these labels at the initial state. Fit no subsequent residuals.
Supply no identities, guard names, critical comparisons, test graphs or
target solver to the training routine. These are artificial scalar programs
with a known graph encoding. Their structure is deliberately shared with
the target. This study tests compositional transfer, not a new blind
domain or a new claim about the original actor.

1. Use paths of orders 3 through 9 and three-arm trees with arm lengths
   1 through 3, up to permutation.
2. Use chains of two cycles of lengths 3 through 6, joined by paths of
   1 through 4 edges. Include chains of three cycles with outer lengths
   3 or 4, middle length 3 through 6, distinct bridge attachments at
   distance 1 through half the middle cycle (rounded down) and connecting
   paths of lengths 1 through 3. Remove reversal duplicates. No input
   contains either a degree-four choice or both a cycle and a leaf.

## Learners

Let d denote degree, s the sum of neighboring degrees and b a binary
observation. Fit the integer linear priority on (d, s, bd, bs) with each
weight in -2 through 2. Allow nine choices of b in this fixed order. The
first is constant zero. On vertices of degree two on a simple cycle only,
consider cycle membership, odd cycle length, then indicators of zero,
one, or more than one vertex on the cycle of degree two, then the same
three tests for vertices of degree above two. All these observations
are supplied. They are the earlier vocabulary restricted to invariance
between degrees three and four in the cycle counts, excluding duplicates
and constants. Model selection does not get the theoretically sufficient
index.

The main follow-up learner minimizes the number of source tasks with
any unsafe maximizer. Update the loss of every weight vector after each
observation. Break ties by weight L1 norm, observation index and ascending
lexicographic weights in the order above. This is small finite empirical
risk minimization, separate from AF3's neural training. Save each selected
head and the full label and change history. The number of live hypotheses
is also a measure of ambiguity. Inference uses only four coefficients
and one feature choice.

As a continuous comparison, train one online ranking perceptron per
observation from zero. When the highest-scoring wrong action ties or
outranks the best safe action, add the feature difference (best safe minus
best wrong). Use 32 passes in generator order, breaking tied feature vectors
by ascending lexicographic order. Continue the first-phase weights for
32 passes on both families. Pick the head with the fewest training errors
after each phase, then L1 and the same tie rules. Do not search epochs.

## Falsification

Freeze both fits before scoring. Compare initialization, trees alone,
cycles alone from scratch, both together, matched repeated trees, the
same labels permuted within each problem for seeds 101, 211, 307, 401,
503, and removal of the selected observation at inference. Also test
the earlier AF3 release, minimum degree and degree with neighboring
sum tie-break. An actor must pass on every finite subquartic cactus
under all ties. For the sufficient observation, evaluate the complete
finite inequalities. For all other observations, give a concrete
independent-set counterexample using the closed alphabets. Record a
witness on failure.

Report a cumulative recovery only if the final head passes and both
individual source fits fail. Report the permutation and repetition
results regardless. Distinguish a sufficient fit from identification of
the correct solution by the data. Count the number of zero-error discrete
policies and the proportion universally correct. A test that merely
passes a seen instance yields no transfer claim.

Finally compile matrix programs for a distribution excluded at training.
Use a degree-four joint with two cycles of lengths 3 through 7. Attach one
leaf to a neighbor of the joint on the first cycle and a path of length
1 through 3 to the next vertex around that cycle, giving 75 cases. Report
exactness under adversarial first ties and actual full program costs using
a fixed lexicographic tie. Compute the independent-set optimum separately.
This small panel demonstrates the compiler and can be easier than the
universal certificate. It does not replace the proof test.
