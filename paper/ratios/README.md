# When exact corrections break a binomial cancellation test

[Paper](ratios.pdf) · [LaTeX and figures](arxiv.zip) ·
[Offline reproduction kit](source.zip) · [Commands](checks.txt)

An approximate row of weights can choose the right sensor on every
allowed input. **Correct a single ratio and a silent sensor can win.**
When the errors cancel each other, the correction can remove the very
cancellation that protected the decision.

At order eight, consider a row whose relative error decreases linearly
from 1% to zero. One exact correction can make the silent sensor score
2.58 times as high as the responsive one. Even if you pick the best
order for correcting every ratio, at least one intermediate state
admits a failure. Replacing the whole row in one step avoids that risk.

```sh
python3 -B -m algofoundry.ratio_edits 8 1/100
python3 -B -m algofoundry.ratio_schedule 8 1/100 --optimize
```

The first command prints a pair of signed measurements. The second
searches all intermediate subsets and reports the best path. The
optimal peak leakage of 515/797 exceeds the safety limit of 1/2.

## Where to look

* Theorems 1 and 2 give exact error budgets and an optimal assignment
  of precision for independent errors.
* Theorem 7 identifies the most damaging individual correction.
  Theorem 10 gives the finite-error law for an arbitrary subset through
  the first possible failure. Theorem 11 shows that a left-to-right
  update is asymptotically optimal in the worst case.
* Section 5 reports a frozen comparison of 17 methods and explains why
  normalizing an early checkpoint reproduces every final decision.
* Section 6 documents checks and limitations. The proofs and
  adversarial examples were developed after the trial.

The [study guide](../../docs/ratio-study.md) gives the error model,
data and tests. The [original protocol](../../docs/reduction-plan.md)
describes the benchmark. These are results for a specific signed
measurement problem. They do not establish a general learning advantage.
