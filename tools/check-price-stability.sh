#!/bin/sh
# Check both the frozen-schedule invariance result and the eight optimal edits.
set -eu
py="${PYTHON:-python3}"
export VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
mkdir -p build
out=$(mktemp -d build/prices.XXXXXX)
echo "Writing to $out"
"$py" -m unittest discover -s tests -p test_price_stability.py -v
"$py" -m unittest discover -s tests -p test_unpriced.py -v
"$py" -I -u verification/price_invariance.py --out "$out/price-invariance.json"
"$py" -I -u verification/price_shift.py --out "$out/price-shift-verified.json"
for f in price-invariance price-shift-verified; do cmp "$out/$f.json" "results/$f.json"; done
if [ "${1:-check}" = all ]; then
    "$py" -Bu -m bench.price_shift --out "$out/price-shift.json" --timing "$out/cost.json"
    cmp "$out/price-shift.json" results/price-shift.json
    PYTHON="$py" sh tools/check-unpriced.sh all
fi
