# Planning audits from a prediction

Which five tests would the researcher choose **without looking at the
answers**? In this replay only the original [1,683 observations](../results/influence/starting.json)
and prefix features enter planning. Each batch of proposed paths is
saved before it is priced. The procedure was developed after seeing this
historical cohort, including several retrospective certificates. Hiding
answers from the algorithm does not make this a prospective test.

## The idea

First solve the following problem for a *predicted* assignment of the
missing labels. Find the fewest extra observations that would settle
all one-case omissions if those predictions were correct. Execute
the proposed batch. If the actual observations leave any uncertainty,
keep them and solve again. A stopping decision always uses real
outcomes. Each new batch adds a previously unobserved label.

The [implementation](../algofoundry/anticipate.py) gives every unknown
path a provisional failure. It uses no unobserved terminal prices or
failure feedback. The weight directions are the same as in the
[five-outcome result](five.md). A different predictor ranks possible
experiments within the cover search. It never acts as an observed
outcome.

### Why each provisional plan is a shortest one

Maintain linear constraints on a proposed extension of the current
log. Find a minimum cover of these constraints, initially empty.
Provisionally disclose the predicted outcomes of that cover and run
the exact optimistic optimizer. At an unresolved winning weight on a
deletion, let $v$ be the optimistic minimum. The optimum with all
predictions disclosed is at least $v$. At this weight simulate the
two attempts in the fully predicted world.

* If the simulated loss equals $v$, the weight really is an optimizer
  of the predicted world. All labels on its trajectories, including
  the omitted one, are required in any sufficient cover.
* If the simulated loss exceeds $v$, any sufficient cover must force
  at least $v+1$ at this weight. Even if it wins in the predicted
  world, its loss must be certified at that higher value. If it loses,
  its optimistic value must exceed the true minimum. For each pair
  of failures bound the product of disclosure indicators by a factor
  attaining the smaller value at the proposed cover. This gives a
  linear constraint valid for all sufficient covers and tight at the
  rejected cover.

Each round eliminates the current proposal. A finite number of
proposals exists. Upon termination the setting is fully determined
and the accumulated necessary conditions certify minimality in the
predicted world. Exact discrete cover search may be exponential.
Wrong predictions can lead to expensive repeated planning.

## Learned preference and controls

Each alternative label already has 18 estimates on the final binary
decision before the remaining real coordinate is rounded. Clamp each
estimate at zero from below, apply `log1p` and round to millionths.
[Fit a logistic model](../algofoundry/experiment_design.py) to predict
failure, including an intercept and a unit quadratic penalty on
all 19 coefficients. Start at zero, use 15 Newton steps and publish
the [integer coefficients](../model/acquisition.json) in millionths.

In the cover solver, identical contributions form a group. Prefer
a member with greater estimated failure risk. Use the same order to
resolve ties between columns with equal total contribution. Reversing
this ordering is a negative control. A fixed control uses just the
three-quarter forecast of the turned branch, without fitting. A lexical
control orders columns by training index and binary path.

| Preference | Actual extra trials | Batches | Proposed covers in nonempty batches | Distinct calculated prefixes |
|---|---:|---:|---:|---:|
| Lexical | 13 | 9 | 33 | 8,189 |
| Fixed forecast | 5 | 1 | 8 | 8,502 |
| Learned failure risk | 5 | 1 | 8 | 8,502 |
| Reversed risk | 34 | 29 | 113 | 8,502 |

Both the learned and fixed preferences found the **same five failures**,
meeting the independent lower bound. The first lexical batch had one
real success where a failure was predicted. The procedure kept asking
for additional outcomes. Reversed preferences discovered 29 successes
in 34 attempts. Good filters can be poor evidence for ruling out a
losing policy. The learned preference uses more internal prefixes than
lexical order, and its tie with the fixed rule establishes no advantage
for training.

[Every planned batch and observation](../results/design/plans) ·
[Timing measurements](../results/design/timing.json) ·
[Independent checks of the 640 fits using each resulting log](../results/design/checked)

To reproduce the study run `sh tools/check-design.sh`. The short-plan
proof and the cost of reconstructing the starting log are separate.
The [minimum entire log](minimum-log.md) answers another question
where the starting log may itself be replaced.
