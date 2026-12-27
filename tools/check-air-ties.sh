#!/bin/sh
set -eu
unset PYTHONPATH
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
py="${PYTHON:-python3}"
mkdir -p build
dst=$(mktemp -d build/air-ties.XXXXXX)
echo "Writing to $dst"
src=results/experiment-order
"$py" -I tools/air_lock.py check
"$py" -Bu -m unittest tests.test_shared_ties
case "${1:-check}" in
    check) folder="$src" ;;
    train)
        folder="$dst"
        "$py" -Bu -m bench.air_ties --out "$dst/ties.json" --timing "$dst/ties-time.json"
        cmp "$dst/ties.json" "$src/ties.json" ;;
    *) echo 'Expected check or train' >&2; exit 2 ;;
esac
"$py" -I -u verification/air_ties.py --source "$folder/ties.json" \
    --timing "$folder/ties-time.json" --out "$dst/ties-check.json"
cmp "$dst/ties-check.json" "$src/ties-check.json"
