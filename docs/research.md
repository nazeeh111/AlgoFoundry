# Can one synthesis experience change another?

Survey and prior-art check, updated 29 December 2026. This is a targeted account
of public evidence indexed by the search date. Preprints below are
identified by their arXiv records. Inclusion does not imply independent
confirmation of their experimental claims. Searches covered algorithm
discovery, model fine-tuning from search traces, neural execution,
machine teaching, arithmetic circuit complexity, graph aggregation,
stencil reuse, cactus independent sets and restrictions of anonymous
message passing. The update also covers recovery formulas, fixed-point
coefficients, feedback rounding and experimental agents. The search
cannot establish priority or exhaust unindexed work.

## The question left open

Search, retrieval and updating weights can all raise the score on a
future problem. A successful solution alone rarely tells us which
reusable principle the weights acquired. Even observing positive average
transfer may admit two compatible policies, one correct at every size and
one failing at the next structural change. We chose a setting where this
ambiguity could itself be measured. We can synthesize an adversarial
problem, compute the exact loss of an irrevocable choice, and ask when
source outcomes rule out *every* failing priority in a specified class.

The first hypothesis concerned learned aversion to collisions. In a
translated filter one reuse can destroy others. Could experience with
which collisions matter allow a network to make better choices across a
geometry and channel shift with fewer trials? This hypothesis drove the
locked test. The early success and later loss of a forest guarantee
motivated the different, narrower teaching question.

## What earlier systems establish

