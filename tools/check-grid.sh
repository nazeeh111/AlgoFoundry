#!/bin/sh
# Rebuild in project-owned storage. A timing rerun needs a fresh output path.
set -eu
mkdir -p build/geometry
cxx="${CXX:-c++}"
py="${PYTHON:-python3}"
"$py" -B -m unittest discover -s tests -p test_grid_min.py
"$py" -B -m unittest discover -s tests -p test_trace_fit.py
"$cxx" -std=c++20 -O2 -Wall -Wextra -Wpedantic tests/grid_min.cpp -o build/geometry/grid-test
build/geometry/grid-test
"$py" -I verification/grid.py --binary build/geometry/grid-test
if [ "$#" = 1 ]; then
    "$cxx" -std=c++20 -O3 -DNDEBUG bench/grid_time.cpp -o build/geometry/timing
    seed=$("$py" -c "print(int('201f0962bb64',16))")
    "$py" -I bench/grid_time.py --binary build/geometry/timing --seed "$seed" --out "$1"
    "$py" -I verification/grid.py --binary build/geometry/grid-test --root "$1"
    "$py" -I - "$1" <<'PY'
import json
import sys
from pathlib import Path

for name in Path("results/grid-time").glob("*-*.json"):
    old = json.loads(name.read_bytes())
    new = json.loads((Path(sys.argv[1])/name.name).read_bytes())
    for k in ("inputs","answers"):
        if old[k] != new[k]:
            raise ValueError(f"{name.name} {k}")
print("All new answer digests match the public run")
PY
fi
