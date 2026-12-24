# How many bits recover a missing sample?

[Read the 49-page paper](precision.pdf) · [TeX and six figures](arxiv.zip) ·
[TeX with offline proof kit](source.zip) ·
[Try the bit lab](https://nazeeh111.github.io/research/algofoundry/width/#tolerance)

A polynomial value is missing at position one. Recover it exactly
at the smallest binary denominator consistent with a specified noise
allowance. Three results can be checked separately.

* Sections 3–11 derive sharp jumps in the minimum, a limiting
  distribution and a short polynomial approximation with an explicit
  tolerance guarantee. Appendix A.2 certifies **all eleven** depths
  attainable in one interval using a [756-byte witness](../../results/staircase.json).
* Sections 12–13 measure what three trained policies transfer.
  One 15-reading task has a unique successful path. An inequality
  rules out a necessary decision for every mixture in the proposed
  class. This obstruction explains one of 34 reachable misses.
* Sections 14–15 give a deterministic alternative and compare
  sufficient depths with certified minima. The cubic cost covers
  planning after computing the input geometry. Checking the joint
  error cube is an additional exponential computation.

The two sharp jumps and the deterministic guarantee came from analysis
of failed designs. The experiments do not establish cumulative algorithm
invention in the weights. See [the public protocols](../../docs/reproduction.md)
and the [independent review with corrections](../../reviews/precision-disposition.md).

## Compile

Unpack either archive into an empty directory. Both contain the
same main TeX file and six vector PDF figures. From that directory run

    pdflatex -halt-on-error precision.tex
    pdflatex -halt-on-error precision.tex
    pdflatex -halt-on-error precision.tex

The bibliography is inline. No shell escape, external fonts, network
or experiment run is required. The compact archive follows
[arXiv's TeX guidance](https://info.arxiv.org/help/submit_tex.html).
It omits the compiled article and temporary files. This is an
unsubmitted manuscript without named authors. Author information
and any submission decision remain with the researchers.

## Check the proofs offline

In the larger archive, move into `anc/`. Use Python 3.12, a POSIX shell
and `cmp`. The quick checks use only the Python standard library.

    cd anc
    sh tools/audit-precision.sh quick
    sh tools/audit-precision.sh full

The second pass includes the first. It checks 2,054 exact designs,
3,072 phase records (including unresolved cases), 118 band proofs,
136 compressed designs and 4,060 guarantees. Panels overlap. See
[checks.txt](checks.txt) for individual commands and scope. In the
complete repository the same commands run from the project root
without `cd anc`. For an additional check against the raw trial
records, run

    python3 -I verification/table_checks.py --docs docs \
        --paper paper/precision/precision.tex --out build/tables.json
    cmp build/tables.json results/precision-tables.json

## Regenerate the figures and archives

In the complete checkout, install the [verification dependencies](../../requirements-verify.txt)
and Matplotlib 3.11.2. Run from the project root.

    python3 paper/precision/figures.py
    python3 -I tools/bundle.py --precision-tex --out build/arxiv.zip
    python3 -I tools/bundle.py --precision-only --out build/source.zip

The [figure script](figures.py) reads machine reports. The [inventory](kit.txt)
lists ancillary inputs. Compare unpacked files if differences in zlib
or the graphics stack change the archive bytes.
