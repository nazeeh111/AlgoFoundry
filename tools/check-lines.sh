#!/bin/sh
# Run the complete, preregistered workload, then check every terminal cost
# and compare all predictions and summary statistics to the released ones.
set -eu
export VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
py="${PYTHON:-python3}"
mkdir -p build
tmp=$(mktemp -d build/lines.XXXXXX)
echo "Writing to $tmp"
"$py" -m unittest discover -s tests -p test_line_transfer.py -v
"$py" -m bench.line_trial --out "$tmp/data" --timing "$tmp/timing.json"
"$py" -m bench.line_metrics --input "$tmp/data" --timing "$tmp/timing.json" \
    --out "$tmp/data/summary.json" --effort "$tmp/effort.json"
"$py" -I verification/line_trial.py --input "$tmp/data" --out "$tmp/data/verified.json"
diff -qr "$tmp/data" results/line-test
