#!/bin/sh
# Offline checks usable inside the source kit or from the project root.
set -eu
p="${PYTHON:-python3}"
root=build/precision-check
mkdir -p "$root"
case "${1:-quick}" in
  quick|full) ;;
  *) echo "usage: sh tools/audit-precision.sh [quick|full]" >&2; exit 2 ;;
esac
run_check() {
  "$p" -B -I "verification/$1.py" --out "$root/$2.json"
  cmp "$root/$2.json" "results/$2.json"
}
"$p" -B -I verification/missing_constants.py
"$p" -B -I verification/wide.py examples/precision-trillion.json
"$p" -B -I verification/compressed.py results/compressed/critical-64-1.json results/compressed/critical-64-2.json
run_check tolerance tolerance
run_check staircase staircase-verified
run_check sensitivity sensitivity-verified
run_check marginal_limit marginal-limit
"$p" -B -I verification/noise.py examples/precision/derivative.json examples/precision/forecast.json
"$p" -B -I verification/round_proof.py examples/recovery/minimum.json examples/recovery/difference.json
"$p" -B -I verification/envelope.py examples/recovery/guaranteed.json examples/recovery/cube.json examples/recovery/conditional.json
"$p" -B -I tools/signal_weights.py
echo "Checked the main examples, the 128-path obstruction and the signal weights."
if [ "${1:-quick}" = full ]; then
    "$p" -B -I verification/missing_panel.py --src results/missing --seed d7a63e2e9641610fda544484c55970792035a026 --clocks results/missing-cost --out "$root/missing-verified.json"
    cmp results/missing-verified.json "$root/missing-verified.json"
    "$p" -B -I verification/wide_panel.py --folder results/wide --clocks results/wide-cost --out "$root/wide-verified.json"
    cmp results/wide-verified.json "$root/wide-verified.json"
    "$p" -B -I verification/window.py --folder results/window --clocks results/window-cost --out "$root/window-verified.json"
    cmp results/window-verified.json "$root/window-verified.json"
    run_check compressed_panel compressed-verified
    "$p" -B -I verification/envelope.py --folder results/envelope --cost results/envelope-cost --out "$root/envelope-report.json"
    cmp results/envelope-report.json "$root/envelope-report.json"
    echo "All width panels and 4,060 sufficient-gain certificates checked."
fi
