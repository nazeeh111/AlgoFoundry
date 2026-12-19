# When do learned reuse decisions transfer?

[Read the paper](paper.pdf) · [Download LaTeX with ancillary checks](source.zip)

The manuscript is an unbranded research draft. No author list has been
assigned and no preprint submission has been made. The source archive
contains one main TeX file, five vector PDF figures and an ancillary
directory for independently checking the finite basis and two-filter theorem.

Compile twice from this directory, or from an unpacked source archive.

    pdflatex -halt-on-error paper.tex
    pdflatex -halt-on-error paper.tex

The bibliography is inline. No bibliography processor, shell escape,
network, external document class or experiment rerun is needed. For the
two independent checks inside the extracted archive use

    cd anc
    python3 -I verification/basis.py
    python3 -I verification/pair.py

The full source repository keeps the original result files in results/
and the corresponding scripts in verification/. To refresh figures from
the project root use Matplotlib 3.11.2 in addition to the main requirements.

    PYTHONPATH=. python3 tools/report.py
    PYTHONPATH=. python3 paper/figures.py
    python3 tools/bundle.py --paper-only --out build/check-source.zip

The last command packages a new archive without overwriting the distributed
one. Archive verification compares member contents. Matplotlib and LaTeX
versions can affect figure bytes and typography. The layout follows the
[TeX submission guidance](https://info.arxiv.org/help/submit_tex.html) and
[ancillary file convention](https://info.arxiv.org/help/ancillary_files.html).
