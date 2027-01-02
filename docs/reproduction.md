# Reproduction guide

## How one vote changes the cost of program discovery

[Read the paper](../paper/vote/vote.pdf) or download the
[offline kit](../paper/vote/source.zip). From the project root or
the kit's `anc` directory, run `python3 -IBu verification/vote_tables.py`
to check the nine numbered tables against the saved records. Run
`sh tools/check-vote-paper.sh` to repeat the training, proofs and
measurement study with Python 3.12. The [build guide](../paper/vote/checks.txt)
includes the optional interactive check and figure generation.

## Training from one comparison at a time

Run `sh tools/check-acquire.sh` with Python 3.12. This re-synthesizes
the 16-call policy in memory, verifies the upper and lower bounds,
refits all weights from the verifier alone, and compares several
alternative methods. See the [model card](../model/quiet-active.md)
and [proof](acquire.md). Fitting the discovery weights and compiling
the acquisition decisions have separate checks.

With Node.js 22 or newer, run `sh tools/check-labels.sh` to compare
the [standalone training lab](../demo/labels/) against the Python
policy on all ten instruments and three verifier orders.

## Measurement transfer

The [new measurement trial](field-evidence.md) has a frozen plan,
a seed receipt and two verifier orders. Use Python 3.12 and a POSIX
shell from the project root.

```sh
sh tools/check-field-plan.sh
sh tools/check-field.sh
python3 -IBu tools/field_lock.py
```

The first command checks development fixtures. The second refits
the model, replays 288 instruments and verifies the trial independently.
The third checks publication history and needs the full Git checkout.

To check the [retrospective priority analysis](priority.md),
run `sh tools/check-priorities.sh` after the measurement study.
This compares joint orders and training subsets on the saved tasks.
It does not record new cases.

## Seven calls with a one-call downside

Use Python 3.12 and a POSIX shell for the [guarded solver](quiet-guard.md).

```sh
sh tools/check-quiet-guard.sh
```

This includes the one-vote checks below. It also synthesizes the four
stored decisions, verifies absolute and paired costs independently,
replays both order-sensitive and order-breaking examples and tests
every surviving last-call prefix of the replay branch.

## The minimum weight change for greedy synthesis

For the [learned one-step solver](quiet-balance.md), use Python
3.12 and a POSIX shell from this checkout.

```sh
sh tools/check-quiet-balance.sh
```

The command fits the published weights, regenerates the hard
instruments, verifies the universal and greedy bounds, checks the
whole continuous boundary, enumerates the signed lessons and
replays deployments. This later study is separate from the older
paper archive below.

## Seven adaptive proposals or 75 fixed ones

The [paper](../paper/seven/seven.pdf) comes with a
[standalone offline kit](../paper/seven/source.zip). From the
repository root or the extracted `anc` directory use Python 3.12
and a POSIX shell. Set `PYTHON` to the absolute interpreter path
for the shell commands if necessary.

```sh
python3 -IBu verification/quiet_game.py
python3 -IBu verification/seven_tables.py
sh tools/check-seven-paper.sh
```

The first check proves the universal proposal bounds from the
certificates. The second binds the printed tables to the records.
The full replay retrains both models, replays the registered
comparison and checks the later analysis. It uses only the
standard library. With Node.js installed, run
`sh tools/check-seven-lab.sh` to exercise the interactive demo.
Run `python3 -IBu tools/quiet_lock.py` separately in a checkout
with the original Git history to verify registration chronology.

## Recent studies of discovery cost

Use Python 3.12 with the packages pinned in `requirements-verify.txt`,
a POSIX shell and a C++17 compiler. Set `PYTHON` to the absolute path
of the interpreter when it is outside the active environment.

```sh
python3 -I tools/discovery_weights.py
python3 -I tools/air_lock.py history
sh tools/check-trial-training.sh train
sh tools/check-trial-proofs.sh train
sh tools/check-order.sh source train
sh tools/check-order.sh pilot train
sh tools/check-order.sh study train
sh tools/check-air-certificates.sh train
sh tools/check-air-ties.sh train
python3 -I tools/air_summary.py
```

