# A learned prior over 14,896 scoring programs

[Compressed weights](quiet-rank.zlib) ·
[Training](../bench/quiet_fit.py) ·
[Training rewards](../results/routed/quiet-rank.zlib) ·
[Independent derivation](../verification/quiet_prior.py) ·
[Prospective trial](../docs/quiet-trial.md) · [License](../LICENSE)

## How to use it

The model orders a library of six-coefficient programs for a
[symbolic sensor](routed-quiet.md). Each program proposes a
stronger version of the universal three-term rule on **one new
instrument**. A verifier must check all relevant comparisons on
that instrument. Accepting an incorrect proposal can give an
incorrect site. Reusing it on another instrument requires a new
certificate.

```python
from algofoundry.quiet_rank import load, dot
from bench.quiet_targets import directions

# Every nonempty subset has a private symbol. One additional
# shared symbol is available to B and AB. Bit zero denotes A.
book = dict(key=("fixture", 4, 0), groups=[(2, 3)], silent=0)
rows = directions(book)

def verify(w):
    return next((d for d in rows if dot(w, d) <= 0), None)

rule, attempts = load().synthesize(verify)
assert rule is not None
print(attempts)
```

The reply must be either a failed ternary difference in the stated
six-coordinate grammar or `None` on complete success. The method
returns a certified rule and proposal history, or `None` as the
first element if the search runs out of candidates or experiments.
The rule uses the same `select` and `explain` interface as the
[previous model](routed-quiet.md). To use a different checkpoint,
pass `"2"`, `"3"` or `"4"` to `load`. Pass `"frequency"` for a
success-count baseline.

## What the weights measure

The signed course already supplies labeled symbol comparisons. A
program passes a source instrument when its linear score orders
every pair using at most four events across the two sites.
The representation is fixed. It tests for marked and unmarked
causes of sizes one to three, in that order within each size.

Suppose $G>0$ of $N=14{,}896$ candidates pass a given source
instrument. If a first proposal fails, try the remaining $N-1$
in random order without replacement until one passes. On average
this takes $N/(G+1)$ **additional** trials. To see this, the
$N-1-G$ failures are distributed symmetrically among the $G+1$
gaps between and around the passing candidates. The first gap
plus one gives the formula.

Training starts with all weights zero. On every solvable signed
instrument with $G>0$ it increments each passing program's weight
by $256N/(G+1)$ rounded to the nearest integer with halves up.
A target with no passing program gives no update. The weight
estimates the aggregate saving of an immediate hit under that
completion policy. The actual deployment policy can also use
counterexamples to eliminate other candidates. The derivation
does not assert that sorting by these weights is optimal for
adaptive search.

| Event count in the new block | Source instruments | With a passing program | Distinct cumulative values |
|:---|---:|---:|---:|
| 2 | 6 | 6 | 4 |
| 3 | 22 | 22 | 99 |
| 4 | 226 | 220 | 1,086 |

After the last stage the value model and the frequency control
both propose $(2,-2,1,-2,1,0)$ first. It solves 239 of the 254
training instruments. They rank the remaining candidates differently.
The count includes repeated constraint sets. The training and trial
reports distinguish distinct sets from repeated appearances.

The release is a zlib-compressed JSON object of four arrays in
the program order defined by [the evaluator](../algofoundry/quiet_rank.py).
It takes 23,510 bytes. The SHA-256 digest of the expanded bytes is
`3f68790b9a6aaaa8496567a56a86c2e8098fa14cddfc767b26f238ff1984a818`.
Only one array is used by a selected ranking. The sum of updates is
order independent. Refitting on the same pooled data recovers it.
No history of programs or hidden instruments is required to use the
values. An array indexed by programs can retain specific solutions.
Different measured priorities alone do not establish abstraction or
a benefit from training order.

Run `sh tools/check-quiet-rank.sh` with Python 3.12 to regenerate
the integer arrays in memory, check all rewards with the independent
implementation and exercise the search interface. The trained model
and code use only the Python standard library.
