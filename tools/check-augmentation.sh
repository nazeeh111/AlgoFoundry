#!/bin/sh
# The short proof and all four response scans use only verification dependencies.
set -eu
py="${PYTHON:-python3}"
solver="${SOLVER_PYTHON:-$py}"
export VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
case "${1:-check}" in check|all) ;; *) echo "Expected check or all" >&2; exit 2;; esac
mkdir -p build
tmp=$(mktemp -d build/augmentation.XXXXXX)
echo "Writing to $tmp"
base=results/augmentation
"$py" -m unittest discover -s tests -p test_augmentation.py -v
"$py" -I -u verification/replies.py --more "$base/seven.json" --out "$tmp/upper.json"
"$py" -I -u verification/extension_bound.py --out "$tmp/lower.json"
cmp "$base/upper-check.json" "$tmp/upper.json"
cmp "$base/lower-check.json" "$tmp/lower.json"
if [ "${1:-check}" = all ]; then
    "$solver" -Bu -m bench.augmentation --out "$tmp/discovery" --timing "$tmp/clock.json"
    for item in seven lower history; do cmp "$base/$item.json" "$tmp/discovery/$item.json"; done
fi
