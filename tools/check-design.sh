#!/bin/sh
# No complete table of deletion outcomes or terminal prices is supplied.
set -eu
export VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export PYTHONDONTWRITEBYTECODE=1
py="${PYTHON:-python3}"
mkdir -p build
out=$(mktemp -d build/design.XXXXXX)
echo "Writing to $out"
"$py" -m unittest discover -s tests -p test_anticipate.py -v
"$py" -m algofoundry.experiment_design --out "$out/plans" --timing "$out/timing.json" --export "$out/model.json"
cmp model/acquisition.json "$out/model.json"
diff -qr results/design/plans "$out/plans"
for mode in fitted reversed lex next ; do
    "$py" -I verification/plans.py --root "$out/plans" --mode "$mode" --out "$out/$mode.json"
    cmp "results/design/checked/$mode.json" "$out/$mode.json"
done
echo "Reproduced four experiment design methods and independently verified the observed outcomes"
