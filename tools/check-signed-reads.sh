#!/bin/sh
# The acquisition study reads only the public reference, never the agent logs.
set -eu
unset PYTHONPATH
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
py="${PYTHON:-python3}"
seed=54dc7d42fd8fb83e364edb9a18610c03c7adedd6
mkdir -p build
out=$(mktemp -d build/signed-reads.XXXXXX)
echo "Writing to $out"
case "${1:-check}" in
  train)
    "$py" -Bu -m bench.signed_reads --seed "$seed" --root results/signed --time-root results/signed-time --out "$out/reading" --timing "$out/timing"
    diff -qr results/signed-reads "$out/reading"
    ;;
  check) ;;
  *) echo "Use train or check" >&2; exit 2 ;;
esac
"$py" -I -u verification/signed_results.py --root results/signed --reads results/signed-reads --timing results/signed-reads-time --out "$out/read-back.json"
cmp "$out/read-back.json" results/signed-reads-check.json
