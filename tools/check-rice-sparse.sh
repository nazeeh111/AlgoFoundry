#!/bin/sh
# Verify the evidence, rebuild the native experiments and optionally retime.
set -eu
unset PYTHONPATH
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
py="${PYTHON:-python3}"
cpp="${CXX:-c++}"
case "${1:-check}" in
    check|full|timing) ;;
    *) echo 'Expected check, full or timing' >&2; exit 2 ;;
esac
mkdir -p build
out=$(mktemp -d build/rice-sparse.XXXXXX)
echo "Writing to $out"
ref=results/rice
"$py" -Bu -m algofoundry.rice_clock 64 16 >"$out/clock.json"
"$py" -Bu -m algofoundry.rice_stationary 64 16 >"$out/unclocked.json"
for file in clock.json unclocked.json; do cmp "$out/$file" "$ref/$file"; done
"$py" -I -u verification/rice_stationary.py "$out/unclocked.json" --out "$out/unclocked-check.json"
cmp "$out/unclocked-check.json" "$ref/unclocked-check.json"
"$py" -Bu -m unittest tests.test_stationary tests.test_rice_clock tests.test_layout
"$cpp" -std=c++17 -O3 -Wall -Wextra verification/rice_refresh.cpp -o "$out/refresh"
"$cpp" -std=c++17 -O3 -Wall -Wextra verification/rice_chunks.cpp -o "$out/chunks"
"$out/chunks" >"$out/chunk-check.txt"
cmp "$out/chunk-check.txt" "$ref/chunk-check.txt"
"$cpp" -std=c++17 -O3 -Wall -Wextra verification/rice_tile.cpp -o "$out/packed"
"$out/packed" >"$out/packed.txt"
cmp "$out/packed.txt" "$ref/packed.txt"
head -n 4 "$out/packed.txt" >"$out/tile-check.txt"
echo OK >>"$out/tile-check.txt"
cmp "$out/tile-check.txt" "$ref/tile-check.txt"
"$py" -Bu -m algofoundry.rice_layout --out "$out/layout.json" --timing "$out/layout-time.json"
cmp "$out/layout.json" "$ref/layout.json"
"$cpp" -std=c++17 -O3 -Wall -Wextra verification/rice_layout.cpp -o "$out/search"
"$out/search" >"$out/layout-independent.txt"
cmp "$out/layout-independent.txt" "$ref/layout-independent.txt"
"$py" -I -u verification/rice_layout.py "$out/layout.json" "$out/layout-independent.txt"
record="$ref/refresh.txt"
if [ "${1:-check}" = check ]; then
    "$out/refresh"
else
    "$out/refresh" full >"$out/refresh.txt"
    cmp "$out/refresh.txt" "$record"
    record="$out/refresh.txt"
fi
"$py" -I -u verification/rice_clock.py "$out/clock.json" --native "$record" --output "$out/clock-check.json"
cmp "$out/clock-check.json" "$ref/clock-check.json"
"$py" -I -u verification/rice_speed.py --base "$ref/timing.json" --chunks "$ref/chunks.json" --phase "$ref/phase.json" --tiles "$ref/tiles.json" --mixed "$ref/mixed.json"
if [ "${1:-check}" = timing ]; then
    "$cpp" -std=c++17 -O3 -DNDEBUG -Wall -Wextra bench/rice_speed.cpp -o "$out/speed"
    "$py" -Bu -m bench.rice_speed --binary "$out/speed" --compiler "$cpp" --output "$out/timing.json"
    "$py" -Bu -m bench.rice_speed --binary "$out/speed" --compiler "$cpp" --chunks --output "$out/chunks.json"
    "$py" -Bu -m bench.rice_speed --binary "$out/speed" --compiler "$cpp" --phase --output "$out/phase.json"
    "$py" -Bu -m bench.rice_speed --binary "$out/speed" --compiler "$cpp" --tiles --output "$out/tiles.json"
    "$py" -Bu -m bench.rice_speed --binary "$out/speed" --compiler "$cpp" --mixed --output "$out/mixed.json"
    "$py" -I -u verification/rice_speed.py --base "$out/timing.json" --chunks "$out/chunks.json" --phase "$out/phase.json" --tiles "$out/tiles.json" --mixed "$out/mixed.json"
fi
