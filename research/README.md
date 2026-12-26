# Exposed experiments and decisions

These two development studies predate the new-family comparison.
They affected method design. They are neither prospective tests
nor evidence of broad superiority.

## Designing the proposal and repair model

The [historical replay](feedback/replay.py) runs fourteen stages in
order. It reconstructs 462 development problems and 180 exposed
problems, before the deletion of three duplicates in the later
639-task study. It rebuilds the complete response caches and
compares eleven saved tables to the
[compressed archive](../results/development/feedback.json.gz).
The pilot uses full paths to study the available information. The
subsequent training driver sees a smaller interface.

1. `signed` and `final_sensor` rebuild the continuous branch features
   and complete responses from each example. Intermediate arrays
   are kept in the scratch directory.
2. `dev`, `occupancy`, `extra` and `ticket` compare predictors,
   candidate orderings and the choice to spend a second trial.
   The search includes choices selected by scores on the exposed
   problems. Their maxima do not estimate generalization.
3. `repair`, `cells` and `rect` investigate a change to an earlier
   choice and exact finite sections of the model.
4. `optimistic`, `forward`, `deletion` and `loo-direct` compare full
   exposure, delayed labeling, early abandonment and single omissions.
5. `learning` trains 21 alternative three-stage variants. These vary
   starting policies, regularization, feedback and feature treatment.

On the exposed 180 cases two variants tied at 298 successes summed
across the first and second proposal budgets. The mixed model with
the near start and plain features took 1,197 observations. The
continuous model with the plain start, rank features and penalty one
took 1,420. The latter was chosen to pursue the hypothesis about
repairing failures using their size and signed signal. This choice
incorporated the exposed results. The later
[weight updates](../docs/correction.md) use fresh price calls on
the cleaned list and an exact reconstruction of the sign of zero.

A current uncapped solver logs the previous upper bound on all
72 steps of `optimistic`. The archived version lacked this diagnostic.
The replay checks every added upper bound against the lower bound and
the previous upper bound, then compares all original fields. It also
checks nonnegative elapsed times in `forward` without demanding
identical machine timings. All other table values match. The
[completed replay timings](../results/development/feedback-time.json)
sum to 213.08 CPU seconds. They exclude reference comparisons,
interrupted work and the original exploratory search time.

Use Python 3.12 with NumPy and SciPy, including the dependencies
of the historical controls. Run from the checkout root without
Python optimization flags. Use a fresh output directory.

```sh
python3 -B -u research/feedback/replay.py --out build/feedback-replay
```

## Which unknown path to price first?

The [second test](advice.py) projects failures using one of five
risk estimators. It tries either the estimator's starting proposal,
the origin or the known winning pair $(702,11542)$, then asks
for the missing observations in descending risk order. The learned
predictor is an earlier fit on the same population. The analytical
extrapolation uses twice the three-quarter forecast minus the
half-step forecast. Every method uses the same stopping certificates.
A known winning start is a retrospective control only.

The program reconstructs 5,172 possible path labels and visits
10,517 different prefixes. All fifteen runs solve the reference
section with loss 215 and 23,439 minimizers. The table counts
distinct trials after closing every single-omission fit. Each
method receives a fresh terminal log, feedback cache and call
counter. Only pretrial geometry is shared. The original pilot used
a shared deterministic evaluator across runs. Rebuilding with
separate logs reproduced all fifteen saved histories byte for byte.

| Risk | Estimator start | Origin | Known winner |
|---|---:|---:|---:|
| Learned | 1,572 | 1,672 | 1,563 |
| Next | 1,613 | 1,656 | 1,564 |
| Extrapolation | 1,552 | 1,673 | 1,548 |
| Residual | 1,622 | 1,679 | 1,601 |
| Constant | 1,751 | 1,751 | 1,720 |

The fitted risk model loses to extrapolation from their own starts.
It wins by one at the origin and loses with the known winner. These
comparisons motivated separating information available before the
trial from supervision acquired through pricing.
[All records](../results/development/advice) ·
[Timing by method](../results/development/advice-time.json).

```sh
python3 -Bu -m research.advice --out build/advice --timing build/advice-time.json
diff -qr results/development/advice build/advice
```


## Development of the two-score search model

All 1,071 problems in this [development set](frontier) were visible.
The 639 earlier tasks contain 25,468 paths. The other 432 contain
36,288. The full-tree pilots looked beyond the limited observations
used by the selected trainer. Retain this distinction when calculating
the cost of discovering and then using a method.

From the repository root in a fresh checkout, run these scripts in
order. The cache is local under `work/next`. Use an empty checkout for
a cold replay. Model fitting also needs NumPy.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
PYTHONPATH=. python3 -Bu research/frontier/explore.py earlier fields
python3 -Bu research/frontier/pilot.py earlier
python3 -Bu research/frontier/front.py earlier
python3 -Bu research/frontier/front.py earlier fields
PYTHONPATH=. python3 -Bu research/frontier/proto.py
python3 -Bu research/frontier/diverse.py
```

The files `explore.txt`, `first-pilot.txt`, `front-hist.txt`,
`front-all.txt`, `proto.txt` and `diverse.txt` in
[the pilot directory](frontier) preserve the console output in that
order. The prototype also writes eight JSON histories, retained here
as `pilot-*.json`. CPU times and wall times vary. The exploratory
parameter sweeps retain their selection summaries and code, with
coefficients recoverable from the programs. They did not save every
discarded vector. Compare the two-source result with the cold
[training run](../docs/frontier.md) and the distinct
[prospective test](../docs/signed-plan.md).

[Tree construction](frontier/tree-times.json) used about 55.72 CPU
seconds on completed tasks. The five scripts after tree construction
recorded approximately 140.3 CPU seconds combined. These are
development costs in addition to the nine training runs. The tree
cache is regenerated from the sources and need not be downloaded.
