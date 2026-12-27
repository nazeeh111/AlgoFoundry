#!/bin/sh
# The teacher uses only source observations and the original library response.
set -eu
unset PYTHONPATH
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
py="${PYTHON:-python3}"
mkdir -p build
out=$(mktemp -d build/teaching-order.XXXXXX)
echo "Writing to $out"
case "${1:-check}" in
  train)
    "$py" -Bu -m bench.teaching_order --out "$out/order.json" --timing "$out/timing.json"
    cmp results/teaching-order.json "$out/order.json"
    ;;
  check) ;;
  *) echo 'Use check or train' >&2; exit 2 ;;
esac
"$py" -I -u verification/teaching_order.py --out "$out/certificate.json"
cmp results/teaching-order-check.json "$out/certificate.json"
"$py" -Bu -m unittest tests.test_teaching_order
