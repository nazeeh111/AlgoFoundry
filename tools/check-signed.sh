#!/bin/sh
# From the checkout root. Regenerating the frozen predictions is optional.
set -eu
unset PYTHONPATH
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
py="${PYTHON:-python3}"
mode="${1:-check}"
seed=54dc7d42fd8fb83e364edb9a18610c03c7adedd6
case "$mode" in check|local|frozen|all) ;; *) echo "Use check, local, frozen or all" >&2; exit 2 ;; esac
mkdir -p build
out=$(mktemp -d build/signed.XXXXXX)
echo "Writing to $out"
if [ "$mode" = local ] || [ "$mode" = all ]; then
    for step in reference local; do
        "$py" -Bu -m bench.signed_study "$step" --seed "$seed" --out "$out/run" --timing "$out/time"
        diff -qr "results/signed/$step" "$out/run/$step"
    done
    cmp results/signed/run.json "$out/run/run.json"
    cmp results/signed/models.json "$out/run/models.json"
fi
if [ "$mode" = frozen ] || [ "$mode" = all ]; then
    gguf="${2:?Supply the pinned Qwen3-0.6B Q4_K_M file as the second argument}"
    if [ "$mode" = frozen ]; then
        mkdir -p "$out/run" "$out/time"
        cp results/signed/run.json "$out/run/"
        cp -R results/signed/reference "$out/run/"
        cp -R results/signed-time/reference "$out/time/"
    fi
    if [ -n "${3:-}" ]; then
        set -- --cache "$3"
    else
        set --
    fi
    "$py" -Bu -m bench.signed_study language --seed "$seed" --out "$out/run" \
        --timing "$out/time" --weights "$gguf" --workers "${WORKERS:-1}" "$@"
    diff -qr results/signed/language "$out/run/language"
    echo "Every frozen prediction and prompt receipt matched."
    if [ "$mode" = frozen ]; then exit 0; fi
fi
# Recompute the independent proposal audit, every cost, sign tail,
# and registered decision. Report stored times separately from outputs.
"$py" -I -u verification/signed_study.py --seed "$seed" --out results/signed \
    --timing results/signed-time --folder results/frontier --report "$out/audit.json"
cmp "$out/audit.json" results/signed/audit.json
"$py" -Bu -m bench.signed_metrics --root results/signed --timing results/signed-time \
    --out "$out/summary.json" --clocks "$out/clocks.json"
cmp "$out/summary.json" results/signed/summary.json
cmp "$out/clocks.json" results/signed-time/report.json
"$py" -I -u verification/signed_results.py --root results/signed --out "$out/check.json"
cmp "$out/check.json" results/signed-check.json
"$py" -I -u verification/signed_failures.py --out "$out/failures.json"
cmp "$out/failures.json" results/signed-failures.json
