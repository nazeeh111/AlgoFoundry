#!/bin/sh
# Numerical and inverse-design studies. Run from the repository root.
set -eu
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
p="${PYTHON:-python3}"
numeric="${PYTHON_NUMERIC:-$p}"
cxx="${CXX:-c++}"
root=build/signal-study
marginal=b16401ed0d5d395aea00402be4dc023b0b3348de
pilot=935408a47b50c0526bbf19ae492c543c9d0b1404
seed=d7a63e2e9641610fda544484c55970792035a026
section=135c1b6b1e43649138f56fa61fd373d31031bc40
mkdir -p "$root"

compare_dir() {
    diff -qr "results/$1" "$root/$1"
    printf '%s\n' "$1 matched"
}
compare_export() {
    cmp "model/$1.json" "$root/export/$1.json"
    cmp "model/$1.safetensors" "$root/export/$1.safetensors"
}

case "${1:-signals}" in
  scans|guards|period|precision|rounding|pilots|widths|windows|compressed|sensitivity|envelope|marginal-fit|marginal|signals|signal-check|external|refresh-times) ;;
  *) echo 'Choose scans, guards, period, precision, rounding, pilots, widths, windows, compressed, sensitivity, envelope, marginal-fit, marginal, external, refresh-times, signal-check or signals.' >&2; exit 2;;
