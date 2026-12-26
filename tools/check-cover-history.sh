#!/bin/sh
set -eu
export VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
py="${PYTHON:-python3}"
case "${1:-check}" in check|all) ;; *) echo "Expected check or all" >&2; exit 2;; esac
mkdir -p build
tmp=$(mktemp -d build/cover-history.XXXXXX)
echo "Writing to $tmp"
ref=results/cover-history
"$py" -m unittest discover -s tests -p test_cover_history.py -v
for tag in individual joint; do
    "$py" -I -u verification/minimum_log.py --upper-only --retained "$ref/$tag.json" --out "$tmp/$tag.json"
    cmp "$tmp/$tag.json" "$ref/$tag-check.json"
done
"$py" -I -u verification/cover_steps.py --out "$tmp/steps.json"
cmp "$tmp/steps.json" "$ref/steps.json"
if [ "${1:-check}" = all ]; then
    "$py" -B -u -m bench.cover_history --out "$tmp/selection" --timing "$tmp/cost.json"
    for tag in individual joint history; do cmp "$ref/$tag.json" "$tmp/selection/$tag.json"; done
fi
