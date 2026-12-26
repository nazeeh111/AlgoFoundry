# A better proof library reverses transfer after retraining

**On each new domain, every optimal order trained with the two
critical additions costs more than every optimal order trained
without any additions.** This comparison holds for the historical
schedule, the one-comparison policy class and the measured two
domains. It was discovered retrospectively.

[Policy map and minimax theorem](proof-map.md) ·
[Every target bill](../results/positive) ·
[Factorial comparison](../results/proof-change) ·
[Independent verification](../results/positive-check.json)

## Holding an order fixed

Changing the verifier cannot hurt a fixed reading strategy under the
read metric. It can only give that strategy more ways to stop. This is
visible in both rows for $a$, the original historical winner. The
refit $b$ is the historical winner after adding all new rules. The
balanced model uses a different set of source records of equal size.

| Order | Proofs | Heat | Aperture |
|---|---|---:|---:|
| Original $a$ | Original 108 | 111,433 | 114,372 |
| Original $a$ | All 161 | 111,401 | 114,292 |
| Refit $b$ | All 161 | 114,467 | 121,248 |
| Balanced | All 161 | 111,392 | 114,373 |
| Analytic | All 161 | 111,423 | 114,823 |
| Best fixed per task | Original 108 | 116,443 | 117,529 |
| Best fixed per task | All 161 | 110,144 | 115,012 |

Each domain has 216 tasks, each given mass 256 divided equally over
its paths. Lower is better. The stronger proof system changes no
target direct requests. Heat has zero and aperture nine. Comparing
$a$ with $b$ at the same verifier gives extra read costs 3,066 and
6,956. Conversely, keeping the model while upgrading the verifier
saves 32 and 80. The best fixed order is selected with hindsight
on each task separately. Against this richer oracle the old
conditional policy loses on heat but stays ahead on aperture.

The precision, curves, rounding tolerance, terminal formulas and
training schedules are unchanged. The extra rules use a known
physical inequality. No actual target prices enter the weight
update separately. The same caveats about measurements, selection
and total cost as in the [original study](read-results.md) apply.
The table measures access to stored values. It gives no evidence
that performing more proof checks speeds up a filter design.

## Why the loss survives every training tie

Let $D$ contain both $U$ and $L$ identified by the
[response map](proof-map.md), plus any subset of the other 51
additions. Training cost is 4,634 or 4,635. At the full library
even allowing 4,635 leaves only programs starting at 11 and
continuing with 2 on the low side and 3 on the high side.
The [independent solver](../verification/library.py) minimizes
with each first and second choice separately. Every minimizer for
$D$ must satisfy these conditions since expanding the proof library
cannot increase the cost of a fixed order. There are still many
ties over exact cutoffs and later readings.

Give those programs the full library at deployment. Let $H(x)$
be all supports of proofs firing on path $x$ at that library,
calculated after the fact. For a lower bound let the program pick
either second measurement with hindsight separately on every
path. Give it perfect knowledge of the best continuation too.
Every tied program on every such $D$ pays at least

$$
 b(x)=\begin{cases}
 1 & \{11\}\in H(x),\\
 \displaystyle\min_{j\in\{2,3\},\,S\in H(x)}|S\cup\{11,j\}| &
       H(x)\ne\varnothing\text{ and }\{11\}\notin H(x),\\
 12 & H(x)=\varnothing .
 \end{cases}
$$

After the two compulsory purchases, every member of the eventual
proof support must still have been obtained. This proves the middle
line. A singleton proof and a complete absence of evidence give the
other two lines. The comparator is deliberately given more information
than any deployed model, so a gap in the wrong direction would leave
the diagnostic inconclusive.

For the old training optimum we have the **maximum** over every
permitted original threshold and suffix tie, computed under the
original 108 proofs. Giving those models additional proofs can
only lower this upper bound. Combine the two inequalities.

| Target | Lower bound on every switched optimum | Upper bound on every old optimum | Unavoidable penalty |
|---|---:|---:|---:|
| Heat | 114,318 | 111,433 | **2,885** |
| Aperture | 120,714 | 114,660 | **6,054** |

Thus the conclusion applies even at a common enlarged library.
This is an aggregate separation on each family. It makes no claim
that every individual path, task or instrument gets worse.
It also makes no prediction for a different sampling mechanism
or an optimizer allowed to change its policy family.

## Why the sample matters

On history the new rule $U$ can settle 531 of 2,160 records
immediately after reading 11. Under the same initial action the
corresponding fractions were 3,064/55,296 on heat and 2,474/55,296
on aperture. The two tasks have quite different incentives for the
first purchase. The balanced training sample keeps reading 2 first
under every library. Historical feedback, selected paths and
the distribution of observations co-vary. This design cannot
attribute the change to historical feedback alone.

The independent reader checks the 161-rule menu against a fresh
projection, compares all four training ablations at all four verifier
settings, reconstructs the per-task fixed comparator, and checks the
bounds above. Use `sh tools/check-proof-map.sh train` for the response
map and the game, and `sh tools/check-positive.sh train` for
the larger comparison. The original physical check is
`sh tools/check-fields.sh read`. Each writes to a fresh build directory.
