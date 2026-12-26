# The numerical test transfers. Its training advantage does not.

The [registered comparison](line-plan.md) asked whether learned
inequalities could save direct evaluations of a proposed step on
two external datasets. **None of the three compound criteria passed.**
The learned four-rule model and the synthetic control asked for
exactly the same 18 additional measurements. The first checkpoint
needed 17. On these inputs, simply evaluating the price directly
is faster if the twelve measurements have to be computed first.

[Public freeze](https://github.com/nazeeh111/AlgoFoundry/commit/d698878d0670ba2f8efcedc96bbd13b1120e219d) ·
[Data and attribution](../examples/line/) ·
[Every decision](../results/line-test/votes.json) ·
[Exact endpoint values](../results/line-test/endpoints.json) ·
[Checks](../results/line-test/verified.json)

## What did the model decide?

The policy receives twelve numerical observations about a partially
evaluated convex cost. It can prove an improvement, prove the cost
cannot improve, or ask for the final value. The unit step and the
doubled step share an input. Both were fixed before scoring.

* The 1,797 images are block counts from the test split of the
  [UCI optical digits dataset](https://doi.org/10.24432/C50P49).
  An integer median move reduced the sum of image change and
  anisotropic total variation on 1,742 images. Doubling the move
  helped on none. One doubled move tied. The large class imbalance
  makes extrapolation on this dataset particularly easy.
* The 1,503 [UCI airfoil records](https://doi.org/10.24432/C5VW2C)
  form 106 spectra. An integer least-squares trend improved
  absolute residual cost on 96. Doubling that trend improved
  81. All profiles, even constant ones, remain in the study.

The [driver](../bench/line_trial.py) wrote the votes first, then
priced all 3,806 endpoints. Each of the 23 policies uses the same
probes. The [second implementation](../verification/line_trial.py)
reconstructs both objectives in their native coordinates, computes
the two sides of each average and verifies all 87,538 decisions,
including abstentions. It found **zero incorrect inferences**.

## Direct requests

| Rule | Image | Image ×2 | Spectrum | Spectrum ×2 | Total |
|---|---:|---:|---:|---:|---:|
| Two secants | 28 | 5 | 0 | 12 | 45 |
| Final two selected bounds | 86 | 0 | 3 | 9 | 98 |
| Final two mixtures | 97 | 1 | 3 | 14 | 115 |
| Four rules, first checkpoint | 12 | 0 | 0 | 5 | 17 |
| Four rules, third checkpoint | 12 | 0 | 0 | 6 | 18 |
| **Four rules, final checkpoint** | **12** | **0** | **0** | **6** | **18** |
| Four rules, synthetic training | 12 | 0 | 0 | 6 | 18 |
| Final six rules | 9 | 0 | 0 | 5 | 14 |
| All 18 bounds | 9 | 0 | 0 | 4 | 13 |

The final four rules saved 16, 5, 0 and 6 queries over the two
secants in the order of the table. The one-sided paired sign tails
are respectively 1/65,536, 1/32, 1 and 1/64. There were no
disagreements about when to request a price between the primary
and synthetic policies. Three of their four inequalities are
the same. Matching the generic control and tying the first
checkpoint on both original steps rule out both predeclared gains.
The doubled-step test also requires beating the generic control.

Out of 990 four-rule sets made from two lower and two upper
facets, 44 had fewer requests on the original images and 20 on
the doubled spectra. No set could improve on zero in the other
columns. The best respective numbers of requests were 9, 0, 0 and 5.
These hindsight choices are informative about approximation cost.
They were never deployed as fitted solutions.

## Arithmetic and timing

The primary used 5,929 inequality tests, the full envelope used
17,876 and the generic learner used 5,779. Early exit saves
arithmetic even at a fixed maximum width. Across all 3,806 lines,
the measured CPU times were 28.33 ms for the four-rule decisions,
70.68 ms for all eighteen bounds and 78.58 ms for direct endpoint
evaluation. Acquiring the twelve summaries cost **3,266 ms**.
This dominates either route. The total direct CPU time for the
18 endpoints requested by the primary was about 0.25 ms, measured
in the later verification pass. Combining it with inference times
estimates a cost conditional on already available summaries.

These are sums of individual Python measurements on a shared
machine. Warm caches, timing calls and differing system load can
affect the order of close results. We did not measure a production
speedup. The [original clock readings](../results/line-time/timing.json)
and [aggregates](../results/line-time/effort.json) include wall time.

## Reproduction

The frozen comparison ran from a clean public checkout. Later
verification additionally checks the reported totals, decision
rules and all portfolio histograms. The original decision and
scoring functions are unchanged. From the current root run

```sh
sh tools/check-lines.sh
```

The script writes the 23 policy outputs before evaluating endpoints.
It compares deterministic files byte for byte. New timing data stay
separate. The [four reported groups](../results/line-test/summary.json)
include all 23 controllers and all three hindsight distributions.
