#!/bin/sh
# Run in the checkout root. New calculations write into a fresh build subdirectory.
set -eu
unset PYTHONPATH
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
py="${PYTHON:-python3}"
cpp="${CXX:-c++}"
src=results/experiment-order
part="${1:-pilot}"
mode="${2:-check}"
case "$part" in
    source) seed=pilot ;;
    pilot) seed=development ;;
    study) seed=$("$py" -I tools/air_lock.py check) ;;
    *) echo 'Expected source, pilot or study' >&2; exit 2 ;;
esac
case "$mode" in
    train|check) ;;
    *) echo 'Expected train or check' >&2; exit 2 ;;
esac
mkdir -p build
out=$(mktemp -d build/acquisition.XXXXXX)
echo "Writing to $out"
if [ "$part" != source ]; then
    "$cpp" -O3 -std=c++17 -Wall -Wextra verification/air_frames.cpp -o "$out/frames"
    "$py" -I tools/order_records.py unpack pilot --archive "$src/pilot.json" --folder "$out/development"
    "$py" -I -u verification/air_data.py pilot --root "$out/development/inputs" --timing "$out/development/hours" --writer "$out/frames" --out "$out/pilot-proof.json"
    cmp "$out/pilot-proof.json" "$src/pilot-proof.json"
fi
if [ "$mode" = check ]; then
    "$py" -I tools/order_records.py unpack "$part" --archive "$src/$part.json" --folder "$out"
else
    if [ "$part" != source ]; then
        "$py" -Bu -m bench.air_oracle "$part" --out "$out/inputs" --timing "$out/hours"
    fi
    "$py" -Bu -m bench.order_panel "$part" --inputs "$out/inputs" --seed "$seed" --out "$out/experiments" --timing "$out/timing"
    "$py" -I tools/order_records.py unpack "$part" --archive "$src/$part.json" --folder "$out/previous"
    diff -qr "$out/experiments" "$out/previous/experiments"
fi
if [ "$part" != source ]; then
    if [ "$part" = pilot ] && [ "$mode" = check ]; then
        cmp "$out/pilot-proof.json" "$src/pilot-proof.json"
    else
        "$py" -I -u verification/air_data.py "$part" --root "$out/inputs" --timing "$out/hours" --writer "$out/frames" --out "$out/$part-cases.json"
        cmp "$out/$part-cases.json" "$src/$part-proof.json"
    fi
fi
"$py" -I -u verification/order_panel.py "$part" --seed "$seed" \
    --pilot "$out/development/inputs" --pilot-audit "$out/pilot-proof.json" \
    --inputs "$out/inputs" --audit "$out/study-cases.json" \
    --experiments "$out/experiments" --timing "$out/timing" --out "$out/check.json"
cmp "$out/check.json" "$src/$part-check.json"
