# Learning an exact tree algorithm from a failed comparison

[Paper](transition.pdf) · [Source and checks](source.zip) ·
[Interactive example](https://nazeeh111.github.io/research/algofoundry/#edits)

The first encoder distinguishes many pairs without learning the counting
rule. Restricting training pairs to those it cannot distinguish internally
changes which transitions are possible. This paper gives the exact
conditions, a proof for all finite target forests, a failure with stronger
readouts, transfer controls and a separate compiler for arbitrary Boolean
rules. It is an unbranded research draft. No author list has been assigned
and there has been no preprint submission.

## Build from source

Unpack the ZIP and run the following twice in its top directory.

    pdflatex -halt-on-error transition.tex

The archive includes four vector figures, an inline bibliography and
standalone ancillary files. It needs no shell escape, network or
experimental run to build. From the extracted directory run

    cd anc
    python3 -I verification/mini.py
    python3 -I verification/transition.py ../transition.tex
    python3 -I verification/edits.py
    python3 -I verification/contrast.py
    python3 -I verification/initializations.py

These standard-library checks use Python 3.12. The first reconstructs
the source from actual filter taps and matrices. The second recomputes
the four tables, including the tie in the raw timing data. The remaining
scripts replay the larger fitting and control experiments. The formal
implication for the two-junction case has an additional check using
Lean 4.19.0, also from the extracted `anc` directory.

    python3 -I verification/lean.py --lean /path/to/lean

See the [proof boundary](../../formal/README.md) and the [full
reproduction guide](../../docs/reproduction.md) for the distinction
between analytical, machine-checked and empirical claims. The full
checkout includes training code, raw prediction files and native
benchmark sources.

## Rebuild the archive in a checkout

From the repository root, run

    python3 tools/bundle.py --transition-only --out build/transition-source.zip

The vector artwork is already included. For optional regeneration run
`python3 paper/transition/figures.py` with Matplotlib 3.11.2 and NumPy.
The [earlier study](../paper.pdf) contains the primary neural result and
the development of the structural detector used here.