Leave out `train` to check archived runs. The full order scripts
rebuild program choices and compare them with the frozen trajectories.
The registration history command requires Git. In source archives
use `python3 -I tools/air_lock.py check`. The [study results](air-results.md)
cover the calendar, decisions, applied thresholds and tie sensitivity.

The companion [Rice paper](../paper/rice/rice.pdf) has a separate
[offline kit](../paper/rice/source.zip) with data attribution and
[standalone instructions](../paper/rice/checks.txt). The C++ full
checks exercise hundreds of millions of state IDs. The last command
repeats timing on the current host. Clock values are expected to vary.

```sh
sh tools/check-rice.sh full
sh tools/check-rice-sparse.sh full
sh tools/check-rice-sparse.sh timing
```

## Environment

The recorded system used Python 3.12.13, NumPy 2.5.5, Safetensors 0.8.0,
Apple Clang 21, C++17, Make and an ARM64 CPU. The demo test uses Node.
Install dependencies in a fresh Python environment. No model, task, data
or checkpoint is downloaded during training. Keep all commands at the
checkout root.

    git clone https://github.com/nazeeh111/AlgoFoundry.git
    cd AlgoFoundry
    git checkout main    # for historical v1.2.0 reproduction, select that tag instead
    python3 -m venv .venv
    . .venv/bin/activate
    python3 -m pip install -r requirements-verify.txt
    tools/reproduce.sh check

The check builds the two synthesis engines and table exporter. It audits
incremental pair maintenance against complete rebuilding, runs unit tests,
checks both formats of the weights, reconstructs the main statistics from
individual decisions, verifies the 191 matrices and the two engineered
teachers, validates the receipts and runs the separate JavaScript
implementation. For the small mathematical core alone, no build is
necessary.

    python3 -I verification/pair.py
    python3 -I verification/horizon.py
    python3 -I verification/four.py
    python3 -I verification/basis.py
    python3 -I verification/primary.py

## Missing-sample experiment

The [paper](../paper/precision/README.md) has a standalone verification
kit. The four commands below need just Python 3.12 from the full
checkout. The first verifies all eleven attainable depths, the next two
design and check a compressed filter at a specified width, and the last
verifies the unique feasible path and the policy obstruction.

    python3 -I verification/staircase.py
    python3 -m algofoundry.compressed 1099511628427 --out build/width.json
    python3 -I verification/compressed.py build/width.json
    python3 -I verification/marginal_limit.py

For a larger audit, `sh tools/audit-precision.sh full` checks all
four width panels and every feedback guarantee. The release retains
inconclusive tests. The 18 critical cases were new at the
[compressed freeze](compressed-plan.md) and the remaining 118 were
retrospective. See [sensitivity](sensitivity.md) for the eight signed
comparisons, and [staircase](staircase.md) for the subsequent
single-width analysis. The proof kit is a subset of the full project.

## Train and compare the signal models

`sh tools/reproduce.sh signal-check` checks the released exports,
reference proofs, exact C filters, browser solvers, aggregate reports,
paired manuscript tables and selected hard comparisons without
retraining. The [prediction guide](predict.md) also exercises the
actual Safetensors policy. To run a complete study, start in a clean
checkout with the environment above and select a mode below. Output
paths shared with other modes are intended for one writer. Use a
fresh checkout for a new run. With a second environment for the
optional optimizer, set `PYTHON_NUMERIC` to its absolute interpreter.

