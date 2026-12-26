#!/bin/sh
# Run from the repository root in a clean tree. Outputs stay under build/.
set -eu
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
export PYTHONDONTWRITEBYTECODE=1
python_executable="${PYTHON:-python3}"
case "${1:-all}" in
  minimum-log) exec sh tools/check-minimum.sh ;;
  design) exec sh tools/check-design.sh ;;
  omissions) exec sh tools/check-omissions.sh ;;
  influence) exec sh tools/check-influence.sh ;;
  correction) exec sh tools/check-correction.sh ;;
  grid) exec sh tools/check-grid.sh ;;
  remaining) exec sh tools/check-remaining.sh ;;
  scans|guards|period|precision|rounding|pilots|widths|windows|compressed|sensitivity|envelope|marginal-fit|marginal|signals|signal-check|external|refresh-times)
    exec sh tools/signal-study.sh "$1" ;;
esac
make -j1
case "${1:-all}" in
  check|all)
    make audit
    "$python_executable" -m unittest discover -s tests -v
    "$python_executable" -m algofoundry.weights --verify-only
    "$python_executable" -I verification/primary.py
    "$python_executable" -I verification/basis.py
    "$python_executable" -I verification/pair.py
    "$python_executable" -I verification/horizon.py
    "$python_executable" -I verification/four.py results/growth results/grow_test results/control-growth.json
    "$python_executable" -m verification.growth --report results/grow_test --controls results/control-growth.json
    "$python_executable" -I verification/replicate.py
    "$python_executable" -I verification/queries.py
    "$python_executable" -I verification/twins.py
    "$python_executable" -I verification/aggregate.py
    "$python_executable" -I verification/sharing.py
    "$python_executable" -I verification/mesh.py
    "$python_executable" -I verification/mesh_timing.py
    "$python_executable" -I verification/edits.py
    "$python_executable" -I verification/contrast.py
    "$python_executable" -I verification/mini.py
    "$python_executable" -I verification/initializations.py
    "$python_executable" -I verification/edit_panel.py
    "$python_executable" -I verification/edit_measurements.py
    "$python_executable" -I verification/binary.py --out build/binary.json
    cmp results/binary.json build/binary.json
    "$python_executable" -I verification/transition.py
    "${CXX:-c++}" -O2 -std=c++17 -Wall -Wextra -pedantic tests/edits.cpp -o build/test-edits
    build/test-edits
    node tests/evidence.cjs
    node tests/demo.cjs
    node tests/probes.cjs
    "$python_executable" -I tools/demo_probes.py
    "$python_executable" -I verification/connections.py
    "$python_executable" -I verification/effects.py
    "$python_executable" -I verification/interaction_times.py
    "$python_executable" -m algofoundry.interaction_compile --out build/interaction_weights.hpp
    cmp kernels/interaction_weights.hpp build/interaction_weights.hpp
    "${CXX:-c++}" -O2 -std=c++17 -Wall -Wextra -pedantic tests/interaction.cpp -o build/test-interaction
    build/test-interaction
    "$python_executable" -I verification/witnesses.py
    "$python_executable" -I verification/experiments.py
    "$python_executable" -I verification/law_weights.py
    "$python_executable" -I verification/law_results.py
    "$python_executable" -I verification/law_inputs.py
    "$python_executable" -I verification/sparsity.py
    "$python_executable" -I verification/sparsity.py --short --out results/sparse-prefix.json
    "$python_executable" -m verification.law_intervention
    ;;
  primary|discoveries|growth|selector|mesh|transfer|interactions|experiments|benchmarks) ;;
  *) echo "usage: tools/reproduce.sh [check|primary|discoveries|growth|selector|mesh|transfer|interactions|experiments|benchmarks|scans|guards|period|precision|rounding|pilots|widths|windows|compressed|sensitivity|envelope|marginal-fit|marginal|signals|signal-check|external|refresh-times|remaining|grid|correction|influence|omissions|minimum-log|design|all]" >&2; exit 2 ;;
esac
case "${1:-all}" in
  primary|all)
    "$python_executable" -m algofoundry.experiment --out build/training
    "$python_executable" -I verification/replicate.py --training build/training
    "$python_executable" -m algofoundry.evaluation --out build/evaluation
    "$python_executable" -m algofoundry.statistics build/evaluation
    "$python_executable" -m algofoundry.diagnostics build/evaluation
    "$python_executable" -I verification/replicate.py --training build/training --evaluation build/evaluation
    ;;
esac
case "${1:-all}" in
  discoveries|all)
    "$python_executable" -m verification.secondary --out build/reproduced
    ;;
esac
case "${1:-all}" in
  growth|all)
    "$python_executable" -m algofoundry.grow --out build/growth
    diff -qr results/growth build/growth
    "$python_executable" -m algofoundry.grow_test --src build/growth --out build/grow_test
    "$python_executable" -m algofoundry.horizon --out build/grow_test/horizon.json
    diff -qr results/grow_test build/grow_test
    "$python_executable" -m algofoundry.grow_controls --src build/growth --report build/grow_test --out build/control-growth.json
    cmp results/control-growth.json build/control-growth.json
    "$python_executable" -I verification/horizon.py build/grow_test/horizon.json
    "$python_executable" -I verification/four.py build/growth build/grow_test build/control-growth.json
    "$python_executable" -m verification.growth --src build/growth --report build/grow_test --controls build/control-growth.json
    ;;
