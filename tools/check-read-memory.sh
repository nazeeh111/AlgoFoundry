#!/bin/sh
set -eu
export VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
py="${PYTHON:-python3}"
mkdir -p build
tmp=$(mktemp -d build/read-memory.XXXXXX)
echo "Writing to $tmp"
"$py" -m unittest discover -s tests -p test_read_memory.py -v
"$py" -B -u -m bench.read_memory --out "$tmp/learn" --timing "$tmp/timing.json"
diff -qr results/read-memory "$tmp/learn"
"$py" -I -u verification/read_memory.py --location "$tmp/learn" --out "$tmp/check.json"
cmp "$tmp/check.json" results/read-memory-check.json