| Mode after `sh tools/reproduce.sh` | What is regenerated |
|---|---|
| `scans` | Learn a counting rule, reverse it, search for graph pairs and check witnesses |
| `guards` | Fit the failed-construction policy and replay the derivative shift |
| `period` | Refit the compact-product policy and test the representation change |
| `precision` | Rebuild the enumeration baseline, 338-weight section models, 60 test grids and minimum proofs |
| `rounding` | Regenerate the 414-weight policies, controls, 210 test grids, agent search and full ordering oracle |
| `pilots` | Rebuild the early ordering experiments separately |
| `widths` | Generate 2,054 full-row proofs |
| `windows` | Regenerate the 3,072 phase and 118 band cases |
| `compressed` | Generate the 136 short polynomial proofs and compare every case |
| `sensitivity` | Recompute signed profiles, the fixed contrast and the eleven depths |
| `envelope` | Generate and check 290 grids with 14 deterministic guarantees each |
| `marginal-fit` | Train 60 fits including the released 32 weights, compare exports and run the small fixture |
| `marginal` | Include `marginal-fit`, then replay all 180 grids, 120 single actors, ten agents and the exact path audit |
| `signals` | Run `signal-check` and the studies above in dependency order, with each shared stage run once |
| `external` | Run HiGHS on 60 section grids and 210 ordering grids after installing `requirements-signals.txt` |
| `refresh-times` | Retake section, ordering and width timings, keeping the original timing records |

The last two modes are separate from `signals`. Native studies also
use a C11 compiler. Pin the numerical libraries to one thread.
The script sets the thread limits and compares deterministic outputs.
`compressed` checks the one documented [reader revision](compressed-results.md)
separately from the case bytes. The stored process and elapsed times
are preserved for reproducing the reports. They are not equality
targets for new measurements.

The early diagnostic uses exactly the 18 actors in the archived
[252 case records](../results/round-pilots/diagnostic.json). The later
[ordering trial](rounding-results.md) also used `no-dual`, `plain-weight`
and `no-shift`. An initial replay picked up those three additions from
the shared method list. Restricting the pilot generator to its original
actor set restores the exact file. The replay still compares every
byte and the later trial still runs all controls.

The protocols for [sections](section-freeze.md), [orders](rounding-freeze.md)
and [integer choices](marginal-freeze.md) preserve the source and
target chronology. The latter two charge a terminal formula check
at a supplied minimum depth. A search with eight attempts has a
separate budget. Five seeds on related grids do not provide five
independent samples of a distribution of problem families.

## Fitting a switch from three known failures

On the development branch after v1.2.0, use
`sh tools/reproduce.sh remaining` from the full repository. This
separate mode retrains the [two-law model](remaining.md), checks
every supplied action and all 176 possible paths on the teaching
cases, then verifies 1,440 predictions on 180 previously exposed
grids. It includes the last published 32-weight model as a baseline.
The exact three-case proof reader, `python3 -I verification/remaining.py`,
also works without NumPy or a compiler. Downloads pinned to v1.2.0
preserve the preceding study.

## Earlier program synthesis experiments

With no argument the script runs `check` and the following nine core
modes. Use `signals` separately for the signal studies. It uses one worker. Timings
can vary greatly under load. The source tree includes precomputed records
for comparison, with new outputs placed under build/.

    tools/reproduce.sh primary
    tools/reproduce.sh discoveries
    tools/reproduce.sh growth
    tools/reproduce.sh selector
    tools/reproduce.sh mesh
    tools/reproduce.sh transfer
    tools/reproduce.sh interactions
    tools/reproduce.sh experiments
    tools/reproduce.sh benchmarks

The primary mode retrains from initialization, using the earlier published
AF2 policies only as evaluation controls. It reconstructs all evaluations
and compares histories, fits, feedback controls and non-timing decisions.
The scorer reads the locked archive, so verify that retraining matches
before interpreting a separate evaluation as testing the retrained model.
The full comparison rejects a mismatch. Run the parts directly for earlier
feedback on this equality.

    export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
    python3 -m algofoundry.experiment --out build/training
    python3 -I verification/replicate.py --training build/training
    python3 -m algofoundry.evaluation --out build/evaluation
    python3 -m algofoundry.statistics build/evaluation
    python3 -m algofoundry.diagnostics build/evaluation
    python3 -I verification/replicate.py --training build/training --evaluation build/evaluation

