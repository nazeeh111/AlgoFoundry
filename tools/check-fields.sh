#!/bin/sh
# Run from the repository root. No language weights are needed for
# checking the recorded logits. Full inference requires the pinned GGUF.
set -eu
export VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
unset PYTHONPATH
py="${PYTHON:-python3}"
mode="${1:-check}"
seed=a9835f1b69acbc6c37a9531bc0c77f8c52b756a2
case "$mode" in check|local|frozen|effects|read|all) ;; *) echo "Expected check, local, frozen, effects, read or all" >&2; exit 2;; esac
mkdir -p build
out=$(mktemp -d build/fields.XXXXXX)
echo "Writing to $out"
if [ "$mode" = local ] || [ "$mode" = all ]; then
    "$py" -B -u -m bench.field_trial --seed "$seed" --out "$out/field" --timing "$out/timing"
    cmp "$out/field/run.json" results/fields/run.json
    diff -qr results/fields/cases "$out/field/cases"
fi
if [ "$mode" = frozen ] || [ "$mode" = all ]; then
    file="${2:?Supply the pinned Qwen3-0.6B Q4_K_M GGUF as the second argument}"
    if [ "$mode" = frozen ]; then
        mkdir -p "$out/field" "$out/timing"
        cp results/fields/run.json "$out/field/"
        cp -R results/fields/cases "$out/field/"
    fi
    "$py" -B -u -m bench.field_trial --seed "$seed" --out "$out/field" --timing "$out/timing" --frozen "$file"
    diff -qr results/fields/frozen "$out/field/frozen"
fi
if [ "$mode" != effects ] && [ "$mode" != read ]; then
    "$py" -I -u verification/field_panel.py --seed "$seed" --root results/fields --out "$out/audit.json"
    cmp "$out/audit.json" results/fields/audit.json
    "$py" -B -m bench.field_metrics --root results/fields --out "$out/summary.json"
    cmp "$out/summary.json" results/fields/summary.json
    "$py" -I -u verification/field_clocks.py --out "$out/clocks.json"
    cmp "$out/clocks.json" results/field-clocks.json
fi
if [ "$mode" = effects ] || [ "$mode" = all ]; then
    "$py" -I -u verification/field_effects.py --source-only --out "$out/weights.json"
    cmp results/tied-source.json "$out/weights.json"
    "$py" -I -u verification/field_effects.py --weights "$out/weights.json" --out "$out/effects.json"
    cmp results/field-effects.json "$out/effects.json"
fi
if [ "$mode" = read ] || [ "$mode" = all ]; then
    "$py" -B -u -m bench.read_transfer --out "$out/orders" --timing "$out/order-clock"
    diff -qr results/read-transfer "$out/orders"
    "$py" -I -u verification/read_transfer.py --timing results/read-transfer-time --out "$out/order-check.json"
    cmp results/read-transfer-check.json "$out/order-check.json"
fi
