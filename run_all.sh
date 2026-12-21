#!/usr/bin/env bash
# Reproduce every result of the project, in dependency order.
#   bash run_all.sh            full run  (~17 min on a 2-core cloud machine; Layers 5-6 are the slowest)
#   bash run_all.sh quick      70 integrity checks + calibration report only (~1 min)
#   bash run_all.sh part2      Part II (MTP-2) layers only, with their checks (~1 min)
#   bash run_all.sh part2-case <case>   Part II on another case: the layers listed in inputs/<case>.json, written to
#                              that file's out_dir, then the checks (P7: same code, inputs only)
# All outputs (charts, CSVs, logs) are written to results/.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p results

echo ">>> integrity checks (70 in total)"
for m in verify verify_admin verify_trucks verify_optimiser verify_damage; do
  python3 -m rtsim.$m
done 2>&1 | tee results/verify_all.log

python3 -m rtsim.calibration > results/calibration_report.txt
echo ">>> provenance table -> results/calibration_report.txt"

if [[ "${1:-}" == "quick" ]]; then exit 0; fi

part2() {
  # Part II (MTP-2): P0 OD table, station master, cement goods-shed markets; P1 door-to-door cost JBCT -> CED;
  # P2 the 27 cement markets in three groups; P3 uncertainty over input ranges; P4 re-assignment LPs;
  # P4b corporate groups (date-aware) and the class 140A tariff; P5 goods-shed congestion and shed switching;
  # P6 levers (rake size and inventory, cost split, tariffs); checks
  if [ -d data/raw/RR_base_IN_freight_details ]; then
    mkdir -p results/part2
    echo ">>> Part II P0 (data foundation)"
    python3 tools/fetch_external.py
    python3 tools/od_table.py > results/part2/p0.log 2>&1
    python3 part2/figures/gen_fig_p0_pareto.py > /dev/null
    echo ">>> Part II P1 (door-to-door cost, JBCT -> CED)"
    python3 part2/p1_jbct_ced.py > results/part2/p1.log 2>&1
    python3 part2/figures/gen_fig_p1_door_to_door.py > /dev/null
    python3 part2/figures/gen_fig_p1_validation.py > /dev/null
    echo ">>> Part II P2 (27 cement markets, three groups)"
    python3 part2/p2_cement_markets.py > results/part2/p2.log 2>&1
    python3 part2/figures/gen_fig_p2_groups.py > /dev/null
    echo ">>> Part II P3 (uncertainty over input ranges, three groups)"
    python3 part2/p3_uncertainty.py > results/part2/p3.log 2>&1
    python3 part2/figures/gen_fig_p3_uncertainty.py > /dev/null
    echo ">>> Part II P4 (re-assignment LPs, claim C3)"
    python3 part2/p4_reassignment.py > results/part2/p4.log 2>&1
    python3 part2/figures/gen_fig_p4_reassignment.py > /dev/null
    echo ">>> Part II P4b (corporate groups; class 140A tariff)"
    python3 part2/p4b_groups_tariff.py > results/part2/p4b.log 2>&1
    echo ">>> Part II P5 (goods-shed congestion, shed switching, claim C4; ~3 min)"
    python3 part2/p5_goods_shed.py > results/part2/p5.log 2>&1
    echo ">>> Part II P6 (levers: rake size and inventory, cost split, tariffs; claim C5)"
    python3 part2/p6_levers.py > results/part2/p6.log 2>&1
    python3 tools/verify_part2.py | tee results/part2/verify_part2.log
  fi
}
if [[ "${1:-}" == "part2" ]]; then part2; exit 0; fi

part2_case() {
  # Any case: PART2_CASE selects inputs/<case>.json; layers and output folder come from that file.
  local cname="$1"
  export PART2_CASE="$cname"
  local outdir layers
  outdir=$(python3 -c "import json; print(json.load(open('inputs/$cname.json'))['out_dir'])")
  layers=$(python3 -c "import json; print(' '.join(json.load(open('inputs/$cname.json'))['layers']))")
  mkdir -p "$outdir"
  python3 tools/fetch_external.py
  for l in $layers; do
    case "$l" in
      P0)  echo ">>> $cname P0";  python3 tools/od_table.py > "$outdir/p0.log" 2>&1 ;;
      P1)  echo ">>> $cname P1";  python3 part2/p1_jbct_ced.py > "$outdir/p1.log" 2>&1 ;;
      P2)  echo ">>> $cname P2";  python3 part2/p2_cement_markets.py > "$outdir/p2.log" 2>&1 ;;
      P3)  echo ">>> $cname P3";  python3 part2/p3_uncertainty.py > "$outdir/p3.log" 2>&1 ;;
      P4)  echo ">>> $cname P4";  python3 part2/p4_reassignment.py > "$outdir/p4.log" 2>&1 ;;
      P4b) echo ">>> $cname P4b"; python3 part2/p4b_groups_tariff.py > "$outdir/p4b.log" 2>&1 ;;
      P5)  echo ">>> $cname P5";  python3 part2/p5_goods_shed.py > "$outdir/p5.log" 2>&1 ;;
      P6)  echo ">>> $cname P6";  python3 part2/p6_levers.py > "$outdir/p6.log" 2>&1 ;;
      figures) echo "  (figures are drawn for the cement case only: bash run_all.sh part2)" ;;
    esac
  done
  python3 tools/verify_part2.py | tee "$outdir/verify_part2.log"
}
if [[ "${1:-}" == "part2-case" ]]; then part2_case "${2:?usage: bash run_all.sh part2-case <case>}"; exit 0; fi

for l in 0 1 2 3 4; do
  echo ">>> Layer $l"
  python3 experiments/run_layer$l.py > results/l$l.log 2>&1
done
echo ">>> decomposition"
python3 experiments/decompose.py > results/decompose.log 2>&1
python3 tools/make_slide_charts.py > /dev/null
echo ">>> Layer 5 (per-parameter sensitivity and bounds)"
python3 experiments/run_layer5_sensitivity.py > results/l5.log 2>&1
if [ -d data/raw/RR_base_IN_freight_details ]; then
  echo ">>> field data (decode + commodity profiles)"
  python3 tools/analyse_rr_register.py > results/field.log 2>&1
fi
echo ">>> Layer 5b (detention for every length of the terminal day)"
python3 experiments/run_layer5b_hours_sweep.py > results/l5b.log 2>&1
echo ">>> Layer 6 (multi-commodity levers)"
python3 experiments/run_layer6_commodities.py > results/l6.log 2>&1
echo ">>> Layer 7 (sufficiency: do conclusions survive omitted factors?)"
python3 experiments/run_layer7_sufficiency.py > results/l7.log 2>&1
echo ">>> Layer 8 (breakdown of time and money; wagon damage)"
python3 experiments/run_layer8_breakdown.py > results/l8.log 2>&1
echo ">>> Layer 9 (capacity: how many more rakes can the siding take?)"
python3 experiments/run_layer9_capacity.py > results/l9.log 2>&1
echo ">>> extension checks"
python3 tools/verify_extensions.py | tee results/verify_extensions.log
python3 tools/make_prof_charts.py > /dev/null
part2
echo ">>> done - see results/"
