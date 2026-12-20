# Can an unhelpful first program teach a useful second one?

This is a repair after the failed [dispersion study](contrast-plan.md).
It is a second test on the same designed inputs. It cannot serve as an
independent estimate of performance. The first criterion selects either
a constant zero or a constant one binary operation followed by negation.
All five fitted transitions failed the subsequent three-site measurement
as a method of learning the correct universal program. Meanwhile the
second-highest distinct score in the first scan already has the desired
transition. A useful control is to just take that level. We will not
claim that a second learner is necessary on this pool.

The new hypothesis is that a failed program can specify which tests to
run next without any source answers. For each input, use the first
trained program to count how many queried sites receive zero, one or
two incoming ones, plus the count of marked proposals. These are the
four inputs to its readout. In the second round only compare pairs
with the same histogram, skeleton and number of long links. Train a
fresh 26-logit model to maximize the probability of a program that
separates as many of the remaining pairs as possible. Retain the
identical Adam configuration, initialization seeds and number of steps
as in round one. Take its actual hidden transition to the single scalar
three-site experiment, without selecting by downstream results.

Analytic expectation. The first learned recurrent program discards
everything at a fork. It still discriminates a link between two internal
junctions from one ending at an anchor. Its histogram should therefore
determine how many of the long links are internal. At fixed numbers of
both kinds, no program with a constant operation should distinguish the
inputs. An XOR operation may transmit a parity signal, but the final
symmetric reduction may lose it. If *only* the two useful transitions
can separate even one retained pair, the second fit could have an
all-sizes interpretation. Test this with a direct proof or a counterexample.

Use exactly the earlier 753,260 candidate pairs and the same finite
program space. For each stage report the number of eligible pairs,
all transitions with a positive score, all maximizing transitions,
and actual predictions of all five runs. Compare conditioning on
the first answer alone, a random initial histogram, the explicit
internal-link count, no change to the objective with a second fit,
and selecting the second distinct score. Also continue the actual
round-one weights for 96 steps using the new objective and reset Adam
moments. Score source-task errors and applicability to the integer
target after training. Evaluate the frozen 14-logit predictors via the
already fixed all-program panel and the finite universal checker.
Include the CPU required for scans, learning and scoring. This setup
uses an engineered grammar, input family, contrast criterion and
downstream interface. Its label costs cannot be equated with total
discovery cost.

The primary criterion is whether the second round's best settings
*all* transfer in principle and whether five fresh fits do so after
one cost observation. Secondary questions include extension to larger
unseen tree shapes, whether a smaller unlabeled input set suffices,
and where the proof breaks if the readout changes. No earlier release
model or test will be replaced by this post hoc comparison.
