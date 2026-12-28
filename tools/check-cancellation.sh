#!/bin/sh
# Refit all models without overwriting the released parameters or records.
set -eu
py="${PYTHON:-python3}"
cc="${CXX:-c++}"
mkdir -p build
tmp=$(mktemp build/cancellation.XXXXXXXX)
trap 'unlink "$tmp"' EXIT
"$py" -B -m unittest -v tests.test_cancellation
"$py" -IBu bench/cancellation_train.py
"$py" -IBu verification/cancellation.py >"$tmp"
cmp "$tmp" results/cancellation/verification.json
"$py" -IBu bench/cancellation_active.py
"$py" -IBu verification/cancellation_active.py >"$tmp"
cmp "$tmp" results/cancellation/active-check.json
tree=$(mktemp build/trees.XXXXXXXX)
trap 'unlink "$tmp"; unlink "$tree"' EXIT
"$cc" -std=c++17 -Wall -Wextra -O3 bench/cancellation_tree.cpp -o "$tree"
"$tree" >"$tmp"
cmp "$tmp" results/cancellation/trees.txt
"$py" -IBu verification/cancellation_tree.py
