#!/bin/sh
set -eu
unset PYTHONPATH
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
py="${PYTHON:-python3}"
cpp="${CXX:-c++}"
mkdir -p build
out=$(mktemp -d build/rice.XXXXXX)
echo "Writing to $out"
"$py" -Bu -m algofoundry.rice_summary 64 16 >"$out/states.json"
cmp "$out/states.json" results/rice/states.json
"$py" -I -u verification/rice_states.py --tiny "$out/states.json"
"$py" -Bu -m unittest tests.test_rice_space tests.test_air_codec
"$cpp" -std=c++17 -O3 -Wall -Wextra verification/rice_words.cpp -o "$out/words"
case "${1:-check}" in
    check) "$out/words" ;;
    full) "$out/words" full >"$out/all.txt"
          grep -qx OK "$out/all.txt"
          cat "$out/all.txt" ;;
    *) echo 'Expected check or full' >&2; exit 2 ;;
esac