esac
case "${1:-all}" in
  selector|all)
    "$python_executable" -m algofoundry.train_selector --out build/selector
    "$python_executable" -m algofoundry.selector_eval --src build/selector --out build/selector-test
    "$python_executable" -m algofoundry.selector_export --src build/selector-test --out build/selector-matrices.json.gz
    "$python_executable" -m algofoundry.twins --out build/twins
    "$python_executable" -m algofoundry.aggregate --out build/aggregate
    "$python_executable" -m algofoundry.sharing --out build/sharing.json
    cmp results/sharing.json build/sharing.json
    "$python_executable" -I verification/selector_replay.py build
    ;;
esac
case "${1:-all}" in
  mesh|all)
    "$python_executable" -m algofoundry.mesh_trial --out build/mesh --timings build/mesh-cost.json
    cmp results/mesh/summary.json build/mesh/summary.json
    "$python_executable" -I verification/mesh.py build/mesh
    ;;
esac
case "${1:-all}" in
  transfer|all)
    "$python_executable" -m algofoundry.mini --out build/mini
    diff -qr results/mini build/mini
    "$python_executable" -I verification/mini.py build/mini
    "$python_executable" -m algofoundry.train_edits --out build/edits
    diff -qr results/edits build/edits
    "$python_executable" -I verification/edits.py build/edits
    "$python_executable" -m algofoundry.contrast --out build/contrast
    diff -qr results/contrast build/contrast
    "$python_executable" -m algofoundry.second --src build/contrast --out build/second
    diff -qr results/second build/second
    "$python_executable" -I verification/contrast.py build
    "$python_executable" -m algofoundry.initializations --root build --out build/initializations.json
    cmp results/initializations.json build/initializations.json
    "$python_executable" -I verification/initializations.py build/initializations.json
    "$python_executable" -m algofoundry.edit_trial --out build/edit-test
    cmp results/edit-test/accuracy.json build/edit-test/accuracy.json
    "$python_executable" -I verification/edit_panel.py build/edit-test
    "$python_executable" -m bench.edits --mode mesh --out build/edit-bench
    cmp results/edit-bench/mesh-edits.json build/edit-bench/mesh-edits.json
    ;;
esac
case "${1:-all}" in
  interactions|all)
    "$python_executable" -m algofoundry.learn_interactions --out build/int-fit
    diff -qr results/interaction build/int-fit
    "$python_executable" -I verification/connections.py build/int-fit
    "$python_executable" -m algofoundry.interaction_panel --models build/int-fit --out build/int-small
    "$python_executable" -m algofoundry.interaction_shift --models build/int-fit --seed 2043a350149558d53da3143016e31686f03a752b --out build/int-large
    "$python_executable" -I verification/effects.py --records build/int-small --shift build/int-large
    ;;
esac
case "${1:-all}" in
  experiments|all)
    "$python_executable" -m algofoundry.radius --limit 18 --out build/radius.json
    "$python_executable" -m algofoundry.hosts --limit 7 --out build/hosts.json
    cmp results/radius.json build/radius.json
    cmp results/hosts.json build/hosts.json
    "$python_executable" -I verification/witnesses.py --radius build/radius.json --hosts build/hosts.json
    "$python_executable" -m algofoundry.train_laws --out build/laws
    diff -qr results/laws build/laws
    "$python_executable" -I verification/law_weights.py build/laws
    "$python_executable" -m algofoundry.law_trial --seed 26979764a0ea468c4f9d9dc5596b9538d5e05bca --models build/laws --out build/law-output
    diff -qr results/law-output build/law-output
    "$python_executable" -I verification/law_results.py --models build/laws --folder build/law-output
    ;;
esac
case "${1:-all}" in
  benchmarks|all)
    "$python_executable" -m bench.run --out build/timing-binary
    "$python_executable" -m bench.run --extended --out build/timing-tournament
    "$python_executable" -m bench.stream --out build/timing-stream
    "$python_executable" -m bench.boundary --out build/timing-boundary.json
    "$python_executable" -m bench.mesh --out build/timing-mesh
    "$python_executable" -m bench.layout --out build/timing-layout
    "$python_executable" -m bench.edits --mode speed --out build/timing-edits
    "$python_executable" -m bench.dispatch --out build/timing-dispatch
    "$python_executable" -m bench.binary --out build/timing-binary-edits
    "$python_executable" -m bench.interaction --seed 2043a350149558d53da3143016e31686f03a752b
    "$python_executable" -I verification/interaction_times.py build/interaction-timing
    ;;
esac

case "${1:-all}" in
  check) sh tools/signal-study.sh signal-check ;;
  all) sh tools/signal-study.sh signals ;;
esac
