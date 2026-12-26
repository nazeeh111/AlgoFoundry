# Seven more vectors suffice for every reply, and six cannot

Start with the [fixed 1,272 paths](two-prices.md). Each path has
twelve exact averages. The block price could be anywhere in
14,528–14,537 and the cyclic price in 10,006–10,007. The observed
prices both pass. Having to handle a failure on either path changes
the evidence question.

Keep the initial path identifiers and the same two direct price
queries. Choose a set of additional paths. On each obtain twelve
averages from the original geometry. We require all 640 minima,
every tied weight pair and the omitted results at every optimum
to be identified **for every possible pair of replies** and every
completion consistent with those replies and the supplied averages.
Every path has its own convex curve and the real lower bound is
permitted throughout. Unmeasured curves are otherwise unrestricted.
Prices enter the reference policy only through pass and failure.

Under these conditions the minimum extension consists of **seven**
measurement vectors. This gives a batch of 1,279 vectors, or
15,348 exact averages, plus two prices. It does not minimize over
changes to the original batch or the measurement menu. For the
actual replies alone no extension is needed.

## An upper certificate

The [seven additional labels](../results/augmentation/seven.json)
are all resolved by convexity. The [independent scan](../verification/replies.py)
uses only the fixed geometry, the projection, this list, the two
prices and their alternatives. It reconstructs the optimistic loss
and checks all tied winners on each of four branches.

| Block | Cycle | Unresolved deletions before | After | Full minimum |
|---|---|---:|---:|---:|
| Pass | Pass | 0 | 0 | 215 |
| Pass | Fail | 153 | 0 | 217 |
| Fail | Pass | 0 | 0 | 215 |
| Fail | Fail | 148 | 0 | 217 |

The full fit is resolved in all eight checks. The four digests
of minima and tie counts [after adding seven](../results/augmentation/upper-check.json)
match those from the [earlier sixteen-vector repair](../results/replies/checked.json).
Each of the two price queries is still necessary because changing
only its curve can affect a winner.

## Why any six fail

Fix the block at 14,528 and the cycle at 10,007. Consider a world
in which the seven upper vectors have their reported values and
every other potential vector agrees with the underlying physical
measurements. Choose a compatible response on each label. All
labels may use their physical responses except for the changed
cyclic reply and two other possible measurements discussed below.
Consequently this world is consistent even if we reveal more
measurements. The upper certificate fixes its whole audit. Any
sufficient alternative batch must give that same audit.

Use the [twelve weighted rivals](../results/augmentation/lower.json)
in this world. Each rival specifies a weight pair, a deletion and a
positive integer multiplier. The [reader](../verification/extension_bound.py)
checks that each is outside the minimizing set for its specified
deletion. It has to lose by at least one in every compatible completion.

Set unobserved prices to the largest passing integer as a constant
curve. This is allowed on each unmeasured path. Let $s_r$ be the
optimistic loss of rival $r$ with only the base measurements and the
two specified prices. If its fit's optimum is $m_r$, the rival requires
$b_r=m_r+1-s_r$ further failures. Each $b_r$ is one or two. Weighting
by the twelve integer multipliers gives
$$
                 \sum_r \lambda_r b_r = 27.
$$

The full path table has 25,468 labels. There are 24,196 outside the
base. For these twelve rivals we need inspect only **1,884** of them.
On each rival and task, stop at a possible pass in the constructed
world or once the potential extra failures on this task reach the
row deficit. Any later path has zero marginal capped credit for that
row. A label that matters to a different rival is still examined
there. These 1,884 labels concern checking this lower bound. The
discovery search explored 2,485 labels outside the base.

To bound what an extra vector can contribute, grant a failure
whenever the corresponding label is included, except where a
passing response has been demonstrated. For 399 of the examined labels the
upper bound already proves a pass. For two further ambiguous paths
the proof supplies explicit passing curves with positive absolute
terms and the same twelve averages. The alternate prices are 45,194
on `2-050/001111` and 22,133 on `missing-10-08-standard/0101001`.
These replacements are simultaneous and keep the same lower bound.
The remaining 1,483 possibilities get the benefit of failing.
No additional endpoint query is needed to check this argument.

A first failure can score one if disclosed. A second can only score
if the first is also a disclosed failure. For each rival and task,
cap its additional credit at $b_r$. Capping separately on each
task cannot prevent a met demand from remaining met. As in the
[group algorithm](closure.md), retain only the first $b_r$
nonempty prerequisites. For task $i$ and a set $S$ of additional
vectors from that task, let $u_{ir}(S)$ count the credited
prerequisites fully contained in $S$. The reader checks
$$
      \max_S\left(\sum_r \lambda_r u_{ir}(S)-4|S|\right)=0
      \quad\text{for each task }i .
$$
The largest of these local searches has eight labels. All subsets
are checked by an integer sum. Thus any successful alternative
batch of $k$ extra vectors must have $27\le4k$. The result
also applies if the extension is chosen after seeing the two
answers, since this one branch already forces seven. The
[numerical receipt](../results/augmentation/lower-check.json)
lists the original and improved rival costs.

## Discovery versus checking

The first adaptive exploration obtained sixteen additional vectors.
The [reduction algorithm](../bench/augmentation.py) uses the
pass/fail branch of those certified optima as targets. It proposes
a small batch, locates unsettled optimistic winners, derives
necessary covering inequalities and solves the resulting discrete
problem again. A fractional relaxation then suggests integer rival
weights for a lower witness. The certificate is checked separately
from this search, including the strict loss inequalities, so no
numerical solver status is trusted. Selecting seven vectors looked
at many more numerical measurements than the final batch retains.

Run the upper and lower checks independently from the checkout root.

```sh
python3 -I verification/replies.py --more results/augmentation/seven.json
python3 -I verification/extension_bound.py
```

The final search obtained 3,757 distinct vectors including the base,
two observed answers, 385 covering inequalities and a seven-vector
extension. It retained all proposals and the measurement order in
the [discovery history](../results/augmentation/history.json).
The Boolean values for the two ambiguous optional measurements
are provisional passes, with the compatible responses supplied in
the lower witness. The [timing](../results/augmentation-time.json)
is for that search on the earlier sixteen-vector results. Different
optimal dual supports can certify the same lower bound. The
published solver orders possible additions by task name and path
to make the choice reproducible.

Run `sh tools/check-augmentation.sh all` with the signal dependencies
to repeat the search and compare its outputs with the archive.


A [bounded independent review](../reviews/extension-review.md)
kept more retry labels, checked 7,899 local subsets and used an
integer sweep to reconstruct every fit digest. The
[scope clarification](../reviews/extension-disposition.md)
distinguishes that enumeration from both the search and the final
certificate.
