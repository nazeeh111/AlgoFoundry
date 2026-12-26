#!/bin/sh
set -eu
unset PYTHONPATH
export VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
py="${PYTHON:-python3}"
mkdir -p build
out=$(mktemp -d build/read-sensitivity.XXXXXX)
echo "Writing to $out"
"${CXX:-c++}" -std=c++20 -O3 -Wall -Wextra -pedantic kernels/memory_range.cpp -o "$out/range"
"$py" -Bu -m bench.read_sensitivity --binary "$out/range" --out "$out/estimates" --timing "$out/costs.json"
diff -qr results/read-sensitivity "$out/estimates"
"$py" -I -u verification/read_sensitivity.py --location "$out/estimates" --out "$out/recheck.json"
cmp results/read-sensitivity-check.json "$out/recheck.json"
