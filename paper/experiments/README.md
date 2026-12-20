# How many trees identify an algorithm, and how large must they be?

[PDF](experiments.pdf) · [Source and independent checks](source.zip) ·
[Interactive reconstruction](https://nazeeh111.github.io/research/algofoundry/probes/#learn) ·
[Graph pairs](https://nazeeh111.github.io/research/algofoundry/probes/)

The paper gives the exact worst-case order of the first difference
between two additive tree scores at fixed marked rank. It constructs
connected bipartite graph pairs that need exponentially large tree tests.
In a smaller class the two-state residual problem has an exact acquisition
cost of eight. The [learned substitution](../../docs/laws.md) meets this
bound under its promise, ties an analytic rule and fails on 17 of 18
stress cases. The discovery algorithm and graph constructions have
different origins. Search synthesized smallest examples from the graph
descriptions. The constructions and proofs were developed analytically.

This is an unbranded research draft. The manuscript has no assigned
author and has not been submitted. Two earlier studies cover
[neural synthesis](../paper.pdf) and [transfer through failed comparisons](../transition/transition.pdf).

## Rebuild from the archive

Extract `source.zip` to a fresh directory. Run the following from that
directory with pdfLaTeX and Latin Modern installed.

    pdflatex -halt-on-error experiments.tex
    pdflatex -halt-on-error experiments.tex

The archive includes the five vector figures. No shell escape, network
or bibliography build is required. Run the [audit instructions](checks.txt)
from `anc/`. The interpreters and checkers there use Python 3.12 and its
standard library. The discrete control uses C++17 and a POSIX host.
The [complete training instructions](../../docs/reproduction.md) apply
to a full checkout. Regenerate the plots with `python3 paper/experiments/figures.py`
from the checkout root with Matplotlib 3.11.2 and NumPy. Different TeX
or plotting environments can change PDF bytes.

## Acquire an algorithm from measurements

From the repository root or the extracted `anc` directory, start with
an empty JSON object. No task generator is needed.

    printf '%s\n' '{}' | python3 -m algofoundry.complete

A reply with `status` equal to `need` includes the next name and a
parent array. The root has parent −1. Every other vertex has one edge
to its indicated earlier parent. Measure the ordinary score on the
whole tree, put the value under that name in the JSON map, and repeat.
The command can replay a partial or complete transcript with `--input`.
It accepts integers and strings such as `"5/7"`. The solver never
needs a marked answer. A reply with `status` equal to `fit` includes the
numeric program, a list of the measurements used and separate inferences.
Additional supplied labels must agree with the result.

| Name | Tree |
|---|---|
| `P1` to `P6` | Path with the indicated number of vertices |
| `S3` to `S6` | Star with the indicated number of leaves |
| `Y112`, `Y122`, `Y222` | Three arms of the indicated lengths in edges |
| `D` | Two adjacent centers, each with two leaves |

The default assumes an additive forest score of marked rank at most four.
It asks for at most ten ordinary values. Use `--multiplier` only if the
residual edge operator is known to commute with multiplication by every
residual element. That mode uses the trained weights, takes at most
eight labels and permits a wrong result if the premise is false.
The measurements alone do not establish either promise.

    python3 -m algofoundry.complete --input examples/measurements.json --multiplier --export fitted.json
    python3 -m algofoundry.effects --input examples/interactions.json --model fitted.json
    python3 -m algofoundry.complete --input examples/beyond.json

The first example is the frozen `tangent-00` case. Its eight observations
give `D` a connected coefficient of 68 and an ordinary value of 469.
Associativity gives `S6` a value of 936. The second command gives total
182 and joint change 64. The third uses ten direct labels to fit
`hardest-01`. Supplying that complete transcript with `--multiplier`
must reject the inference for `Y222`. The export path must be new.

## Verify the examples in the paper

- [Rank algebra and proof](../../docs/radius.md), [generators](../../algofoundry/radius.py)
  and [independent witness audit](../../verification/witnesses.py).
- [Graph construction](../../docs/hosts.md) and [all adjacency lists](../../results/hosts.json).
- [Eight-measurement proof and audit](../../docs/laws.md), [original plan](../../docs/law-plan.md),
  [frozen panel](../../docs/law-freeze.md) and [serialization correction](../../docs/law-replay.md).
- [Intervention](../../verification/law_intervention.py), [sparsity audit](../../docs/sparsity-plan.md)
  and [independent review](../../reviews/law-dispositions.md).
- [Two-sweep application](../../docs/interactions.md) and [native timing records](../../results/interaction-timing).
