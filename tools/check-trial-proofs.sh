#!/bin/sh
# Recompute physical prices and both sides of each exact label bound.
set -eu
unset PYTHONPATH
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
py="${PYTHON:-python3}"
mkdir -p build
out=$(mktemp -d build/disclosure.XXXXXX)
echo "Writing to $out"
root=results/experiment-order
case "${1:-check}" in
    check) src="$root" ;;
    train)
        src="$out"
        "$py" -Bu -m bench.trial_proofs --out "$out/evidence.json" --timing "$out/evidence-times.json"
        cmp "$out/evidence.json" "$root/evidence.json" ;;
    *) echo 'Use check or train' >&2; exit 2 ;;
esac
"$py" -I -u verification/trial_proofs.py --source "$src/evidence.json" \
    --timing "$src/evidence-times.json" --out "$out/evidence-check.json"
cmp "$out/evidence-check.json" "$root/evidence-check.json"
