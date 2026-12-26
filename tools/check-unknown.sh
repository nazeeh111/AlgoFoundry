#!/bin/sh
# Check the 639 archived problems and run two examples without reference gain.
set -eu
py="${PYTHON:-python3}"
export VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
case "${1:-check}" in check|all) ;; *) echo "Expected check or all" >&2; exit 2;; esac
mkdir -p build
tmp=$(mktemp -d build/precision.XXXXXX)
echo "Writing to $tmp"
"$py" -I -u verification/precision_costs.py --out "$tmp/verified.json"
cmp "$tmp/verified.json" results/unknown-verified.json
for k in surface cycle; do
    "$py" -m algofoundry.precision_search "examples/prediction/$k.json" \
        --proof "$tmp/$k-proof.json" --report "$tmp/$k-report.json"
    "$py" -I verification/prediction.py "$tmp/$k-proof.json"
done
if [ "${1:-check}" = all ]; then
    "$py" -Bu -m bench.precision_search --out "$tmp/separate.json" --cost "$tmp/separate-time.json"
    "$py" -Bu -m bench.precision_search --out "$tmp/shared.json" --cost "$tmp/shared-time.json" --shared
    cmp "$tmp/separate.json" results/unknown-precision.json
    cmp "$tmp/shared.json" results/unknown-precision.json
fi
