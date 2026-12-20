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
    node tests/demo.cjs
    ;;
  primary|discoveries|growth|selector|mesh|benchmarks) ;;
  *) echo "usage: tools/reproduce.sh [check|primary|discoveries|growth|selector|mesh|benchmarks|all]" >&2; exit 2 ;;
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
  benchmarks|all)
    "$python_executable" -m bench.run --out build/timing-binary
    "$python_executable" -m bench.run --extended --out build/timing-tournament
    "$python_executable" -m bench.stream --out build/timing-stream
    "$python_executable" -m bench.boundary --out build/timing-boundary.json
    "$python_executable" -m bench.mesh --out build/timing-mesh
    "$python_executable" -m bench.layout --out build/timing-layout
    ;;
esac
