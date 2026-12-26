# Can a missed optimum suggest a training change?

On the [639-source history](omissions.md), dropping a training
problem can make the current optimum lose on the remaining problems.
Could such a problem suggest a useful experiment for the next update?

This study is retrospective. The [prospective cohort test](contacts-plan.md)
asks separately whether the choice is reliable. No case in this
history counts as unseen.

## Change one history, restore the problem

Let $D$ be the sum of failed proposals on the training set and $d_i$
the contribution of problem $i$. Let $w$ be the chosen optimizer
in the last two-coordinate update, $m_i$ the best loss on that same
section after omitting $i$. Compute

$$
    g_i=D(w)-d_i(w)-m_i.
$$

A positive value indicates that retaining this weight pair would
be strictly suboptimal on the smaller set. This is an observable
property of the final section. It makes no prediction by itself
about which trajectories a new training run will visit.

Only three cases have $g_i>0$. The [driver](../bench/intervention.py)
uses the three corresponding [omission models](../results/omissions/all.json).
It puts each omitted problem back and searches all $2^{32}$
combinations of the original and alternative weight directions,
using the original full-set history as its starting log. The two
complete models are feasible corners. Neither the better endpoint
nor the original loss can be lost by the exact section fit.
On a tie it keeps the incumbent.

| Method | First successes | Successes in two | Failures | Complete proposals |
|---|---:|---:|---:|---:|
| Original learner | 517 | 555 | 206 | 761 |
| Selected retraining | 515 | 560 | 203 | 763 |

The [selected model](../model/intervention.json) is the unblended
retraining that omitted `2-041`, index 167. Two more first attempts
fail, but five more problems eventually succeed. The registered
loss improves by three. These counts on the source justify testing
the intervention elsewhere. They do not show generalization.

## Check the selection against every alternative

A survey of all 639 possible choices gives the following distributions.
Direct means using the alternative on the restored data. Refitting
means the exact two-coordinate interpolation just described.

| Outcome | Direct | Refitted |
|---|---:|---:|
| Better than original | 43 | 85 |
| Same as original | 503 | 554 |
| Worse than original | 93 | 0 |
| Best loss | 203 | 202 |
| Index at best loss | 167 | 162 |

Refitting improves 42 choices that would not have improved as
whole models. The best uses the direction from `2-036` at
$(32319,65535)$. It is an extra diagnostic. This full survey did
not replace the prospective primary learner or the selected
intervention in the [field panel](field-plan.md).

As a reference draw three indices uniformly without replacement.
Keep the baseline as an option. If $r_i$ is the loss of the
$i$th sorted choice after taking the better of that choice and
the baseline, the mean of the best of three is

$$
 \binom{639}{3}^{-1}\sum_{i=1}^{637}\binom{639-i}{2}r_i .
$$

To see this, count subsets by their first index in the sorted order.
Ties can be sorted arbitrarily. The means for the direct and
refitted variants are respectively $809614517/3934749$ and
$2964203646/14427413$, about 205.76 and 205.46.
The calculation is exact on this cohort. The selection criterion
was devised with knowledge of this history, so this comparison
cannot establish a significance level.

## Cost and reproduction

The selected route uses 2,160 baseline trials, two further observations
to calculate the diagnostic, 6,544 charged across the three
retrainings and their omitted predictions, and 17 fresh observations
for their refits. That is **8,723** total. Charging the whole survey
similarly gives 1,379,910 trials, including 1,377,372 for the deletion
runs and 376 fresh observations for the refits. Each deletion run is
charged independently, even where cached geometry or an identical
prefix saved actual work. The reported 2,192 distinct evaluations
refer only to the recombined original, diagnostic and interpolation
logs, excluding the alternative training histories.

The [independent solver](../verification/intervention.py) replays
all 329 distinct alternative models on all 639 tasks, checks
the omitted predictions and every restored update, reconstructs
both distributions and checks the selected weights. It reads the
alternative weights as inputs. Use `sh tools/check-omissions.sh train`
to repeat the original omission training. Then use
`sh tools/check-interventions.sh historical` to reproduce the
[verified survey](../results/intervention-check.json).

[All 639 comparisons](../results/intervention/comparisons.json) ·
[Selection details](../results/intervention/contacts.json) ·
[Timings excluding alternative training](../results/intervention/time.json) ·
[Omission timings](../results/omissions/time.json)
