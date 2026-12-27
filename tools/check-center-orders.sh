#!/bin/sh
# 64 distinct stateful prefixes, with a separate full-data proof at each one.
set -eu
unset PYTHONPATH
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
py="${PYTHON:-python3}"
mkdir -p build
out=$(mktemp -d build/curriculum.XXXXXX)
echo "Writing to $out"
src=results/centering
case "${1:-check}" in
   check)
       "$py" -Bu -m tools.center_curricula unpack --folder "$out" ;;
   train)
       "$py" -I -u tools/center_records.py unpack --work "$out"
       "$py" -Bu -m bench.center_order --inputs "$src/inputs.json" --folder "$out/traces" --out "$out/orders" --timing "$out/order-times"
       "$py" -Bu -m tools.center_curricula compare --folder "$out" ;;
   *) echo 'Use check or train' >&2; exit 2 ;;
esac
"$py" -I -u verification/center_order.py --folder "$out/orders" --timing "$out/order-times" --out "$out/check.json"
cmp "$out/check.json" "$src/orders-check.json"
