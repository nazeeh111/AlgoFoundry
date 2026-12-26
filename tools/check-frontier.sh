#!/bin/sh
# Recreate the search learner inside a directory with no target answers.
set -eu
unset PYTHONPATH
export VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
py=$("${PYTHON:-python3}" -c 'import sys;print(sys.executable)')
mkdir -p build
out=$(mktemp -d build/frontier.XXXXXX)
echo "Writing to $out"
mode="${1:-primary}"
case "$mode" in
 primary) set -- --methods binary ;;
 all) set -- ;;
 *) echo "Use primary or all" >&2;exit 2 ;;
esac
mkdir -p "$out/src/algofoundry" "$out/src/bench"
cp algofoundry/*.py "$out/src/algofoundry/"
cp bench/frontier_training.py "$out/src/bench/"
"$py" -Bu -m bench.frontier_training --strip "$out/src/inputs.json"
(
    cd "$out/src"
    test ! -d results && test ! -d model
    "$py" -Bu -m bench.frontier_training --inputs inputs.json --out runs --timing clock "$@"
)
for path in "$out"/src/runs/*.json; do
    cmp "$path" "results/frontier/$(basename "$path")"
done
"$py" -I - "$out/src/runs/binary.json" <<'PY'
import json,sys
from pathlib import Path
book=json.loads(Path(sys.argv[1]).read_bytes())
x=book['stages'][-1]['chosen']
assert (json.dumps(x,sort_keys=True,separators=(',',':'))+'\n').encode()==Path('model/frontier.json').read_bytes()
PY
"$py" -I -u verification/frontier.py "$@" --root "$out/src/runs" --timing "$out/src/clock" --out "$out/check.json"
if [ "$mode" = primary ]; then
    cmp results/frontier-check.json "$out/check.json"
else
    cmp results/frontier-all-check.json "$out/check.json"
fi
