# Can experience shorten a certified stencil generator?

This is a new exploratory question prompted by the
[width-free argument](periodic.md). It is separate from the
[preregistered neural panel](guard-freeze.md), which was already
running when we noticed the period-three obstruction. All analytic
constructions in that argument are researcher-provided.

## What is supplied

A lifted determinant is any list of p representatives, one from
each residue. A consecutive copy enforces the correct exact maximum
set. For $p\ge5$ the aim is to synthesize p such lists with all the squared
increments $S_t$ identical and no step exceeding $2p-2$. This
guarantees an equally curved block of smaller order than the
analytic construction based on independent representatives. It
does not imply global minimality of the stencil or an improvement
at each finite order. An exact integer verifier must accept the
certificate. The least possible count p here is relative to the
explicit squared-increment condition.

Two human controls solve different parts of this problem. Averaging
over independently lifted residues achieves small steps at a larger
block order. Two signed shifts per lift reach the proven minimum
number of lifts with potentially large steps. The challenge is to
obtain both bounds at once. Prior exploration included numerical
samples of log moduli for a different family of step histograms up
to p equal to 97. Those histograms have no certified lift realization.
They cannot count as solutions.

## Learning question and exposed examples

One allowed parameterization uses a slope a and an intercept b.
Representative i is the sum of the least nonnegative residues of
$ai+b$ and $(1-a)i-b$. One copy per slope and an intercept chosen
for each always yields legal rows and includes consecutive rows.
This is a strict subset of the allowed lifts. Before this note,
constant intercepts were tried at 5, 7, 11, 13, 17, 19, 23, 29, 31.
They worked at five. We also enumerated distinct increment choices
at five and seven, which both have solutions. These are development
observations. We have no right to call these periods unseen.

Develop a policy or synthesis algorithm that maps the observed
effects of smaller candidate edits to choices at larger sizes. Train
only on smaller instances. Check its generalization against the
starting point, an analytic choice, deterministic improvement
search, adaptive randomized search, and a loss of informative
experience. Preserve the preexisting analytic controls and pursue
any explicit law the search suggests. If a simple law or a conventional
method works better, report that directly. Freeze the actual actor,
test ranges, limits, controls, cost units and acceptance criteria before
scoring a new panel. This study has a different objective from general
language-model code invention.
