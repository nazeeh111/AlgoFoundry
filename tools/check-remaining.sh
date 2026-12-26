#!/bin/sh
# Refit on all 176 paths in three exposed problems. Replay all 180 comparisons.
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
p="${PYTHON:-python3}"
dir=build/remaining
mkdir -p "$dir"
"$p" -m algofoundry.remaining --out "$dir/fits"
diff -qr results/remaining "$dir/fits"
cmp model/remaining.json "$dir/fits/rules.json"
"$p" -I verification/remaining.py --model "$dir/fits/rules.json" --history "$dir/fits/stages.json" --out "$dir/limit.json"
cmp results/remaining-limit.json "$dir/limit.json"
"$p" -m bench.remaining_panel --source "$dir/fits/stages.json" --proof "$dir/limit.json" --out "$dir/panel.json"
cmp results/remaining-panel.json "$dir/panel.json"
"$p" -I verification/remaining_panel.py --out "$dir/replay.json"
cmp results/remaining-verified.json "$dir/replay.json"
"$p" -m algofoundry.predict examples/prediction/remaining-cycle.json --remaining --proof "$dir/cycle.json"
"$p" -I verification/prediction.py "$dir/cycle.json"
"$p" -I verification/three_conditions.py > "$dir/three.json"
cmp results/three-conditions.json "$dir/three.json"
echo "Fit, exclusions, decisions and proof verified"
