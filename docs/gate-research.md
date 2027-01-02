# How much of a discovery can the next task reuse?

Research cutoff 2 January 2027. This is a design rationale and a focused
review of the closest methods. It does not establish a priority claim.

## Where evidence of progress can disappear

[AlphaTensor](https://deepmind.google/blog/discovering-novel-algorithms-with-alphatensor/)
and [AlphaDev](https://deepmind.google/blog/alphadev-discovers-faster-sorting-algorithms/)
show the value of reinforcement learning when moves are executable
and a scoring rule is available. [FunSearch](https://deepmind.google/blog/funsearch-making-new-discoveries-in-mathematical-sciences-using-large-language-models/)
and [AlphaEvolve](https://arxiv.org/abs/2506.13131) extend the design
space to source programs. [DeepCoder](https://arxiv.org/abs/1611.01989)
learns to prioritize search and [DreamCoder](https://arxiv.org/abs/2006.08381)
learns reusable programs. Each suggests a different way a new task
could become easier. A search can start in a better place, take more
informative steps or acquire an operation that changes its reachable
solutions.

New work separates parts of this question. [Evolution Fine-Tuning](https://arxiv.org/abs/2606.29082)
reports gains on held-out tasks from learning evolutionary trajectories.
[MUSEA](https://arxiv.org/abs/2612.32345) and
[AlgoEvo](https://arxiv.org/abs/2609.15820) study reuse during search,
including stored experience. [Waiting for Gödel](https://arxiv.org/abs/2612.06167)
tests improved editors on common targets, illustrating the danger of
crediting a better final artifact to better editing ability.
[Feedback Is Not a Free Lunch](https://arxiv.org/abs/2612.36306)
finds that additional diagnostics can narrow exploration.
[DiscoGen](https://arxiv.org/abs/2603.17863) studies procedural tasks.
[Agentic Algorithm Design](https://arxiv.org/abs/2610.35595) connects
proposed algorithms with formal runtime arguments. Several of these
reports are recent preprints.

**The question we can test exactly is which changes in the weights
expand what search can achieve.** An early improvement can be entirely
due to a good first guess. An apparent advantage at a small budget
can disappear when both searches finish. A large program archive can
make a policy look effective through reuse of stored cases. We want
to measure all three effects with a verifier strong enough to disprove
an attractive explanation.

## A numerical problem with an exhaustive end point

A neural activation is familiar, but “give the correct answer for
every input” is a demanding specification. [SiLU](https://arxiv.org/abs/1702.03118),
[exact GELU](https://arxiv.org/abs/1606.08415) and
[Mish](https://arxiv.org/abs/1908.08681) each multiply their input
by a smooth gate. One can generate a complete 16-bit table and look
up each answer. That costs 128 KiB per function and format with
two-byte outputs. The practical question is whether much smaller
portable integer code can keep every bit and still allow random
access. Throughput and storage can favor different methods.

Correct rounding has a substantial history.
[Lefèvre and Muller](https://www.vinc17.net/research/papers/arith15.pdf)
study difficult elementary-function inputs.
[Boldo and Melquiond](https://guillaume.melquiond.fr/doc/08-tc.pdf)
study rounding to odd. [RLibm](https://people.cs.rutgers.edu/~sn349/rlibm/),
[RLIBM-ALL](https://arxiv.org/abs/2108.06756) and
[CORE-MATH](https://core-math.gitlabpages.inria.fr/) develop correct
rounding techniques and libraries. [Vector implementations](https://arxiv.org/abs/2605.15547)
show the importance of specifying the execution platform. The
[crfix package](https://pypi.org/project/crfix/) includes directly
rounded fixed-point SiLU and GELU. Here the inputs and outputs
are floating-point words, with a changing spacing, subnormals,
signed zeros and special values. The precision question specifically
concerns rounding an exact real activation twice to nearest, ties to
even. Rounding to odd and evaluating an approximation with its own
error bound are different operations.

A second line of work studies succinct representations. [NeaTS](https://arxiv.org/abs/2412.16266)
combines nonlinear approximations and corrections for random access.
[CompressedLUT](https://arxiv.org/abs/2609.36634) exploits repeated
structure in lookup tables, including shifted relationships and
multilevel compression. We use both exact periodicity and prediction
with a packed residual. Neither general principle is new. Our question
is whether the learner can assemble a short, shared instruction set
whose effects on the *best attainable integer width* can be certified
under a fixed descriptor format. A measurement in bytes on a CPU
cannot establish an improvement in FPGA area.

Two independent computations bound the real functions. One uses
dyadic intervals and alternating series. The other uses decimal
exponentials, whose [Python 3.12 specification](https://docs.python.org/3.12/library/decimal.html#decimal.Decimal.exp)
provides nearest-even rounding, and a positive integral series.
For each input we require the two endpoints to determine the same
output. A test against ordinary system math alone would leave
systematic rounding errors undetected.

## Compute choice

The discovery workload consists mainly of short integer scans and
exact comparisons. A CPU, a C++17 compiler and Python 3.12 suffice.
The entire learned runtime dictionary uses at most 32 pairs of
16-bit instructions. The predictor of search outcomes is optional
at deployment. Development measured a substantial difference
between time charged to a process and elapsed time. Both should be
reported with the workload and environment.

We reviewed the availability conditions for
[Colab](https://research.google.com/colaboratory/faq.html),
[TPU Research Cloud](https://sites.research.google/trc/about/) and
[ZeroGPU](https://huggingface.co/docs/hub/spaces-zerogpu).
They involve variable capacity, a separate access process or usage
limits. This experiment uses existing local compute only. The
small exact search provides no evidence that a billion-parameter
fit would improve the result. No remote training job or new account
is part of the experiment.
