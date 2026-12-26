#!/bin/sh
# Check both minimum-price certificates and adversarial changes to the replies.
# "all" also rediscovers the witnesses and the expanded batch.
set -eu
export VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export PYTHONDONTWRITEBYTECODE=1
py="${PYTHON:-python3}"
use="${1:-check}"
case "$use" in check|all) ;; *) echo "Expected check or all" >&2; exit 2;; esac
mkdir -p build
tmp=$(mktemp -d build/measurements.XXXXXX)
echo "Writing to $tmp"
main=results/measurement-model
batch=results/replies
"$py" -I verification/convex.py results/screen/program.json
if [ "$use" = all ]; then
    "$py" -m bench.measurement_model --inputs "$main/batch.json" --out "$tmp/model" --timing "$tmp/clock.json"
    "$py" -m bench.reply_batch --batch "$main/batch.json" --out "$tmp/survey"
    for key in batch proof parity; do cmp "$main/$key.json" "$tmp/model/$key.json"; done
    for key in additional decisions; do cmp "$batch/$key.json" "$tmp/survey/$key.json"; done
    "$py" -m tools.bounds_data --out "$tmp/data.js"
    cmp demo/bounds/data.js "$tmp/data.js"
fi
"$py" -I verification/measurement_model.py --out "$tmp/direct.json"
cmp "$main/checked.json" "$tmp/direct.json"
"$py" -I verification/measurement_model.py --parity --out "$tmp/even.json"
cmp "$main/parity-checked.json" "$tmp/even.json"
"$py" -I -u verification/replies.py --more "$batch/additional.json" --out "$tmp/replies.json"
cmp "$batch/checked.json" "$tmp/replies.json"
node tests/bounds.cjs
