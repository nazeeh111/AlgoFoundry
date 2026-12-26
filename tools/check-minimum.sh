#!/bin/sh
# For a discovery rerun install requirements-signals.txt or set SOLVER_PYTHON.
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
py="${PYTHON:-python3}"
solver="${SOLVER_PYTHON:-$py}"
mkdir -p build
tmp=$(mktemp -d build/minimum.XXXXXX)
echo "Writing to $tmp"
root=results/minimum-log
"$py" -m unittest discover -s tests -p test_minimum_log.py -v
"$py" -I verification/minimum_log.py --upper-only --out "$tmp/upper.json"
"$py" -I verification/minimum_log.py --out "$tmp/checked.json"
"$py" -I verification/minimum_log.py --lower "$root/shorter.json" --out "$tmp/shorter-check.json"
for file in upper checked shorter-check; do cmp "$root/$file.json" "$tmp/$file.json"; done
if [ "${1:-check}" = all ]; then
    "$py" -I verification/indispensable.py --out "$tmp/indispensable.json"
    cmp "$root/indispensable.json" "$tmp/indispensable.json"
    "$py" -m bench.align_evidence --out "$tmp/alignment.json"
    cmp "$root/alignment.json" "$tmp/alignment.json"
    "$solver" -m bench.minimum_log --out "$tmp/search" --timing "$tmp/timing.json"
    "$py" -I verification/minimum_log.py --retained "$tmp/search/retained.json" \
        --lower "$tmp/search/audit-labels.json" --out "$tmp/discovered.json"
    for file in measured retained audit-labels history; do
        cmp "$root/$file.json" "$tmp/search/$file.json"
    done
fi
