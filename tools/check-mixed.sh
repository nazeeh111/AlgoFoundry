#!/bin/sh
# Verify the unrestricted integer layout census in place.
set -eu
py="${PYTHON:-python3}"
cc="${CXX:-c++}"
mkdir -p build
tag=$(mktemp build/mixed.XXXXXXXX)
echo "Checking with $tag"
"$cc" -std=c++17 -O3 -DNDEBUG -Wall -Wextra bench/mixed_tiles.cpp -o "$tag.solve"
"$cc" -std=c++17 -O3 -DNDEBUG -Wall -Wextra verification/mixed_enum.cpp -o "$tag.enum"
"$py" -IBu verification/mixed_tiles.py --driver "$tag.solve" --reference "$tag.enum" "$@"
unlink "$tag.solve"
unlink "$tag.enum"
unlink "$tag"
