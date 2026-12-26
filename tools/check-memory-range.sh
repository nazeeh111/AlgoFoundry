#!/bin/sh
set -eu
export VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
py="${PYTHON:-python3}"
mkdir -p build
tmp=$(mktemp -d build/memory-range.XXXXXX)
echo "Writing to $tmp"
"${CXX:-c++}" -std=c++20 -O3 -Wall -Wextra -pedantic kernels/memory_range.cpp -o "$tmp/range"
AF_RANGE_BINARY="$tmp/range" "$py" -B -m unittest discover -s tests -p test_memory_range.py -v
"$py" -Bu -m bench.memory_range --binary "$tmp/range" --out "$tmp/tables" --timing "$tmp/time.json"
diff -qr results/memory-range "$tmp/tables"
"$py" -I -u verification/memory_range.py --location "$tmp/tables" --out "$tmp/check.json"
cmp results/memory-range-check.json "$tmp/check.json"
