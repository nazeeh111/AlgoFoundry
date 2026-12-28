#!/bin/sh
# Run inside the project or the anc/ directory of the small paper kit.
set -eu
py="${PYTHON:-python3}"
cc="${CXX:-c++}"
"$py" -IBu verification/space_arithmetic.py
"$py" -IBu verification/space_second.py
"$py" -IBu verification/space_layouts.py
mkdir -p build
solve=$(mktemp build/space-solve.XXXXXXXX)
enumerate=$(mktemp build/space-enum.XXXXXXXX)
front=$(mktemp build/space-front.XXXXXXXX)
trap 'unlink "$solve"; unlink "$enumerate"; unlink "$front"' EXIT
"$cc" -std=c++17 -Wall -Wextra -O3 -DNDEBUG bench/mixed_tiles.cpp -o "$solve"
"$cc" -std=c++17 -Wall -Wextra -O3 -DNDEBUG verification/mixed_enum.cpp -o "$enumerate"
"$cc" -std=c++17 -Wall -Wextra -O3 -DNDEBUG bench/slot_frontier.cpp -o "$front"
"$py" -IBu verification/slot_frontier.py --front "$front" --budget "$solve"
"$py" -IBu verification/space_table.py --driver "$solve" --reference "$enumerate" --front "$front"
