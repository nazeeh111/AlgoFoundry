# Research papers

[How one vote changes the cost of program discovery](vote/)
shows why a lesson can help a learner select a program that fails
the lesson. It proves a sharp cost bound and reports a failed
transfer prediction on 177 new problems. [PDF](vote/vote.pdf) ·
[LaTeX](vote/arxiv.zip) · [Offline kit](vote/source.zip)

[The value of a counterexample in signal decoder synthesis](seven/)
establishes the underlying seven-call search bound and the price
of a fixed list. [PDF](seven/seven.pdf) · [LaTeX](seven/arxiv.zip) ·
[Offline kit](seven/source.zip)

[The price of skipping zeros in exact Rice parameter selection](rice/rice.pdf)
derives the 22-bit threshold, the exact cost of skipping every zero
and the timing of one permitted rewrite. The [verification kit](rice/source.zip)
includes two independent counts, compilable summaries, the attributed
data extract, Lean source and the timing panel. The [typesetting ZIP](rice/arxiv.zip)
contains a single TeX file and four vector figures.


| Paper | Main question | Files |
|---|---|---|
| [How many bits recover a missing sample?](precision/) | What causes sharp precision jumps, and how much can a learned proposal transfer? | [PDF](precision/precision.pdf) · [TeX](precision/arxiv.zip) · [Proof kit](precision/source.zip) |
| [Exact measurements](experiments/) | When can a fitted expression replace an experiment? | [PDF](experiments/experiments.pdf) · [Source](experiments/source.zip) |
| [Transfer from a failed comparison](transition/) | What can a model retain after the original comparison fails? | [PDF](transition/transition.pdf) · [Source](transition/source.zip) |
| [When do learned reuse decisions transfer?](#when-do-learned-reuse-decisions-transfer) | What evidence identifies a reusable rule? | [PDF](paper.pdf) · [Source](source.zip) |

## When do learned reuse decisions transfer?

[Paper](paper.pdf) · [LaTeX, figures and standalone checks](source.zip)

The subtitle is “How two tests identify a transferable experiment selector.”
The manuscript is an unbranded research draft. No author list has been
assigned and no preprint submission has been made. The source archive
contains one main TeX file, eight vector PDF figures and an ancillary
directory containing data, proof witnesses and independent verifiers.

Compile twice from this directory or from an unpacked source archive.

    pdflatex -halt-on-error paper.tex
    pdflatex -halt-on-error paper.tex

The bibliography is inline. No bibliography processor, shell escape,
network, external document class or experiment rerun is needed. Run the
following from an extracted archive to check the main teaching results
using only Python 3.12 and its standard library.

    cd anc
    python3 -I verification/basis.py
    python3 -I verification/pair.py
    python3 -I verification/horizon.py
    python3 -I verification/four.py results/growth results/grow_test results/control-growth.json
    python3 -I verification/queries.py
    python3 -I verification/twins.py
    python3 -I verification/aggregate.py
    python3 -I verification/sharing.py

The later checks replay individual optimizer steps from the archived
initial logits. The full repository also reconstructs the training starts
and original neural experiments. See the
[reproduction guide](../docs/reproduction.md).

To regenerate the plots from the project root use Matplotlib 3.11.2
in addition to the main requirements.

    PYTHONPATH=. python3 tools/report.py
    PYTHONPATH=. python3 paper/figures.py
    PYTHONPATH=. python3 paper/discovery_figures.py
    python3 tools/bundle.py --paper-only --out build/check-source.zip

The last command writes a new archive without overwriting the distributed
one. Archive verification compares member contents. Matplotlib and LaTeX
versions can affect figure bytes and typography. The package follows the
[TeX submission guidance](https://info.arxiv.org/help/submit_tex.html) and
[ancillary file convention](https://info.arxiv.org/help/ancillary_files.html).