esac
case "${1:-signals}" in
  signal-check|signals)
    "$p" -I verification/gaussian.py --out "$root/gaussian-bounds.json"
    cmp results/gaussian-bounds.json "$root/gaussian-bounds.json"
    "$p" -I verification/missing_constants.py
    "$p" -I tools/signal_weights.py
    "$p" -I verification/wide.py examples/precision-trillion.json
    "$p" -I verification/compressed.py results/compressed/critical-64-1.json results/compressed/critical-64-2.json
    "$p" -I verification/sensitivity.py --out "$root/sensitivity-verified.json"
    cmp results/sensitivity-verified.json "$root/sensitivity-verified.json"
    "$p" -I verification/round_proof.py examples/recovery/minimum.json examples/recovery/difference.json
    "$p" -I verification/envelope.py examples/recovery/cube.json examples/recovery/conditional.json examples/recovery/guaranteed.json
    "$p" -I verification/round_report.py --out "$root/round-report.json"
    cmp results/round-report.json "$root/round-report.json"
    "$p" -I verification/table_checks.py --docs docs --paper paper/precision/precision.tex --out "$root/precision-tables.json"
    cmp results/precision-tables.json "$root/precision-tables.json"
    "$p" -I verification/round_obstruction.py --out "$root/round-obstruction.json"
    cmp results/round-obstruction.json "$root/round-obstruction.json"
    "$p" -I verification/noise.py results/short-proofs/*.json results/section-proofs/*.json examples/precision/*.json
    "$p" -m verification.filter_c --extra examples/precision/derivative.json examples/precision/forecast.json --report "$root/filter-c.json"
    cmp results/filter-c.json "$root/filter-c.json"
    "$p" -I tools/demo_precision.py
    node tests/precision.cjs
    "$p" -I tools/demo_width.py
    node tests/width.cjs
    "$p" -I tools/demo_contrast.py
    node tests/contrast.cjs
    "$p" -I verification/tolerance.py --out "$root/tolerance.json"
    cmp results/tolerance.json "$root/tolerance.json"
    "$p" -I verification/staircase.py --out "$root/staircase-verified.json"
    cmp results/staircase-verified.json "$root/staircase-verified.json"
    "$p" -I verification/marginal_limit.py --out "$root/marginal-limit.json"
    cmp results/marginal-limit.json "$root/marginal-limit.json"
    "$p" -I verification/marginal_report.py --seed "$marginal" --panel results/marginal-panel --prices results/marginal-inference-cost --audit results/marginal-audit.json --out "$root/marginal-report.json"
    cmp results/marginal-report.json "$root/marginal-report.json"
    "$p" -I verification/section_report.py --out "$root/section-report.json"
    cmp results/section-report.json "$root/section-report.json"
    "$p" -m verification.section_shift --out "$root/section-shift.json"
    cmp results/section-shift.json "$root/section-shift.json"
    ;;
esac

case "${1:-signals}" in
  scans|signals)
    "$cxx" -O3 -std=c++17 -Wall -Wextra -pedantic kernels/scan_search.cpp -o build/scan_search
    "$p" -m algofoundry.train_scan --out "$root/scan"
    compare_dir scan
    cmp model/scan.json "$root/scan/scan.json"
    "$p" -m algofoundry.scan_extension --src "$root/scan" --out "$root/scan-expanded"
    compare_dir scan-expanded
    cmp model/scan-expanded.json "$root/scan-expanded/selected.json"
    "$p" -m algofoundry.scan_search --seed 95294edfedfdf6d86d2a47b2583c1113f859abc7 --out "$root/scan-search"
    compare_dir scan-search
    "$p" -m algofoundry.scan_hosts --root "$root/scan-search" --out "$root/scan-graphs"
    compare_dir scan-graphs
    "$p" -m algofoundry.scan_bound --source "$root/scan-search" --out "$root/scan-bound.json"
    cmp results/scan-bound.json "$root/scan-bound.json"
    "$p" -m algofoundry.scan_certified --file "$root/scan-bound.json" --out "$root/scan-certified"
    compare_dir scan-certified
    "$p" -I verification/scan.py --root "$root/scan"
    "$p" -I verification/scan_extension.py --root "$root/scan-expanded" --previous "$root/scan"
    "$p" -I verification/scan_search.py --root "$root/scan-search"
    "$p" -I verification/scan_bound.py --file "$root/scan-bound.json" --source "$root/scan-search/summary.json"
    "$p" -I verification/scan_graphs.py --root "$root/scan-graphs" --extra "$root/scan-certified" --summary "$root/scan-search/summary.json" --bounds "$root/scan-bound.json"
    "$p" -I verification/module_rows.py
    ;;
esac
case "${1:-signals}" in
  guards|signals)
    "$p" -m algofoundry.train_guard --out "$root/guard-fit" --model "$root/export"
    compare_dir guard-fit
    compare_export guard
    "$p" -m algofoundry.guard_trial --seed ee4a05356934c3cabb4db85e0a542720f371d572 --src "$root/guard-fit" --out "$root/guard-panel"
    compare_dir guard-panel
    "$cxx" -O3 -std=c++17 verification/guard_enumerate.cpp -o build/guard_enumerate
    "$p" -I verification/guard_training.py --src "$root/guard-fit" --model "$root/export"
    "$p" -I verification/guard_panel.py --folder "$root/guard-panel" --src "$root/guard-fit" --times results/guard-timing
    "$p" -I verification/guard_report.py --out "$root/guard-report.json"
    cmp results/guard-report.json "$root/guard-report.json"
    "$p" -I verification/stencil.py --folder "$root/guard-panel" --out "$root/real-stencils.json"
    cmp results/real-stencils.json "$root/real-stencils.json"
    ;;
esac
case "${1:-signals}" in
  period|signals)
    "$cxx" -O3 -std=c++17 -Wall -Wextra -pedantic -shared -fPIC kernels/period.cpp -o build/period.so
    "$p" -m algofoundry.period_fit --out "$root/period-fit" --model "$root/export"
    compare_dir period-fit
    compare_export period
    "$p" -m algofoundry.period_trial --seed 83b8a3d27267896101ee94ffd0c7a6b1f7aa4976 --src "$root/period-fit" --out "$root/period-panel"
    compare_dir period-panel
    "$p" -m algofoundry.compact --prime 67 --start 0 --out "$root/compact-67.json"
    cmp examples/compact-67.json "$root/compact-67.json"
    "$cxx" -O3 -std=c++17 verification/period_ranks.cpp -o build/period_ranks
    "$p" -I verification/period_panel.py --src "$root/period-fit" --folder "$root/period-panel" --out "$root/period-ranks.json"
    cmp results/period-ranks.json "$root/period-ranks.json"
    "$p" -I verification/period_report.py --out "$root/period-report.json"
    cmp results/period-report.json "$root/period-report.json"
    ;;
esac
case "${1:-signals}" in
  precision|signals)
    "$p" -m algofoundry.bit_budget --out "$root/bits"
    compare_dir bits
    "$cxx" -O3 -std=c++17 verification/bit_brute.cpp -o build/bit_brute
    "$p" -I verification/bits.py --folder "$root/bits" --out "$root/bit-brute.json"
    cmp results/bit-brute.json "$root/bit-brute.json"
    "$p" -m algofoundry.noise_proof --out "$root/short-proofs"
    compare_dir short-proofs
    "$p" -m algofoundry.slice_data --out "$root/section-source" --number 64
    compare_dir section-source
    "$p" -m algofoundry.train_section --src "$root/section-source" --out "$root/section-fit" --model "$root/export"
    compare_dir section-fit
    compare_export section
    "$p" -m algofoundry.section_dev --src "$root/section-fit" --out "$root/section-dev.json"
    cmp results/section-dev.json "$root/section-dev.json"
    "$p" -m algofoundry.section_trial --seed "$section" --src "$root/section-fit" --out "$root/section-panel"
    compare_dir section-panel
    "$p" -m algofoundry.noise_proof --panel "$root/section-panel" --out "$root/section-proofs"
    compare_dir section-proofs
    "$p" -I verification/noise.py "$root"/short-proofs/*.json "$root"/section-proofs/*.json
    "$p" -I verification/section.py --root "$root" --out "$root/section-audit.json"
    cmp results/section-audit.json "$root/section-audit.json"
    ;;
esac

case "${1:-signals}" in
  rounding|pilots|signals)
    "$cxx" -std=c++17 -O3 -Wall -Wextra -pedantic kernels/round_sparse.cpp -o build/round_sparse
    "$p" -m algofoundry.round_source --number 64 --out "$root/round-source" --cache "$root/cache"
    compare_dir round-source
    ;;
esac
case "${1:-signals}" in
  rounding|signals)
    "$p" -m algofoundry.train_round --src "$root/round-source" --cache "$root/cache" --number 64 --steps 96 --out "$root/round-fit" --model "$root/export"
    compare_dir round-fit
    compare_export round
    "$p" -m algofoundry.train_joint --src "$root/round-source" --cache "$root/cache" --number 64 --out "$root/round-joint" --model "$root/export"
    compare_dir round-joint
    compare_export round-joint
    "$p" -m algofoundry.round_sparse --src "$root/round-source" --cache "$root/cache" --number 64 --out "$root/round-short.json" --model "$root/export/round-short.json"
    cmp results/round-short.json "$root/round-short.json"
    cmp model/round-short.json "$root/export/round-short.json"
    "$p" -m algofoundry.round_trial --src "$root" --cache "$root/cache" --seed "$seed" --out "$root/round-panel"
    compare_dir round-panel
    "$p" -m bench.round_agents --src "$root" --panel "$root/round-panel" --out "$root/round-agents"
    compare_dir round-agents
    "$p" -I verification/round_replay.py --root "$root" --folder "$root/round-panel" --seed "$seed" --search "$root/round-agents" --out "$root/round-audit.json"
    cmp results/round-audit.json "$root/round-audit.json"
    "$p" -I verification/round_oracle.py --root "$root" --seed "$seed" --folder "$root/round-panel" --search "$root/round-agents" --out "$root/round-oracle.json"
    cmp results/round-oracle.json "$root/round-oracle.json"
    ;;
esac
case "${1:-signals}" in
  pilots|signals)
    dest="$root/round-pilots"
    prefix=results/round-pilots
    "$p" -m algofoundry.train_round --src "$root/round-source" --cache "$root/cache" --number 4 --steps 24 --seeds 101 --modes learn linear broken --out "$dest/smoke"
    "$p" -m algofoundry.train_round --src "$root/round-source" --cache "$root/cache" --number 24 --steps 96 --seeds 101 --modes learn linear broken unary coupling fail excess --out "$dest/stage"
    for pilot in smoke stage; do
       diff -qr "$prefix/$pilot" "$dest/$pilot"
       "$p" -m algofoundry.round_development --src "$dest/$pilot" --out "$dest/$pilot-dev.json"
       cmp "$prefix/$pilot-dev.json" "$dest/$pilot-dev.json"
    done
    "$p" -m algofoundry.round_sparse --src "$root/round-source" --cache "$root/cache" --number 24 --out "$dest/short.json"
    cmp "$prefix/short.json" "$dest/short.json"
    "$p" -m bench.round_diagnostic --sparse "$dest/short.json" --out "$dest/diagnostic.json"
    cmp "$prefix/diagnostic.json" "$dest/diagnostic.json"
    "$p" -m bench.round_joint_pilot --src "$dest/stage" --out "$dest/joint.json"
    cmp "$prefix/joint.json" "$dest/joint.json"
    ;;
esac
case "${1:-signals}" in
  widths|signals)
    "$p" -m bench.missing_panel --seed "$seed" --out "$root/missing" --cost "$root/missing-cost" --no-timing
    compare_dir missing
    "$p" -I verification/missing_panel.py --seed "$seed" --src "$root/missing" --clocks results/missing-cost --out "$root/missing-verified.json"
    cmp results/missing-verified.json "$root/missing-verified.json"
    ;;
esac
case "${1:-signals}" in
  external)
    "$numeric" -m bench.section_milp --folder results/section-panel --out "$root/section-milp" --clocks "$root/section-milp-cost"
    "$numeric" -m bench.round_milp --panel results/round-panel --out "$root/round-milp" --cost "$root/round-milp-cost"
    compare_dir section-milp
    compare_dir round-milp
    ;;
  refresh-times)
    "$p" -m algofoundry.section_trial --seed "$section" --out results/section-panel --cost "$root/section-timing" --timing
    "$p" -m bench.round_agents --panel results/round-panel --out "$root/round-timing" --cost "$root/round-time-cost" --timing
    compare_dir round-timing
    "$p" -m bench.missing_panel --seed "$seed" --out "$root/measured-widths" --cost "$root/measured-cost"
    diff -qr results/missing "$root/measured-widths"
    ;;
esac

case "${1:-signals}" in
  windows|signals)
    "$p" -m bench.wide --out "$root/wide"
    compare_dir wide
    "$p" -I verification/wide_panel.py --folder "$root/wide" --clocks results/wide-cost --out "$root/wide-verified.json"
    cmp results/wide-verified.json "$root/wide-verified.json"
    "$p" -m bench.window --out "$root/window"
    compare_dir window
    "$p" -I verification/window.py --folder "$root/window" --clocks results/window-cost --out "$root/window-verified.json"
    cmp results/window-verified.json "$root/window-verified.json"
    ;;
esac

case "${1:-signals}" in
  compressed|signals)
    "$p" -m bench.compressed --out "$root/compressed"
    # The archived reader predates the input-size repair. All case
    # bytes must agree. The independent checker validates both hashes.
    diff -qr -x inputs.json results/compressed "$root/compressed"
    "$p" -I verification/compressed_panel.py --folder "$root/compressed" --out "$root/compressed-verified.json"
    cmp results/compressed-verified.json "$root/compressed-verified.json"
    ;;
esac
case "${1:-signals}" in
  sensitivity|signals)
    "$p" -m bench.sensitivity --out "$root/sensitivity"
    compare_dir sensitivity
    "$p" -I verification/sensitivity.py --folder "$root/sensitivity" --out "$root/sensitivity-rebuilt.json"
    cmp results/sensitivity-verified.json "$root/sensitivity-rebuilt.json"
    "$p" -m algofoundry.staircase --out "$root/staircase.json"
    cmp results/staircase.json "$root/staircase.json"
    "$p" -I verification/staircase.py --input "$root/staircase.json" --out "$root/staircase-rebuilt.json"
    cmp results/staircase-verified.json "$root/staircase-rebuilt.json"

    ;;
esac

case "${1:-signals}" in
  envelope|signals)
    "$p" -m bench.envelope --out "$root/envelope"
    compare_dir envelope
    "$p" -I verification/envelope.py --folder "$root/envelope" --cost results/envelope-cost --out "$root/envelope-report.json"
    cmp results/envelope-report.json "$root/envelope-report.json"
    ;;
esac

case "${1:-signals}" in
  marginal-fit|marginal|signals)
    early="$root/adjacent-pilots"
    source="$root/marginal-source"
    cache="$root/marginal-cache"
    "$p" -m algofoundry.adjacent_data --early --out "$early/source" --cache "$root/adj-cache"
    compare_dir adjacent-pilots/source
    "$p" -m bench.adjacent_development --src "$early/source" --cache "$root/adj-cache" --out "$early/phases.json"
    cmp results/adjacent-pilots/phases.json "$early/phases.json"
    "$p" -m algofoundry.marginal_source --out "$source" --cache "$cache"
    compare_dir marginal-source
    "$p" -m bench.marginal_development --src "$source" --cache "$cache" --out "$early/sensors.json"
    cmp results/adjacent-pilots/sensors.json "$early/sensors.json"
    "$p" -m algofoundry.marginal_controls --src "$source" --cache "$cache" --out "$root/marginal-controls.json"
    cmp results/marginal-controls.json "$root/marginal-controls.json"
    "$p" -m algofoundry.train_marginal --src "$source" --cache "$cache" --out "$root/marginal-fit" --model "$root/export"
    compare_dir marginal-fit
    compare_export marginal
    # The comparison uses the older fits as frozen controls. A complete
    # run has already reconstructed them and a standalone run reads the
    # byte-identical files from the pinned checkout.
    for group in round-fit round-joint round-short.json; do
        if [ ! -e "$root/$group" ]; then cp -R "results/$group" "$root/$group"; fi
        if [ -d "$root/$group" ]; then compare_dir "$group"; else cmp "results/$group" "$root/$group"; fi
    done
    "$p" -m algofoundry.marginal_trial --root "$root" --fixture --seed "$pilot" --cache "$cache" --out "$root/marginal-fixtures"
    cmp results/marginal-preflight/inputs.json "$root/marginal-fixtures/inputs.json"
    cmp results/marginal-preflight/example.json "$root/marginal-fixtures/surface-02-05-standard.json"
    "$p" -I verification/marginal_panel.py --root "$root" --fixture --seed "$pilot" --cache "$cache" --folder "$root/marginal-fixtures" --out "$root/marginal-preflight.json"
    cmp results/marginal-preflight/audit.json "$root/marginal-preflight.json"
    ;;
esac
case "${1:-signals}" in
  marginal|signals)
    "$p" -m algofoundry.marginal_trial --root "$root" --seed "$marginal" --cache "$cache" --out "$root/marginal-panel"
    compare_dir marginal-panel
    "$p" -I verification/marginal_panel.py --root "$root" --seed "$marginal" --cache "$cache" --folder "$root/marginal-panel" --out "$root/marginal-audit.json"
    cmp results/marginal-audit.json "$root/marginal-audit.json"
    "$p" -I verification/marginal_space.py --panel "$root/marginal-panel" --out "$root/marginal-space.json"
    cmp results/marginal-space.json "$root/marginal-space.json"
    "$p" -I verification/marginal_report.py --seed "$marginal" --panel "$root/marginal-panel" --prices results/marginal-inference-cost --audit "$root/marginal-audit.json" --out "$root/marginal-report.json"
    cmp results/marginal-report.json "$root/marginal-report.json"
    ;;
esac
