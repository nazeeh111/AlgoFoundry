#!/bin/sh
set -eu
unset PYTHONPATH
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
py="${PYTHON:-python3}"
cpp="${CXX:-c++}"
mkdir -p build
out=$(mktemp -d build/priority.XXXXXX)
echo "Writing to $out"
src=results/experiment-order
"$cpp" -std=c++17 -O3 -Wall -Wextra verification/trial_queries.cpp -o "$out/native"
case "${1:-check}" in
    check) folder="$src" ;;
    train)
        folder="$out"
        "$py" -Bu -m bench.trial_training --out "$out/train.json" --timing "$out/train-clock.json"
        "$py" -Bu -m bench.trial_priority --out "$out/fit.json" --timing "$out/train-time.json"
        "$py" -I tools/order_records.py unpack pilot --archive "$src/pilot.json" --folder "$out/pilot"
        "$py" -Bu -m bench.order_panel controls --inputs "$out/pilot/inputs" --out "$out/controls.json" --timing "$out/control-clocks.json"
        for k in train fit controls; do cmp "$src/$k.json" "$out/$k.json"; done ;;
    *) echo 'Expected check or train' >&2; exit 2 ;;
esac
"$py" -I -u verification/trial_queries.py --source "$folder/train.json" --timing "$folder/train-clock.json" \
      --executable "$out/native" --out "$out/clock-check.json"
cmp "$out/clock-check.json" "$src/clock-check.json"
