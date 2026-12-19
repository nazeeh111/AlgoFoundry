# Secondary experiment on global guarantees

This extension was designed after examining the development traces and
the first 64 bond-mask results of the locked experiment. In particular,
late experience lost some early exact solutions. It does not change the
primary actor, preregistered contrasts, or any primary score. None of the
following threshold checks has yet been run at the time of this commit.

## Hypothesis

A policy trained on scalar filters can learn a priority ordering that is
safe on every finite forest of square conflicts, regardless of the number
of actions. Additional experience can break this property. A policy
failing the property can be repaired with terminal feedback on automatically
constructed counterexamples. This is a stronger requirement than high mean
performance. The property itself is not new as a task. Always choosing a
leaf when present is an elementary exact baseline on trees.

## Test and intervention

For all five seeds, certify all four progressive snapshots and the four
feedback controls. Use full-frontier, deterministic priorities with arbitrary
tie breaking. Test against all finite trees of maximum degree four using
a fixed point on 32 boundary states. Export checkable lower bounds or a
specific failing tree. Independently enumerate small labeled trees and
compare to explicit independent-set enumeration on decisive examples.
Report the number passing at every phase, including controls. No checkpoint
selection. The trivial constant and minimum-degree priorities serve as
negative and positive controls. A separate ranking prefers high aggregate
neighbor degree at fixed minimum degree.

At a failing final snapshot, derive a smallest failing tree with deterministic
tie-breaking, evaluate the cost of committing to each action with optimal
completion, and optimize a listwise loss over the collected failures.
This update is allowed to see the failure. It is adaptation, not zero-shot
transfer. Cap at 24 counterexamples, eight full-batch Adam updates per
counterexample, learning rate 0.004 and softmax inverse temperature 3.
Run the same loop with within-example shuffled target costs and equal
iteration limits. Record every checkpoint and intervention. If the safety
test succeeds, stop that branch. If the initial snapshot is safe, do not
update it. Hold out cyclic graphs and all original scores from repair.
Evaluate any repaired actors on the original grid masks descriptively.
No inference from that second pass is confirmatory.

Each generated tree must yield both a concrete matrix and, within the
supported input limit, a one-dimensional filter by the encoding theorem.
Verify the cost of forcing the losing action by a different interpreter.
Check that the exported weights certify the stated table using the full
65,536-pattern floating-point audit. No guarantee extends to unbounded
degrees, arbitrary circuit languages, a truncated shortlist or stochastic
sampling.