Deterministic native search relies on the C++ library's random distributions,
math routines and floating point. Use the recorded architecture and
toolchain for byte-identical reproduction. Different BLAS, standard libraries
or compiler flags may cause different weights, trajectories or ties even
with a correct implementation. A changed training or evaluation digest is
a finding to investigate. It is never silently tolerated. Theoretical tests
use integers and the standalone Python checks are more portable.

## Reconstruct the exact measurement study

The [input guide](../paper/experiments/README.md) explains the ordinary
teacher interface. For the new results without any fitting, run these
from the full checkout. In the paper archive follow its separate
[offline instructions](../paper/experiments/checks.txt).

    python3 -I verification/experiments.py
    python3 -I verification/witnesses.py
    python3 -I verification/law_weights.py
    python3 -I verification/law_results.py
    python3 -I verification/law_inputs.py
    python3 -I verification/sparsity.py
    python3 -I verification/sparsity.py --short --out results/sparse-prefix.json
    python3 -m verification.law_intervention

The first reconciles reported counts against the records. The next
checks every witness and the filtered graph bases. The weight check
uses verified hyperplane intersections, integer minors and policy
replay. A separate implementation enumerates the 25 ordinary tree
shapes through seven vertices. The last four commands check training
overlap, the planned retrospective sparse search, shorter exploratory
prefixes and the direct weight intervention. The intervention uses
the deployed engine.

Run `tools/reproduce.sh experiments` once in a fresh checkout for a
full refit and blind-panel replay with the original freeze identifier.
It regenerates both witness sets, compares them to the released
expressions and compares the 21 learned files and 117 trial files
against the originals. The two commands below give the training and
evaluation phases alone. Use separate fresh output directories.

    python3 -m algofoundry.train_laws --out build/new-fit
    python3 -m algofoundry.law_trial --seed 26979764a0ea468c4f9d9dc5596b9538d5e05bca --models build/new-fit --out build/new-panel
    diff -qr results/laws build/new-fit
    diff -qr results/law-output build/new-panel

If the final panel is interrupted, rerun its command with `--resume`
only after checking the saved manifest. Resumption uses the same
program and input digest. Gzip encoding can depend on the runtime.
Check decompressed content before interpreting a compression mismatch.
Exact reports exclude hardware times. The separate `interactions` mode
regenerates the five-label study and its unmarked-to-marked transfer
panels. Its clocks and benchmark instructions are in the
[interaction report](interactions.md).

## Reproduce the two-filter result

    python3 -m algofoundry.teaching_pair --out build/two
    python3 -m algofoundry.teaching_pair --out build/two --evaluate
    python3 -I verification/pair.py build/two
    python3 -m algofoundry --priority build/two/priority.json --matrix examples/obstruction.json

The first command constructs two real scalar tap lists, computes the best
possible saving conditional on each first choice, and fits four models.
The second rechecks their recorded files, evaluates the joint result and
exports its JSON weights and programs. The third constructs equal-difference
pairs independently and proves the two optima by matching and cover.
The last command deploys the learned priority on a separate matrix with
16 choices. Its circuit has 23 additions against direct cost 30.

For the bounded experiment only, use

    python3 -m verification.secondary --parts rank --out build/rank-replay

This reruns all finite heads, shuffled controls, the continuous comparison,
teaching-set reduction, two-teacher fits, and exact mixed test programs.
The full discoveries mode also regenerates the tree certificates, gradient
repairs, 19 observation candidates, 621 closed counterexamples, and
cyclic failures. The earlier subalphabet search can be explored separately
with `python3 -m research.subalphabet`. The analytical extension to every
size and the designed teachers were developed after these experiments.
They are not part of the original validation lock.

## Protocol integrity and reruns