| Mechanism | Relevant work | Consequence for this experiment |
|---|---|---|
| Learn an algorithm search policy | [AlphaTensor](https://doi.org/10.1038/s41586-022-05172-4) turns matrix multiplication into decomposition decisions. [AlphaDev](https://doi.org/10.1038/s41586-023-06004-9) treats instruction sequences as actions. | Define a legal move and charge for it. Measure arithmetic and wall or CPU time separately. |
| Model-guided program evolution | [FunSearch](https://doi.org/10.1038/s41586-023-06924-6) retains selected code. [AlphaEvolve](https://arxiv.org/abs/2506.13131) combines model edits with execution, and [Georgiev et al.](https://arxiv.org/abs/2511.02864) study it across mathematical problems. | Give the frozen actor one program before permitting a second, resource-matched search panel. Do not infer a change in weights from a better population. |
| Neural synthesis and abstraction | [DeepCoder](https://arxiv.org/abs/1611.01989) predicts program properties to guide search. [DreamCoder](https://arxiv.org/abs/2006.08381) learns a library and a search policy. | Log the difference between a grammar, a compiled score table, learned parameters and a proposed new observation. |
| Verification and formal reasoning | [AlphaProof](https://doi.org/10.1038/s41586-025-09833-y) couples reinforcement learning and formal proof search. [CircuitBuilder](https://arxiv.org/abs/2603.17075) studies polynomial circuit construction using reinforcement learning. | Check every coefficient independently and distinguish an equivalent program from a proof that no shorter one is possible. The later [Lean formalization](../formal/README.md) covers the two-junction transfer implication. Other mathematical arguments are given in writing. |
| Explicit self-modification | [Darwin Gödel Machine](https://arxiv.org/abs/2505.22954) and [Hyperagents](https://arxiv.org/abs/2603.19461) investigate changes to agents and their improvement process. | Changes to the discovery engine must be disclosed independently of improvements to a fixed actor. |

The closest large-model precedent is [Evolution Fine-Tuning](https://arxiv.org/abs/2606.29082).
The authors report learning across 371 tasks from 156,000 trajectories
with 2B–9B open models, including improvements on 22 held-out tasks.
That precludes framing cross-task learning from evolution itself as a
new idea. [Learning to Discover at Test Time](https://arxiv.org/abs/2601.16175)
uses feedback specific to the target. [HarnessTTT](https://arxiv.org/abs/2610.17370)
trains the procedure that configures a frozen executor.
[AGAR](https://arxiv.org/abs/2610.09215) models search control as a
decision process. [AlgoEvo](https://arxiv.org/abs/2609.15820),
[MLEvolve](https://arxiv.org/abs/2606.06473) and
[ε-MemEvo](https://arxiv.org/abs/2608.12522) study agentic search or
explicit reuse of past experience. [EvoDRL](https://arxiv.org/abs/2612.24603)
examines a different, contextual-decision task with distillation from
evolving model portfolios. Their mechanisms are useful alternatives.
We test a much smaller policy without a program archive at inference,
and expose exactly which external information the later learner uses.

### What would count as learning to improve?

A preprint by [Surina et al.](https://arxiv.org/abs/2612.06167) makes
a useful distinction between the system being changed and the system
choosing the change. In their study, improvements to a harness did not
consistently transfer to making better edits to common targets. They
also report sensitivity to a prompt control. For our experiment this
suggests pairing all checkpoints on the same public terminal row, with
the same cost for purchasing another observation. The deployed program
can be excellent even when the next discovery is no easier.

[PACEvolve++](https://arxiv.org/abs/2605.07039) studies how to train
an advisor within a search. [MetaEvolve](https://arxiv.org/abs/2607.21971)
uses coding trajectories with measured feedback to train multi-round
improvement behavior. [AgenticEvolve](https://arxiv.org/abs/2610.31326)
gives persistent agents room to run their own experiments, including
a comparison disabling this analysis. These alternatives motivate
separate costs for fitting a policy, adapting on one instance and
executing the synthesized algorithm. A small policy that selects a
measurement from known alternatives cannot establish results for
unrestricted program editing or general-purpose scientific agents.

For the signed sensor problem, the
[Pascal transform algorithms of Potter and Duraiswami](https://arxiv.org/abs/1711.08453)
address stable multiplication and inversion. Our
[ratio study](ratio-study.md) concerns the identity of the winner under
coefficient changes with exact subsequent arithmetic. The
[two-read result](endpoint.md) relies on classical divisibility and
digit counts, covered by [Rowland](https://arxiv.org/abs/1001.1783).
[Bhandari, Krahmer and Raskar](https://arxiv.org/abs/1905.03901)
address reconstruction from folded observations in a different signal
model. Our narrower question is when a pair of observed vectors suffices
to identify one active coordinate, even when the other terms of a
bounded integer signal have not been reconstructed.

### What persists after removing the archive?

Three recent preprints make different changes to what is available on
the next attempt. [Rui Zhang et al.](https://arxiv.org/abs/2612.32345)
use memory of previous branches and update the way proposals are
reviewed. [Ota, Osa and Harada](https://arxiv.org/abs/2606.28747)
extract lemmas during proof search and study their usefulness to later
solvers. [Shuhan Zhang et al.](https://arxiv.org/abs/2612.36306)
report that extra, accurate diagnostic feedback can sometimes narrow
exploration. In the last case even a better description of an error can
be a poor intervention on the subsequent sequence of experiments.

A useful comparison fixes the information returned by an experiment,
the available algorithm class, the tie rule and the stopping certificate.
One can then vary only the method that picks the next experiment. The
[air study](air-results.md) holds these fixed for single purchases. Its
comparison against adaptive refitting failed. That result motivated a
different input to the selector, the extent to which **all current
optimizers would use a particular test**. Introducing that measurement
is a design change. Isolating learning requires a comparison with the
fixed measurement alone, followed by tests of the learned interactions.

### What is known about updating many decisions at once?

[Seung, Opper and Sompolinsky](https://doi.org/10.1145/130385.130417)
use committee disagreement for query selection. Our counted event is
whether a provisional policy would *use* a particular test. No committee
member predicts its label. Counts on opposite sides of a cut multiply.
This is an instance of a longer tradition of sharing work across many
queries. [Darwiche](https://arxiv.org/abs/1301.3847) computes inference
quantities through differentiation. [Eisner](https://www.cs.jhu.edu/~jason/papers/eisner.spnlp16.pdf)
explains the connection between outside quantities and reverse
differentiation. [Kohli and Torr](https://www.robots.ox.ac.uk/~phst/Papers/ECCV2006/MinMarginals.pdf)
reuse graph cut calculations to obtain constrained optima, and
[Lange and Swoboda](https://proceedings.mlr.press/v139/lange21a.html)
compute conditional costs on decision diagrams.

The [two-level identity](committee.md) concerns a change to the loss
of a policy, with a specific possible two-unit jump when its retry has
already failed. Its purpose is to price a counterfactual **exactly** in
a small finite class. It establishes no optimality guarantee for the
resulting order of queries. In particular the marginal value of a
rejection can *increase*. On one row let the legal pairs be $(a,b)$
and $(b,a)$. Revealing that $a$ fails leaves the minimum zero. If $b$
has already failed, revealing the same fact raises the minimum from
zero to two. Thus even the deterministic gain of this objective fails
diminishing returns. Guarantees based on
[adaptive submodularity](https://arxiv.org/abs/1003.3967) would need
separate hypotheses and a specified stochastic objective.

### Tied predictors and changing the training order

[Marx, Calmon and Ustun](https://proceedings.mlr.press/v119/marx20a.html)
measure how models with similar training performance can disagree at
prediction time. [ArborEnum](https://arxiv.org/abs/2608.04310) studies
enumeration of near-optimal decision trees with continuous features.
[Haghighat, Anahideh and Rudin](https://arxiv.org/abs/2601.09071)
consider ways of reducing disagreement. These are relevant to the
[filter analysis](instrument-reach.md), which asks a different question.
After grouping rules by their held-out failures, can *any* permissible
ordering of proposals pass a specified test? A shared failure of all
reachable proposals survives every change in their ordering.

[Yang et al.](https://arxiv.org/abs/2606.25178) study how training on one
domain affects other domains when choosing the next training examples.
In the [chronology control](committee.md) we can reverse the apparent
benefit of an ordering by changing the evaluation population. The
chronological fit cost less on its exposed history. The mixed ordering
bought 186 fewer judgments on the [new layouts](tiles-results.md).

[RSI-Compass](https://arxiv.org/abs/2612.18769) treats improvement of a
research system as an evaluation target.
[Recursive Autonomous Science](https://arxiv.org/abs/2612.33746)
changes planning and modeling procedures between campaigns. For our
experiments this distinction matters. An investigator changing the
space of allowed programs after observing a failure has added information.
One must compare the earlier and later weights on the **same** new space
before attributing any improvement there to the updates.

### Space, padding and lower sets

[Ahrens, Xu and Schiefer](https://people.csail.mit.edu/hjxu/papers/phil-web.pdf)
estimate fill for candidate blocking choices on sparse matrices and tensors.
[Ahrens and Boman](https://arxiv.org/abs/2005.12414v2) study optimal
partitions in a variable-block representation. [Cohen and Migliorati](https://arxiv.org/abs/1612.06690)
explain the role of lower sets in polynomial approximation. Our
[space theorem](../paper/space/) concerns one global tile shape on a
lower set, a hard directory limit and a power-of-two slot budget.
It quantifies exactly how much extra space an optimal dyadic redesign
can require. We found no equivalent theorem in this targeted search.
Priority beyond the sources checked remains open.

## Why a graph and a certificate

- [Dai et al.](https://arxiv.org/abs/1704.01665) study graph combinatorial
  optimization with learned policies. [Angelini and Ricci-Tersenghi](https://arxiv.org/abs/2206.13211)
  and [Wu, Zhao and Arora](https://arxiv.org/abs/2502.03669) demonstrate
  the importance of classical controls for independent set. This led
  us to include a degree rule, its natural tie-break, an exact solver
  where available, and search budgets charged even for simulated actions.
- [Xu et al.](https://arxiv.org/abs/1810.00826) characterize graph-network
  expressivity through neighborhood aggregation. The equitable-partition
  induction is standard. Our obstruction adds an incompatible optimal
  first move in **every** class of a realizable sparse operator.
- [Fetrat Qharabagh et al.](https://proceedings.mlr.press/v306/fetrat-qharabagh26a.html)
  analyze exact learning from local instructions. [Wittig et al.](https://proceedings.mlr.press/v306/wittig26a.html)
  give conditions for learned execution on larger inputs. Our labels
  instead identify possible optimal completions. Many distinct programs
  and scores may satisfy them.
- [Sälzer and Lange](https://arxiv.org/abs/2206.05070) and
  [Sälzer](https://arxiv.org/abs/2611.32595) highlight the difficulty
  of general verification of message-passing models. This motivates
  specializing to finite signatures and an explicit input class.
- [Goldman and Kearns](https://doi.org/10.1006/jcss.1995.1003) study
  teaching complexity. [Brown and Niekum](https://arxiv.org/abs/1805.07687)
  turn demonstrations into constraints in inverse reinforcement learning.
  Our teaching unit is an entire labeling of first commitments on one
  filter. It is a stronger query than one binary label. Our conclusion
  characterizes membership in a class of correct policies, with no need
  to recover a unique reward or policy.

The question about extrapolating a stopping rule also relates to
[Hou et al.](https://proceedings.mlr.press/v267/hou25a.html), who
decompose longer tasks into machine-like steps. Our question concerns
how large a diagnostic graph must be to distinguish convergence from
a bounded number of such steps. In the [restricted language](horizon.md)
we obtain different leading constants for two and three examples.
Changing the integer weight bound to arbitrary reals also changes
the leading constant for two examples. The disagreement strategy
itself belongs to the long-established family of
[committee methods](https://cdn.aaai.org/AAAI/1997/AAAI97-168.pdf).

## What is classical, and the specific claims at issue

[Chi and Cong](https://doi.org/10.1109/DAC18072.2020.9218680) already
optimize stencil reuse using repeated arithmetic patterns. [Jia et
al.](https://arxiv.org/abs/1906.03707) exploit overlapping graph
neighborhoods. Garey and Johnson's Ensemble Computation (PO9, 1979)
establishes the classical matrix difficulty. [Fiege et al.](https://arxiv.org/abs/2612.02080)
study shift-addition and subtraction for constants, with a different
notion of shift from translating independent samples on a lattice.
[Hopcroft and Karp](https://doi.org/10.1137/0202019) supply the matching
algorithm, and König's theorem supplies the cover duality. [Das](https://camo.ici.ro/journal/vol12/v12b9.pdf)
gives exact end-block methods on cacti. The safe end-cycle rule recovered
by symbolic search is a rediscovery. The adaptive and tree-search
comparators are local implementations inspired by
[Rosin](https://ijcai.org/proceedings/2011/115) and
[Kocsis and Szepesvári](https://doi.org/10.1007/11871842_29).

The contributions to check are the cost-preserving scalar embedding,
the packing characterization under linear intersections, the
arbitrary-depth anonymous obstruction, an exact and sharp finite test
for arbitrary priorities with a specified bit, and two complete
first-move tests that characterize success for four real coefficients
in the supplied vocabulary. The literature search did not identify
these particular statements. Equivalent results may exist under different
terminology. The release makes no claim to have invented independent
set on cacti, machine teaching, shift reuse or a generally superior
optimization algorithm.

## Resource choices

The decisive failures were information restrictions that extra parameters
cannot cure under the same anonymous inputs. A 473-value model allowed
five runs, four paired controls per run, exhaustive numerical checking of
local execution order and independent CPU reproduction. This has greater
diagnostic value for this question than an uncontrolled large-model run.
We did not establish a parameter scaling law.

We checked free [Google Colab](https://research.google.com/colaboratory/intl/en-GB/faq.html)
capacity, the [TPU Research Cloud](https://sites.research.google/trc/)
application route and [Hugging Face Spaces](https://huggingface.co/docs/hub/spaces-overview).
Free accelerator access is quota-dependent or requires program access.
The research fits a local CPU and the demo needs only static hosting.
No application, hosted job, identity registration, granted credit or
charge was required for the experiments.

## Teaching an experiment selector

[Query by committee](https://doi.org/10.1145/130385.130417) is an
established active learning principle. Learning which examples to
acquire is also established. See [Konyushkova, Sznitman and Fua
on data-driven selection](https://arxiv.org/abs/1703.03365) and
[transfer of acquisition strategies](https://arxiv.org/abs/1810.04114).
[Learning tree languages with queries](https://doi.org/10.1016/j.tcs.2007.03.038)
and [adaptive message passing](https://proceedings.mlr.press/v306/sun26e.html)
are related approaches. [Augmenting AlphaEvolve with research](https://arxiv.org/abs/2510.06056)
addresses external evidence available during a search.

The learned two-state recurrence specializes the familiar tree
dynamic program for independent sets. [Sanghavi, Shah and Willsky](https://doi.org/10.1109/TIT.2009.2030448)
study message passing for the more general weighted problem.
The relationship of perfect matchings with vertices common to all
maximum independent sets is classical. See [Levit and Mandrescu on
trees](https://arxiv.org/abs/math/0008009) and their [graph-core
algorithm](https://arxiv.org/abs/1102.1141). The claims to examine here
are the matched teaching instances, the exact query-value reduction
for this student and the information bound under permutations of the
vote columns. The search did not establish priority for these claims.
The matching alternative has the same accuracy and is faster given
the link lists. A compiler that already knows the solution could
skip the acquisition task.

## Transfer through a failed comparison

The second paper's [transfer study](edits.md) has close methodological
precedents. [Wu et al.](https://arxiv.org/abs/2010.02037) use conditional
negative sampling. [Zhang et al.](https://arxiv.org/abs/2402.11816)
use earlier representations to constrain later negatives in multi-stage
contrastive learning. [Qiu et al.](https://arxiv.org/abs/2006.09963)
study graph contrastive pretraining. We do not claim to introduce
these strategies. Here the earlier internal histogram induces a
specific equivalence relation. We can prove which of 24 transitions
can make **any** new distinction and show the implication for all finite
forests. The proof depends on the final reduction being associative,
commutative and Boolean. Even a modest extension to reading the count
itself breaks the implication. Selecting the second distinct score
also works in the recorded experiment.

The new [index](index.md) uses known static and dynamic components.
[Tassa](https://arxiv.org/abs/1107.4711) studies the related question
of membership in some maximum matching of a bipartite graph.
[Jia et al.](https://arxiv.org/abs/1906.03707) and
[Porter and Wootters](https://arxiv.org/abs/2102.01730) study sharing
across graph computations. [Alstrup et al.](https://arxiv.org/abs/cs/0310065)
provide a general dynamic-tree framework. [Choudhary, Kumar and Saggi](https://arxiv.org/abs/2609.01283)
study arbitrary batches of changes in more general sensitivity problems.
[Bender and Farach-Colton](https://www3.cs.stonybrook.edu/~bender/newpub/BenderFa00-lca.pdf)
supply the range-minimum construction and [the USACO Guide](https://usaco.guide/plat/VT)
describes the standard virtual-tree compression. The specialized contribution
to examine is the cancellation of signed changes on a precomputed run,
including across multi-child junctions, and its connection to the learned
state table. Our tests are confined to static tree queries. We have not
established priority or a performance lead over other sensitivity oracles.

## Static changes to a Boolean-state program

The [general index](binary.md) concerns a static base forest, independent
batches of removals and a sum of vertex contributions. [Acar et al.](https://doi.org/10.4230/LIPIcs.ESA.2020.2)
study change propagation for parallel batch-dynamic trees. [Amarilli et
al.](https://doi.org/10.4230/LIPIcs.MFCS.2025.8) study regular tree
language membership under relabeling. These are different interfaces.
The elementary observation we exploit is that a changed Boolean has
a unique alternative value. This permits an additive prefix table even
at vertices of unbounded degree, provided a local state depends on
arity and one-count and the state and cost functions take constant time.
The sorted-input construction is a specialization of virtual trees.
We have not established a new best bound in general dynamic tree
evaluation. [Dong and Qin](https://arxiv.org/abs/2611.23907) study the
risk of insensitivity to answer-changing graph edits. Our fidelity
control requires reproducing errors as well as successes of all
candidate programs.

## How many experiments, and of what order?

The [measurement study](../paper/experiments/README.md) uses observable
root-gluing rank. [Lovász](https://arxiv.org/abs/math/0408232) develops
the connection between such matrices and graph algebras.
[Labai and Makowsky](https://arxiv.org/abs/1606.04056) study exact
learning for partition functions. [Kiefer, Marušić and Worrell](https://arxiv.org/abs/1410.5352)
treat minimization of multiplicity tree automata. [Marušić and Worrell](https://www.jmlr.org/papers/v16/marusic15a.html)
already discuss exponential counterexamples and compact representations.
Our sharp recurrence concerns an additive unrooted class with deletion
differences. Its rank-three form specializes classical subtree statistics
from [Chaudhary and Gordon](https://doi.org/10.1002/jgt.3190150308) and
[Martin, Morin and Wagner](https://arxiv.org/abs/math/0609339).

[Dell, Grohe and Rattan](https://arxiv.org/abs/1802.08876) relate
tree homomorphism counts to color refinement. [Seppelt](https://doi.org/10.4230/LIPIcs.MFCS.2024.82)
studies decision problems over test families. The recent lower bound of
[Lichter and Vinall-Smeeth](https://arxiv.org/abs/2611.03579) starts at
treewidth parameter three. The [uncolored upper-bound statement](https://laxarchive.org/lax-119563/Lax119563.UncoloredWitnessUpperBound.html)
in the Lax archive starts at two. Our graph pair has an exact first
tree test and works on connected uncolored hosts of degree at most
three. We have not established priority or the optimal exponential base.

The fitted expression is a classical moment recurrence. Related work
on [minimal sampling](https://arxiv.org/abs/1610.06329),
[universal interpolation](https://arxiv.org/abs/1603.03944),
[finite-rank Hankel operators](https://arxiv.org/abs/1805.08494) and
[decomposition from moments](https://arxiv.org/abs/1609.05720) makes
an analytic competitor essential. [SINDy-PI](https://arxiv.org/abs/2004.02322)
motivates an explicit sparse control. A six-term hindsight language
identified the same ratio much sooner than the general learner.

Two December 2026 preprints are relevant to claims about autonomous
discovery. [Fu et al.](https://arxiv.org/abs/2612.26017) study how
trial evidence affects later choices under a budget. [Xing et al.](https://arxiv.org/abs/2612.00750)
use multiple proposals and independent reviews. Our unit of comparison
is a measured scalar answer. The restricted system allows direct
counterexamples and weight replacement while holding those answers
fixed. The experiment includes no matched external frontier agent.

## Exact filters and learned proposals

There are two different questions about the value of an additional
experiment. Can it teach the policy to make a different decision?
Is that decision even representable? The [precision manuscript](../paper/precision/)
separates these on finite problems for which every leaf can be costed.
An early fit transferred parts of a decision rule. A negative
result about all possible rounding orders prompted a new action.
That subsequent policy also had a provable blind spot. Its one
structural miss explains little of its aggregate shortfall.

### Prior exact and approximate constructions

[Ettehad and Foucart](https://foucart.github.io/publi/OR_Uncertainty_v2.pdf)
study optimal recovery under observation errors. [Meer and Weiss](https://sites.rutgers.edu/peter-meer/wp-content/uploads/sites/69/2018/12/meeredge92.pdf)
analyze polynomial response constraints for differentiation filters.
[Davydov and Schaback](https://arxiv.org/abs/1611.05001) minimize
absolute seminorms under polynomial exactness. The real optimum in
our work is a classical benchmark. [Kodek](https://laps.fri.uni-lj.si/~duke/HPpapers/dsp13.pdf)
studies finite word lengths for FIR design. Here the coefficients
must have one common dyadic denominator. We let the degree of exactness
rise with sample count, fix a single gap and bound worst-case amplification
relative to the real optimum. These restrictions determine which
arithmetic phases can occur. A frequency-response target would
define a different problem.

The normal limit has precedents in [Krawtchouk asymptotics](https://arxiv.org/abs/1508.07421).
The [phase comparison](missing-law.md) needs a bound on the expected
absolute value of a moving quadratic. Its proof uses regularity
bounds from [Stein's method](https://arxiv.org/abs/1109.1880).
The [short positive approximation](compressed-objective.md) uses
the [Chu–Vandermonde identity](https://dlmf.nist.gov/15.4#ii)
and a degree-two instance of [hypercontractivity](https://arxiv.org/abs/1205.4484).
The distinctive step is a single relative error guarantee for
**every** candidate, so subsequent changes in the optimizer and
moving signs are allowed. The [exact and approximate limits](compressed-results.md)
apply to a compressed specification. They supply no shortcut for
reading an arbitrary input signal.

### Choosing and correcting discrete decisions

[Learned branching](https://arxiv.org/abs/1906.01629),
[tree decision processes](https://arxiv.org/abs/2205.11107)
and [learned diving](https://proceedings.neurips.cc/paper_files/paper/2023/hash/6bbda0824bcc20749f21510fd8b28de5-Abstract-Conference.html)
motivate a test of actual search work. [Integer proof checking](https://optimization-online.org/2016/11/5740/)
motivates separating the policy from the checker. Here a certificate
can exclude the preceding gain without trusting the search order,
approximate objective or a floating-point solver's infeasibility
status.

[AdaRound](https://proceedings.mlr.press/v119/nagel20a.html),
[Optimal Brain Compression](https://arxiv.org/abs/2208.11580) and
[GPTQ](https://arxiv.org/abs/2210.17323) illustrate why one might
change rounding directions or compensate remaining entries.
[Keung et al.](https://arxiv.org/abs/2610.18139) optimize feedback
coefficients using a trace objective for a model of random errors.
The [guarantee studied here](precision-envelope.md) controls an
asymmetric worst-case absolute norm over bounded errors. The exact
planner optimizes the translated interval relaxation. Joint tests
can change the order of plans. The corrected [comparison](precision-envelope-results.md)
holds the translation rule constant.

### What improved in the discovery process?

[Wen et al.](https://arxiv.org/abs/2612.33746) separately evaluate
measurements and prediction, edit the experimental workflow and check
gains on additional runs. [Gu et al.](https://arxiv.org/abs/2612.18769)
report that gains can weaken under changes to the environment or
underlying model. Both are December 2026 preprints. Their results
motivate distinguishing improvements to the research process from
transfer inside a frozen policy interface. In this project changes
to the feedback representation, construction of new signal families
and derivations of mathematical bounds were research decisions.
Only comparisons within an unchanged protocol isolate a weight
intervention. The successive studies cannot be pooled as evidence
for an increasingly capable single agent.
