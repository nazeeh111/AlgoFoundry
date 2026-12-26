#!/bin/sh
# Independent verification by default. "train" also reconstructs every
# fitted policy from its training schedule and regenerated proof menu.
set -eu
unset PYTHONPATH
export VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
py="${PYTHON:-python3}"
mkdir -p build
out=$(mktemp -d build/proof-map.XXXXXX)
echo "Writing to $out"
case "${1:-check}" in
    train)
        "$py" -Bu -m bench.proof_map --out "$out/map.json" --timing "$out/map-time.json"
        cmp "$out/map.json" results/program-map.json
        "$py" -Bu -m bench.proof_game --out "$out/game.json" --timing "$out/game-time.json"
        cmp "$out/game.json" results/proof-game.json
        ;;
    check) ;;
    *) echo "Use check or train" >&2; exit 2 ;;
esac
"$py" -I -u verification/library.py --out "$out/library.json"
cmp "$out/library.json" results/program-map-check.json
"$py" -I -u verification/proof_game.py --out "$out/saddle.json"
cmp "$out/saddle.json" results/proof-game-check.json
"$py" -Bu -m unittest tests.test_proof_map
