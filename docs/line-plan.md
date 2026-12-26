# Can a learned set of inequalities transfer to real line searches?

The first public revision containing this file fixes the study.
[Two public datasets](../examples/line/README.md), their sizes,
formats and numeric scales are known. The code has run on seven
hand-written examples, each at two step lengths. We have not run the
scored line searches or used any of the records in fitting the rules.

## Question and boundary

At a proposed step we want a strict integer cost reduction. The
[previous experiments](convex.md) supplied twelve partially computed
costs. If those same measurements are available on a different
problem, can the **weights learned on integer filters** save direct
price queries? The unknown functions need only be convex. Correctness
of each inference must hold for every admissible input. The frequency
of being able to make an inference is an empirical question.

A line has integer data $z,d$ and objective
$F(t)=\sum_i |z_i+t d_i|$. The target is $F(1)<F(0)$. At the
doubled step replace $d$ by $2d$, retaining the original reference.
No line is dropped, including zero proposals, ties and short series.
No input identifier, dataset name, dimension, raw vector, previous
outcome or terminal price is available to a rule. Every rule receives
the twelve exact observations and the threshold $K=F(0)-1$.
These observations include the symmetric mixture of the target and
its reflection. Costs of collection and scoring are separate.

## Two workloads

* **Local image smoothing.** Each of the 1,797 test images contains
  $8\times8$ integer block counts. Ignore the class. Move from
  the original image toward the median of each $3\times3$ neighborhood.
  Clamp indices at the edge, repeating boundary values. Take the
  sum of absolute pixel changes plus the sum of absolute differences
  over unordered horizontal and vertical neighboring pairs in the
  new image. Do not truncate extrapolated pixel values. The test
  concerns objective decrease. It does not assess visual quality
  or digit classification.
* **Acoustic trends.** Group the 1,503 airfoil measurements by angle,
  chord, flow velocity and suction-side displacement thickness. This
  gives 106 spectra. Sort each by frequency with original order for
  ties. Work in thousandths of a decibel. Start at the nearest integer
  mean level. Add the integer least-squares slope against centered
  rank $s_i=2i-n+1$ with zero-based indices, taking zero in a singleton.
  Use nearest-even rounding for the mean and slope. Charge the sum
  of absolute residuals. This tests a robust objective after a least
  squares move. It is not an aerodynamic prediction benchmark.

## Frozen portfolio

The primary model is [stage five with two lower and two upper
bounds](../model/screen.json), named `k2-5`. This is the smallest
tested equal-width bank that matches all the decisions of the full
envelope on the source training history. Use the five stages of
the one-, two- and three-per-side models and of the single-pair
mixture model. Include three further controls.

* The two elementary secant inequalities.
* The full analytic envelope, allowed six lower and twelve upper
  tests. This is a resource-unmatched reference ceiling for these
  bound-based rules.
* A size-matched learner with two lower and two upper tests fit on
  2,160 generic integer absolute-value problems. The
  [code](../bench/line_trial.py) draws one through eight terms,
  positions from −200 to 200 and weights from one through four.
  Each term moves by 100. Its task is to certify a strict decrease.
  Its training is separate from the 2,160 historical filter trials.

Produce all 23 predictions on every line before measuring any
endpoint directly. The only possible decisions are guaranteed decrease,
guaranteed absence of a decrease and abstention. Charge one direct
evaluation on each abstention. Score invariance is required even if
the exact fallback is more expensive than any of the rules.
Check **every** endpoint afterwards. Any false inference invalidates
the safety claim. In a separate accounting, count each attempted test,
the time to obtain the observations, the time spent on each model and
the cost of direct evaluation. A single direct evaluation can be much
cheaper than obtaining all twelve measurements. All methods run on
the same host. The method order rotates deterministically.

## Endpoints

The primary endpoint is the number of direct price requests.
For a comparison count lines on which the primary avoids a request
that the opponent makes, and the reverse. The one-sided paired sign
test uses a fair binomial tail on the non-tied lines. A comparison
requires fewer total requests and a tail below 0.05. The following
compound decisions require every component to pass.

1. An experience advantage requires beating both the synthetic learner
   and the two simple secants in each domain at the original step.
2. Accumulation requires that result and also beating stages one and
   three of the equal-width learner in both domains at the original step.
3. Transfer under extrapolation requires beating both controls in
   item 1 in each domain at the doubled step.

The study concerns these two fixed collections. Differences sharing
a writer or experimental setup may be dependent, so the tails are
descriptive under an exchangeability assumption. No cross-domain
pooling, model replacement, choice between step lengths or post hoc
subgroup can rescue a failed criterion. The earlier tests on 432
instruments are separate. Their outcomes cannot select the rules here.

For context report the distribution over **every** equal-width
subset of extremal bounds, including the retrospectively best one.
There are 72 pairs, 990 four-rule sets and 4,400 six-rule sets.
These hindsight scores cannot serve as prospective choices.
[Scorer](../bench/line_metrics.py) ·
[Independent reader](../verification/line_trial.py)
