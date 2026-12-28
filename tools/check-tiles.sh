#!/bin/sh
# Read the archive in place. Only two freshly compiled verifier binaries are needed.
set -eu
unset PYTHONPATH
export PYTHONDONTWRITEBYTECODE=1 VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
py="${PYTHON:-python3}"
cc="${CXX:-c++}"
mkdir -p build
case "${1:-pilot}" in
  pilot) set -- ;;
  study) set -- --study ;;
  *) echo "Choose pilot or study" >&2; exit 2 ;;
esac
out=$(mktemp build/verify-tiles.XXXXXXXX)
echo "Using $out"
"$cc" -std=c++17 -O3 -Wall -Wextra verification/tile_counts.cpp -o "$out.counts"
"$cc" -std=c++17 -O3 -Wall -Wextra verification/committee_replay.cpp -o "$out.replay"
"$py" -Bu -m unittest tests.test_tiles tests.test_tile_audit
"$py" -IBu tools/tile_files.py verify --oracle "$out.counts" --replay "$out.replay" "$@"
unlink "$out.replay"
unlink "$out.counts"
unlink "$out"
