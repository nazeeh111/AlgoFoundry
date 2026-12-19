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
    "$python_executable" -I verification/replicate.py
    node tests/demo.cjs
    ;;
  primary|discoveries|benchmarks) ;;
  *) echo "usage: tools/reproduce.sh [check|primary|discoveries|benchmarks|all]" >&2; exit 2 ;;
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
  benchmarks|all)
    "$python_executable" -m bench.run --out build/timing-binary
    "$python_executable" -m bench.run --extended --out build/timing-tournament
    "$python_executable" -m bench.stream --out build/timing-stream
    ;;
esac
