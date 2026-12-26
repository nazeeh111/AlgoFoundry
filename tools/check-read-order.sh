#!/bin/sh
# Rebuild the training input in a directory without any terminal prices.
set -eu
export VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
unset PYTHONPATH
py=$("${PYTHON:-python3}" -c 'import sys;print(sys.executable)')
mkdir -p build
out=$(mktemp -d build/read-order.XXXXXX)
echo "Writing to $out"
mkdir -p "$out/algofoundry" "$out/bench" "$out/results/measurement-model" "$out/results/unpriced"
cp algofoundry/*.py "$out/algofoundry/"
cp bench/unpriced.py bench/fit_dispatch.py bench/fit_order.py "$out/bench/"
cp results/correction-inputs.json results/unpriced-sequence.json "$out/results/"
"$py" -I - "$out" <<'PY'
from pathlib import Path
import json
import sys

r=Path(sys.argv[1])/"results"
def strip(fn,project):
    q=project(json.loads((Path("results")/fn).read_bytes()))
    (r/fn).write_text(json.dumps(q))

strip("unpriced/balanced.json",lambda d: {"inputs":d["inputs"]})
strip("measurement-model/batch.json",lambda d:[
    dict(task=row["task"],geometry=dict(bits=row["geometry"]["bits"],
         real=row["geometry"]["real"],spec={"tolerance":row["geometry"]["spec"]["tolerance"]}))
    for row in d])
PY
(
    cd "$out"
    "$py" -B -m bench.fit_dispatch --out results/read-store --timing store-time.json
    "$py" -B -m bench.fit_order --out results/read-order --timing order-time.json
)
diff -qr results/read-store "$out/results/read-store"
diff -qr results/read-order "$out/results/read-order"
cmp model/read-order.json "$out/results/read-order/program.json"
"$py" -I verification/dispatch.py --out "$out/store.json"
cmp results/read-store-check.json "$out/store.json"
"$py" -I verification/query_order.py --out "$out/order.json"
cmp results/read-order-check.json "$out/order.json"
