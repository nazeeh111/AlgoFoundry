# What does a search policy learn from a trial?

[Read the paper](evidence.pdf) · [Typesetting files](arxiv.zip) ·
[Source and verification kit](source.zip) · [Offline instructions](checks.txt)

The report studies how much of a learning run can be reconstructed
when trial records are removed. It covers finite certificates, learning
to prove prices, uncertainty across equally good training choices and
two unsuccessful tests of cumulative transfer in algorithm search.
The final appendix develops a static rectangle-sum minimum query
algorithm including multiplicity and a witness.

Run `pdflatex evidence.tex` three times here or in the extracted
typesetting archive. The larger source archive contains a focused
verification kit for the two-price and adaptive-reply results. The
full set of code, training histories and independent checks for the
other sections is in the repository.
