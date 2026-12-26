#!/bin/sh
# "all" also refits all the sparse and mixed inequalities from the raw trials
# and repeats the empty-log discovery with each method.
set -eu
export VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export PYTHONDONTWRITEBYTECODE=1
py="${PYTHON:-python3}"
mode="${1:-check}"
case "$mode" in check|all) ;; *) echo "Expected check or all" >&2; exit 2;; esac
mkdir -p build
tmp=$(mktemp -d build/screens.XXXXXX)
echo "Writing to $tmp"
"$py" -m unittest discover -s tests -p test_screen.py -v
"$py" -m unittest discover -s tests -p test_convex_learning.py -v
if [ "$mode" = all ]; then
    "$py" -u -m bench.train_blend --out "$tmp/blend" --timing "$tmp/mixture-cost.json"
    diff -qr results/blend "$tmp/blend"
    "$py" -u -m bench.screen --out "$tmp/screen" --timing "$tmp/screen-cost.json"
    diff -qr results/screen "$tmp/screen"
fi
"$py" -I -u verification/blend.py --out "$tmp/blend-verified.json"
cmp results/blend-verified.json "$tmp/blend-verified.json"
"$py" -I -u verification/active_screen.py --out "$tmp/replayed.json"
cmp results/screen-replay.json "$tmp/replayed.json"
