# Testing the neighboring-width prediction

The [local law](window-law.md) was derived from the earlier width
measurements. The [public follow-up plan](https://github.com/nazeeh111/AlgoFoundry/commit/935408a47b50c0526bbf19ae492c543c9d0b1404)
specified the formula and the three widths at each exponent from
10 through 19 before those triples were run. One of the 30 widths,
98,304, had already appeared in the wide study. The table includes
two earlier triples to show the last exception. Each row holds
the reproduction degree at width minus three. The comparison
changes the degree along with the number of observations.

| r | Central width | Predicted depths, left / center / right | Measured depths |
|---:|---:|---|---|
| 8 | 775 | 25 / 18 / 25 | 22 / 18 / 22 |
| 9 | 1,537 | 27 / 20 / 27 | 27 / 20 / 27 |
| 10 | 3,079 | 29 / 22 / 29 | 29 / 22 / 29 |
| 11 | 6,145 | 31 / 24 / 31 | 31 / 24 / 31 |
| 12 | 12,295 | 33 / 26 / 33 | 33 / 26 / 33 |
| 13 | 24,577 | 35 / 28 / 35 | 35 / 28 / 35 |
| 14 | 49,159 | 40 / 30 / 40 | 40 / 30 / 40 |
| 15 | 98,305 | 42 / 32 / 42 | 42 / 32 / 42 |
| 16 | 196,615 | 44 / 34 / 44 | 44 / 34 / 44 |
| 17 | 393,217 | 46 / 36 / 46 | 46 / 36 / 46 |
| 18 | 786,439 | 48 / 38 / 48 | 48 / 38 / 48 |
| 19 | 1,572,865 | 50 / 40 / 50 | 50 / 40 / 50 |

All 30 follow-up predictions agreed with
[separate interval calculations](../results/window-verified.json).
The code did not use the predicted depth as an input, and the
lower proofs excluded the preceding gain. A uniform inequality
starts at exponent 20. The [independent review](../reviews/window-review.md)
used a third calculation for the 118 reported depths. Its
[findings and resolutions](../reviews/window-disposition.md) include
a stronger check of the historical triples.

## What happened to the 74 upper bounds?

The initial [compact method](wide-certificate.md) certified 2,998
minima on the 3,072 prespecified widths. The other 74 widths had
only a sufficient gain. The [central-band algorithm](central-band.md)
was developed afterwards. It settled all 74 in this particular
list. The two results should be reported separately.

| Reduction from the first bound, bits | 0 | 1 | 2 | 3 | 4 | 5 | 8 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Widths | 25 | 19 | 16 | 5 | 5 | 3 | 1 |

At width 119,539, the first algorithm proved 43 fractional bits
sufficient. The follow-up found that 35 suffice and excluded 34.
The largest unresolved width in the original study was 22,249,661.
Both algorithms returned 62 bits there. Only the second proved
minimality. Its independent checker used 14,150 central terms.

The central-band calculation took 9.03 process seconds in total
for these 74 cases. The [full timing ledger](../results/window-cost/)
also covers the 30 planned neighboring cases and 14 comparisons to
earlier exact calculations. Together these took 11.54 process seconds,
142.82 elapsed seconds on a shared host. Verification was separate.
Both fast algorithms can abstain. This finite exercise establishes
neither total coverage nor a bound on the expected cost of calling
the full-row method after both abstain.

## Reproduction

```sh
python3 -B -m bench.window --out build/window
diff -qr results/window build/window
python3 -I verification/window.py --folder build/window \
  --clocks results/window-cost --out build/window-report.json
cmp results/window-verified.json build/window-report.json
```

The original clocks are used only to regenerate the archived report.
All answers and certificates are regenerated without reading those
clocks. Include `--cost build/window-cost` in the first command to
measure local runtime independently in a fresh output directory.
