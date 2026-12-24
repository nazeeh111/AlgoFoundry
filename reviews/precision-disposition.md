# Review of the precision manuscript

The independent Stack+ reviewer `precision_paper_review` read packet
`e110f0b4efb075bb89469a39eec14dfd46530f8e2b5c400827d202b427db46d2`
in a fresh context. The [review](precision-review.md) covers the
mathematics, the joint claims and selected reimplementations. It
predates the additional reader checks below.

**1. Accepted.** The lower function includes the signed mean with
slope one. With lower probabilities $\ell_i$, the decreasing-root
scan therefore stops when $\sum_i\ell_i B_i/M$ reaches one half,
even if the band has lost some mass. Section 11.1 and the
[band proof](../docs/central-band.md) now specify the threshold.
The [designer](../algofoundry/band.py) starts from the full scale
and the [independent verifier](../verification/band.py) from that
scale times the normalization constant. Both already use the
correct threshold. At width 4,250 with T zero, exact binomial
summation finds the threshold at 2,147. The verifier selects
that breakpoint and gives a strictly smaller lower price than
at 2,103. A clean replay of the 136 compressed designs at
`70c48135f282609e28851b8835d5b1ad600cc0f6` also reverified all
118 earlier band proofs. No certificate changed.

**2. Accepted.** The old text reported five lost gaps and one
gained. The raw comparison gives 65 successes in common, four
unique to the penalty rule, one unique to the final policy and 35
missed by both. The corrected table gives 69 and 66 successes.
The manuscript reports gains before losses. The companion document
reports losses before gains. The original six aggregate numbers
for initial, first checkpoint and final successes are unchanged.

**3. Accepted.** The [benchmark](../bench/envelope.py) sets zero
translation in `cube-ordinary`. The cleaner comparison uses the
direct plan with translation, `cube-box`, for 3,171 bits in total.
Translated greedy feedback requires 2,901. It saves bits in 200
cases, ties on 87 and loses on three. The 270 wins and 20 ties
against untranslated rounding change both feedback and translation.
The article and project summaries now distinguish these comparisons.

The [additional check](../verification/table_checks.py) rejected
the old penalty row and [rebuilt the tables](../results/precision-tables.json)
from 210 ordering trials, 180 mixture trials and 290 guarantee
records. It verifies the text comparisons, means and pair counts
and checks that a joint test never costs extra at fixed plan and
translation. The underlying integer proofs and actual inference
steps have separate checks. This editorial pass supplies no new
held-out trials or independent laboratory replication.

    python3 -I verification/table_checks.py --docs docs \
        --paper paper/precision/precision.tex --out build/tables.json
    cmp build/tables.json results/precision-tables.json
