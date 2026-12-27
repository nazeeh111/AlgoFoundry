#!/bin/sh
set -eu
unset PYTHONPATH
export PYTHONDONTWRITEBYTECODE=1
py="${PYTHON:-python3}"
mkdir -p build
file=$(mktemp build/tiling.XXXXXXXX)
"$py" -Bu -m unittest -v tests.test_dyadic_tiles
"${CXX:-c++}" -O3 -std=c++17 -Wall -Wextra -DNDEBUG verification/dyadic_tiles.cpp -o "$file"
"$file" >"$file.txt"
cmp "$file.txt" results/tiles/bounds.txt
cat "$file.txt"
unlink "$file.txt"
unlink "$file"
if [ -n "${LEAN:-}" ];then
    "$py" -IB verification/tile_lean.py --lean "$LEAN"
else
    echo 'Finite checks complete. Set LEAN for the separate arithmetic proof.'
fi
