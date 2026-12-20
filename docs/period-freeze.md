# Compact determinant search protocol

This prospective comparison follows the [question and development
disclosures](periodic-plan.md). The [proof](periodic.md) supplies the
construction, the certificate, and two alternatives. Training seeks
a search procedure that fills in the construction. Nothing in this
experiment can establish that the actor invented the theorem.

## Representation

Let p be an odd prime, $h=(p-1)/2$ and $\pi$ a permutation of the p
indices. We choose a list of p intercepts $b_a$ in $0,\ldots,p-1$.
The representative at index i in row a is

$$
  A_{ai}=i+p\,\mathbf1\{(a\pi(i)+b_a)\bmod p>i\}.
$$

The first row always consists of p consecutive integers in some
order. Every representative lies between zero and $2p-2$. In the
identity representation the formula is the sum of residues in
the initial plan. The new representation permutes inputs of the
affine map while keeping their output residues fixed. This changes
the edit table. The same squared-increment requirement holds.

Each proposed algorithm is the product of all p determinants from
the selected rows. A successful formula has maximum step at most
$2p-2$ and order $p^2(p-1)/2$ before taking even powers. The averaged
construction has order $p^3(p-1)/2$. The unrestricted signed
construction has the former order but can require longer steps.
The order comparison is for the building block. It implies no
gain in finite-order accuracy by itself.

## What a policy can do

Let $S_t$ be the sum of squared cyclic differences at lag t, for
$t=1,\ldots,h$. Use the integer residual $r_t=S_t/(2p^2)$, whose
integrality follows from the expansion in the proof. A common
constant is immaterial. Store $x_i=r_i-r_h$ for $i<h$. Success is
exactly $x=0$. The integer energy is
$E=h\sum_i x_i^2-(\sum_i x_i)^2$. Each round generates the
$(p-1)^2$ edits changing one nonconstant-index row to a different
intercept. Row zero stays fixed. Charge the entire round, including
equivalent and temporarily forbidden proposals. Ignore a change with
no effect on x. Block the last two edited rows on subsequent rounds.
An immediately successful edit can always be taken. Break ties by
the same pseudorandom affine ordering of edit indices. All searches
begin with the same sampled intercepts, have no external memory
except their own internal history and receive the same opportunity
to recognize a solution.

A score ranks a proposed change v by
$2x^\top A v+v^\top Bv$, with lower better. The quadratic forms
are built from the covariance of the centered row options, computed
from the input before search. Discard the common constant axis,
scale the eigenvalues to mean one and give the axes weights
$\lambda^{-\alpha}$ for $\alpha=0,1/2,1$. The second form is a
multiple of the first, or can be chosen separately by a fitted
inverse policy. The formula uses the top-left principal submatrix
in difference coordinates, divided by twice the mean nonconstant
eigenvalue before normalization. Round both matrices after scaling
by $2^{18}$. The actor must decide before inspecting the consequences
of the next step. Each selected edit is checked with integer arithmetic.

## Learning and falsification

Development used identity representations through 31. A preliminary
solver without the final tie and aspiration rules sometimes favored
an inverse teacher. With the final integer comparison at 31 the
teacher solved 34 of 40 development starts and an adaptive control
solved 37. This motivated training from complete trial outcomes.
A second pilot at that size favored frequent selection of the
ordinary quadratic score. We include it as a direct control.

The [feedback policy](../algofoundry/period_rl.py) has 252 parameters.
Its input is the bin of the squared residual scale and the duration
of stagnation. The latter distinguishes a record, one step, two
through four, and five or more steps without a record. The former
uses E divided by $2h$ times the covariance trace in the denominator,
i.e. $E/(2h\,\mathrm{tr}(C))$, with upper cutoffs $2^{-2},\ldots,2^8$
and a last overflow bin. A tanh layer of width 16 feeds a softmax
over 12 actions. The probabilities are converted to cumulative
thresholds on $2^{31}$ outcomes. The updates use the continuous
softmax derivative and ignore this small rounding.

Train at seeds 101, 211, 307, 401 and 503. In each of three stages
take 128 gradient steps at periods from (11, 13, 17), (19, 23)
and (29, 31). In later stages choose earlier periods with probability
0.2. At each step four starts have three independent action streams
each and a cap of $2p$ rounds. The reward is one for success plus
the fraction of rounds unused. Subtract the mean of the other two
returns at the same start. Multiply by the gradient of the trajectory
log probability, average and perform Adam ascent. Save weights before
training and after every stage. Publish the final seed-101 policy
regardless of the outcome.

Include repeated early periods, recent periods alone, a shuffle of
the same indexed episodes and a broken assignment of the advantage
to another start. A static control averages the final policy over
the frequencies of its training states and uses that distribution at
every step. The [inverse teacher](../algofoundry/train_period.py)
instead trains an 82-parameter metric by hiding random edits to an
attainable target and predicting an edit back toward it. Each batch
has 64 examples and 24 sampled proposals each. Its target need not
be flat. Its training cost differs from real solver training.

Test all 12 choices as fixed alternatives. They include a random
move, six quadratic penalties, three square-root preconditioners and
two inverse preconditioners. Include exact integer squared energy
without metric rounding, a uniform mixture, a fixed reactive rule
and an adaptive search with variable tabu tenure and periodic
random moves after stagnation. Each of these has identical
per-start limits. No language agent comparison or hardware parity
claim is implied by counting proposals.

## Held-out evaluation

After this complete public freeze, take the primes 37, 41, 43, 47,
53, 59, 61 and 67. Evaluate both identity and permuted inputs at
each, with six random starts per input. Seed permutations, starts,
tie ordering, action draws and execution order by the public freeze
revision and case identity. All actors have the same $3p$ rounds.
Stop at the first exact certificate or the cap. No transfer between
starts, no best-seed selection and no test-time weight changes.
A resumed run must use the identical input manifest. Report any
correction separately from this freeze.

The primary endpoint is the number of successful starts at each
representation. Break ties by total single-row proposals charged,
including failures at cap. Report both quantities, per-period counts,
each of five seeds, and measured preparation, validation and kernel
time. A robust improvement requires the final policy to beat its own
initial and first-stage policy at both representations for all seeds.
A stronger claim about accumulating experience additionally requires
the same comparisons against recent-only, repeated and shuffled
experience. A state-feedback claim additionally requires beating
the static control. Report the best fixed alternative even if a
weaker method would make the result look better.

A successful output must reconstruct the representatives and satisfy
all integer equalities, step bounds, and the consecutive-row requirement.
Retain action histories for failures. The synthesis claim is limited to
this domain, these periods, and this sufficient condition. The experiment
does not test whether compact constructions exist at every prime.
