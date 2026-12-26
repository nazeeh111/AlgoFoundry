#!/bin/sh
# Fit before the independent worker has access to any logged answer or policy.
set -eu
export VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
unset PYTHONPATH
py="${PYTHON:-python3}"
case "${1:-all}" in independent|all) ;; *) echo "Expected independent or all" >&2; exit 2;; esac
py=$("$py" -c 'import sys;print(sys.executable)')
mkdir -p build
out=$(mktemp -d build/unpriced.XXXXXX)
echo "Writing to $out"
mkdir -p "$out/empty/algofoundry" "$out/empty/bench" "$out/empty/results"
cp algofoundry/*.py "$out/empty/algofoundry"
cp bench/unpriced.py "$out/empty/bench/"
cp results/correction-inputs.json "$out/empty/results/"
(
    cd "$out/empty"
    "$py" -B -m bench.unpriced --independent --out reconstructed
)
cmp "$out/empty/reconstructed/screen.json" model/screen.json
cmp "$out/empty/reconstructed/balanced.json" results/unpriced/balanced.json
if [ "${1:-all}" = all ]; then
    "$py" -m bench.unpriced --strip --schedule "$out/ids.json"
    cmp results/unpriced-sequence.json "$out/ids.json"
    "$py" -m bench.unpriced --schedule "$out/ids.json" --out "$out/unpriced" --timing "$out/clock.json"
    diff -qr results/unpriced "$out/unpriced"
fi
