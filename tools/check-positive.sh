#!/bin/sh
set -eu
unset PYTHONPATH
export VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
py="${PYTHON:-python3}"
mkdir -p build
out=$(mktemp -d build/positive.XXXXXX)
echo "Writing to $out"
case "${1:-check}" in
    train)
        "$py" -Bu -m bench.balance --out "$out/balance.json" --timing "$out/meter-clock.json"
        cmp results/balance.json "$out/balance.json"
        "$py" -Bu -m bench.positive --out "$out/positive" --timing "$out/proofs-clock.json"
        diff -qr results/positive "$out/positive"
        "$py" -Bu -m bench.proof_change --root "$out/positive" --out "$out/factors" --timing "$out/factor-clock.json"
        diff -qr results/proof-change "$out/factors"
        ;;
    check) ;;
    *) echo "Use check or train" >&2; exit 2 ;;
esac
"$py" -I -u verification/balance.py --out "$out/balance-check.json"
cmp "$out/balance-check.json" results/balance-check.json
"$py" -I -u verification/positive.py --out "$out/positive-check.json"
cmp "$out/positive-check.json" results/positive-check.json