Primary training and evaluation outputs have receipts. On resume the
programs check complete runs and reject partial or changed artifacts.
A new compiler build can change the binary digest. Give such a run a fresh
output directory. Timing runs are new measurements. Use a new checkout
for a full clean rerun or choose new output names when invoking individual
modules. The scripts never need write access to archived checkpoints.

See the [original design](protocol.md), [pilot history](../research/README.md),
[site demo](../demo/README.md), [timing procedure](../bench/README.md)
and [manuscript build](../paper/README.md). The initial scalar engine
can also be trained with `python3 -m algofoundry.train --out build/pilot`.
For the earlier frozen baselines run `python3 -m algofoundry.learn`
and `python3 -m algofoundry.local_pilot`. Compare build/development/pilot2.af
and build/cheap/stage2.af to checkpoints/frozen/residual.af and
checkpoints/frozen/local.af.

## Release files

`python3 tools/bundle.py --revision v1.2.0` packages only files committed
at that revision. It verifies every ZIP member and creates separate
checksum lists for the downloadable files and the Hub snapshot. The latter
includes both root-level Safetensors and the canonical compiler layout.
Check the files with `shasum -a 256 -c SHA256SUMS` from the download
directory. To publish a prepared snapshot with an authenticated, authorized
Hub account, extract it, verify its checksums, and follow the
[official upload guide](https://huggingface.co/docs/huggingface_hub/en/guides/cli).
An archive by itself is not evidence of a Hub publication.

## Program synthesis after the primary study

The growth mode consumes the 225 saved source labels, regenerates the
unlabeled pool, fits all settings and reproduces the registered acquisition
paths. It refuses to run downstream transfer checks on a different fit.
It regenerates all four-arm schedules and programs, and constructs the
two new teaching suites. Both folders are compared file by file before
independent verification. To review only the archived evidence, run

    python3 -m verification.growth --report results/grow_test --controls results/control-growth.json
    python3 -I verification/four.py
    python3 -I verification/horizon.py
    python3 -m algofoundry --boundary --matrix examples/obstruction.json

The final command produces 23 additions and a certificate of the
selected reuses. To construct and check a new teaching suite at an
alternative radius, for example 12, use

    python3 -m algofoundry.horizon --radius 12 --out build/r12.json
    python3 -I verification/horizon.py build/r12.json

The graph theorem holds for arbitrary integer caps. The Python scalar
construction uses explicit lifted offsets and several quadratic routines.
Keep experimental caps modest. Large scheduling tests build the conflict
graph directly to avoid charging those representation costs to the
priority rule. Benchmark output destinations must be fresh.

## Weakly supervised selector

The selector mode uses the archived student, reconstructs the training
filters, refits all checkpoints and controls from the registered seeds,
and rebuilds the 48 query pools and 128 ordinary trees. It tests the new
weights, regenerates the reversed and single-lesson fits on the matched
pair, then searches and tests the broader grammar with unknown final
operation. It checks all records. JSON numbers representing continuous fits
are compared at relative tolerance 1e−7 and absolute tolerance 1e−8.
All discrete decisions and decompressed input matrices must match.
Every fit's own manifest is also checked exactly. The selector and
matched-pair runs have no hidden test-time optimization.

The independent checks need only Python. The first reads the raw
matrices and recomputes the five-seed optimization, the committee,
the actual conditional labels, the matching criterion and the ordinary
tree panel. The second checks the post hoc pair and 25 additional fits. The third
independently checks 58,140 pair comparisons and 35 more fitted models.

    python3 -I verification/queries.py
    python3 -I verification/twins.py
    python3 -I verification/aggregate.py
    python3 -I verification/sharing.py

The standalone optimization audit starts from the recorded initial
logits. Use the selector mode above to regenerate those starts from seeds.
For a minimal check of the three-bit result before running the larger
matrix panel, use `python3 -I verification/selector.py`.

## Post-manuscript mesh study

The [mesh experiment](mesh.md) uses the two local lakes files. The `mesh`
mode synthesizes every program anew. It checks the summary and the hashes
of the uncompressed records, then verifies all triangulations, arithmetic
circuits and combinatorial certificates independently. The separate timing
command compiles a C++17 program and compares four plans with two direct
traversals on changing signed data. Use a new output directory for a rerun.

    python3 -m algofoundry.mesh --scale 110m --index 0 --out build/lake.json
    python3 -I verification/mesh.py
    python3 -I verification/mesh_timing.py
    python3 -m bench.mesh --out build/lake-kernel
    python3 -m bench.layout --out build/lake-layout

## Reproduce transfer from the failed comparison

For a fast complete run from generated filters to a new calibrated
counter, execute the following at the repository root.

    python3 -m algofoundry.mini --out build/mini
    python3 -I verification/mini.py build/mini
    python3 -m algofoundry.restrict --weights build/mini/selected.json --disable 0-1 1-2

The last command reads the Lake Athabasca mesh. Expect seven additions.
Remove either restriction for a cost of six. The compact training panel
contains 32 filters and reproduces the two different stages of learning.
It is an explanatory reduction. The complete [experiment](edits.md)
uses 5,288 filters represented by graph templates. To rerun both, use

    tools/reproduce.sh transfer

This mode also checks every numerical decision against the stored traces
and replays all 530,148 pairs of mesh restrictions. The separate timing
commands each require an unused output directory.

    python3 -m bench.edits --mode speed --out build/restriction-speed
    python3 -m bench.dispatch --out build/dispatch-speed
    python3 -m bench.binary --out build/compiled-speed
    python3 -I verification/edit_measurements.py

The last command checks the published answer and timing tables. New
timings need not be equal. The native benchmarks independently verify
each answer during every measured round. Read the [index analysis](index.md)
before selecting a method. For deployment on custom inputs, pass a JSON
array of adjacency arrays to the `--forest` option. Input positions are
zero-based, and `--disable` takes unordered edges such as `1-3`. A
restriction forbids the reuse of one pair while preserving the arithmetic
operator itself.

## Transfer paper and compiled proofs

The [new manuscript](../paper/transition/README.md) includes a smaller
archive for independent checking. In the full checkout use

    python3 -I verification/transition.py
    python3 -I verification/binary.py --out build/binary.json
    cmp results/binary.json build/binary.json
    python3 -I verification/lean.py --lean /path/to/lean

The first checks four tables, the second compiles every counter, including
incorrect ones. Both run during `tools/reproduce.sh check`. The last is
a separate optional check requiring Lean 4.19.0. It uses only the standard
library. It also requires two deliberately incorrect checks to fail.
The [proof inventory](../formal/README.md) states what is covered.

## Publishing an authorized release

The optional release client was tested with huggingface_hub 0.34.4.
Use the official `hf auth login` prompt. Never put credentials in this
repository. From a Git checkout of the source revision, run

    python3 tools/bundle.py --revision HEAD
    python3 tools/publish.py

This verifies every package member against Git, entirely offline.
`python3 tools/publish.py --publish` targets the signed-in user's
public AlgoFoundry model. It refuses incompatible existing content.
For large file sets it uses bounded commits, inspecting the exact parent
and every completed batch. After interruption, inspect the remote with
`--inspect`. A repeat with the same revision resumes only if existing
files match. The completed upload is checked with anonymous downloads. After publication use `python3 tools/publish.py
--verify OWNER/AlgoFoundry` for a read-only check of that snapshot.

With the assets downloaded into one directory, the independent local
cross-check is

    python3 -I tools/check_release.py dist/release --commit "$(git rev-parse HEAD)"

Use the source revision referenced by the release. The check compares
the complete Hub mirror to the source archive, program checkpoints to
training records, direct downloads to both archives and all ancillary
proof files to the source. Treat checksums as integrity checks. Verify
the expected revision independently against the published tag.
