#!/bin/sh
# check: independently reproduce every chart, query, optimal weight and label
# train: also compile and fit all six methods from the stripped statements
set -eu
unset PYTHONPATH
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
py="${PYTHON:-python3}"
mkdir -p build
out=$(mktemp -d build/centering.XXXXXX)
echo "Writing to $out"
src=results/centering
"$py" -Bu -m unittest tests.test_center_fit
"$py" -Bu -m bench.centering_data --strip "$out/inputs.json"
cmp "$src/inputs.json" "$out/inputs.json"
case "${1:-check}" in
    check)
        "$py" -I -u tools/center_records.py unpack --work "$out"
        models="$src/models"
        timing="$src/fits" ;;
    train)
        "$py" -Bu -m bench.centering_data --inputs "$out/inputs.json" --out "$out/traces" --timing "$out/times"
        "$py" -I -u tools/center_records.py compare --work "$out"
        models="$out/models"
        timing="$out/fits"
        "$py" -Bu -m bench.center_training --inputs "$out/inputs.json" --folder "$out/traces" --out "$models" --timing "$timing"
        diff -qr "$src/models" "$models" ;;
    *) echo 'Use train or check' >&2; exit 2 ;;
esac
"$py" -I -u verification/centering.py --folder "$out/traces" --times "$out/times" --receipts "$out/proofs"
"$py" -I -u verification/center_fit.py --inputs "$out/inputs.json" --folder "$out/traces" --proofs "$out/proofs" --models "$models" --timings "$timing" --out "$out/check.json"
cmp "$src/check.json" "$out/check.json"
"$py" -I - "$out/check.json" <<'PY'
from pathlib import Path
import json,sys
result=json.loads(Path(sys.argv[1]).read_bytes())
if json.loads(Path("model/centering.json").read_bytes()) != result["training"]["conditional"][-1]["weights"]:
    raise SystemExit("selected weights differ")
print("All learned decisions and trial charges match.")
PY
if [ "${1:-check}" = train ];then
    "$py" -Bu -m bench.witness_center --out "$out/witness.json" --timing "$out/witness-time.json"
    cmp "$src/witness.json" "$out/witness.json"
    "$py" -Bu -m bench.center_budget --inputs "$out/inputs.json" --folder "$out/traces" --out "$out/budget.json" --timing "$out/budget-time.json"
    cmp "$src/budget.json" "$out/budget.json"
fi
"$py" -I -u verification/witness_center.py --model "$src/witness.json" --timing "$src/witness-time.json" --traces "$src/traces.json" --out "$out/control.json"
cmp "$src/witness-check.json" "$out/control.json"
"$py" -I -u verification/center_budget.py --out "$out/budget-check.json"
cmp "$src/budget-check.json" "$out/budget-check.json"
"$py" -Bu -m algofoundry.design_filter examples/light-band.json --out "$out/application.json" >"$out/application.txt"
cmp "$out/application.json" examples/light-band-answer.json
