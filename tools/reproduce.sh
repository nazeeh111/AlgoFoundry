#!/bin/sh
# Run from the repository root in a clean tree. Outputs stay under build/.
set -eu
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
export PYTHONDONTWRITEBYTECODE=1
python_executable="${PYTHON:-python3}"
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
    node tests/demo.cjs
    ;;
  primary|discoveries|growth|selector|mesh|transfer|benchmarks) ;;
  *) echo "usage: tools/reproduce.sh [check|primary|discoveries|growth|selector|mesh|transfer|benchmarks|all]" >&2; exit 2 ;;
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
    ;;
esac
