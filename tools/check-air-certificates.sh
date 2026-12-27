#!/bin/sh
set -eu
unset PYTHONPATH
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
py="${PYTHON:-python3}"
mkdir -p build
out=$(mktemp -d build/air-certificate.XXXXXX)
echo "Writing to $out"
src=results/experiment-order
"$py" -I tools/air_lock.py check
case "${1:-check}" in
    check) folder="$src" ;;
    train)
        folder="$out"
        "$py" -Bu -m bench.air_certificates --out "$out/certificates.json" --timing "$out/certificates-time.json"
        cmp "$out/certificates.json" "$src/certificates.json" ;;
    *) echo 'Expected check or train' >&2; exit 2 ;;
esac
"$py" -I -u verification/air_certificates.py --proof "$folder/certificates.json" \
    --clock "$folder/certificates-time.json" --out "$out/certificates-check.json"
cmp "$out/certificates-check.json" "$src/certificates-check.json"
