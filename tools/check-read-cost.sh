#!/bin/sh
# Static audit or a new benchmark on the same 816 inputs.
set -eu
unset PYTHONPATH
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
py="${PYTHON:-python3}"
mkdir -p build
out=$(mktemp -d build/read-cost.XXXXXX)
echo "Writing to $out"
"$py" -Bu -m unittest tests.test_read_cost
case "${1:-check}" in
  measure)
    "$py" -Bu -m bench.read_cost --out "$out/times"
    "$py" -I -u verification/read_cost.py --root "$out/times" --out "$out/audit.json"
    "$py" -I - "$out/audit.json" <<'PY'
import json,sys
from pathlib import Path
a,b=(json.loads(Path(p).read_bytes()) for p in ("results/read-cost-check.json",sys.argv[1]))
for family in a:
    for item in ("tasks","paths","success","work"):
        if a[family][item]!=b[family][item]:
            raise SystemExit("billing changed")
print("All workload and outcome totals match. Times are machine dependent.")
PY
    ;;
  check)
    "$py" -I -u verification/read_cost.py --out "$out/audit.json"
    cmp "$out/audit.json" results/read-cost-check.json ;;
  *) echo 'Use measure or check' >&2; exit 2 ;;
esac
