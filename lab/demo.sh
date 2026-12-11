#!/usr/bin/env bash
# Scripted demo (brief deliverable): reset -> introduce the condition -> collect evidence ->
# generate a short report, with the dashboard open at the end.
#
#   sudo ./lab/demo.sh                    # S1 then S2, arms none and laglens (EMULATED)
#   ./lab/demo.sh --dry-run               # print the plan only, no root
# Options: --arms LIST (default none,laglens)  --scenarios LIST (default S1,S2)
#          --port N (dashboard, default 8080)  --no-dashboard  --dry-run
# Each scenario run resets the testbed first (runner step "reset"), applies the arm,
# injects the condition (S1 bulk download during a call, S2 line drop 100 -> 20 -> 100 Mbps),
# collects the probe files, iperf3 JSON and tc qdisc stats, and summarises.
# Output goes to a NEW folder results/demo_<timestamp>/ (nothing is overwritten); the report
# is REPORT.md there. The dashboard replays the laglens run's decisions.jsonl when it exists.
set -uo pipefail
here=$(cd "$(dirname "$0")" && pwd)
repo=$(cd "$here/.." && pwd)
ARMS=none,laglens; SCENARIOS=S1,S2; PORT=8080; DASH=1; DRY=0
while [[ $# -gt 0 ]]; do
  case $1 in
    --arms) ARMS=${2:?}; shift 2;;
    --scenarios) SCENARIOS=${2:?}; shift 2;;
    --port) PORT=${2:?}; shift 2;;
    --no-dashboard) DASH=0; shift;;
    --dry-run) DRY=1; shift;;
    -h|--help) sed -n '2,/^set -uo/p' "$0" | sed '$d' | sed 's/^# \{0,1\}//'; exit 0;;
    *) echo "unknown option: $1" >&2; exit 2;;
  esac
done
[[ $PORT =~ ^[0-9]+$ ]] || { echo "--port must be an integer" >&2; exit 2; }
stamp=$(date +%H%M%S); DATE=$(date +%Y%m%d)
RES="results/demo_$stamp"
IFS=, read -r -a SC <<< "$SCENARIOS"; IFS=, read -r -a AR <<< "$ARMS"
for s in "${SC[@]}"; do [[ $s =~ ^[A-Za-z0-9_.-]{1,40}$ && -f $repo/scenarios/$s.json ]] || { echo "bad scenario $s" >&2; exit 2; }; done
for a in "${AR[@]}"; do case $a in none|static|autorate|laglens) ;; *) echo "bad arm $a" >&2; exit 2;; esac; done

echo "demo (EMULATED): scenarios=$SCENARIOS arms=$ARMS results=$RES"
if [[ $DRY -eq 1 ]]; then
  for s in "${SC[@]}"; do for a in "${AR[@]}"; do
    echo "  reset -> $s condition ($a) -> collect -> $RES/$DATE/emulated/$s/$a/run1"; done; done
  echo "  report: python3 analysis/summarize_matrix.py $RES/$DATE"
  [[ $DASH -eq 1 ]] && echo "  dashboard: python3 -m laglens --replay <laglens decisions.jsonl> --port $PORT"
  exit 0
fi
[[ $(uname -s) == Linux && $EUID -eq 0 ]] || { echo "demo.sh needs Linux and root (use --dry-run elsewhere)" >&2; exit 1; }
[[ -e $RES ]] && { echo "$RES exists, not overwriting" >&2; exit 1; }
mkdir -p "$RES/$DATE"
fail=0
for s in "${SC[@]}"; do
  for a in "${AR[@]}"; do
    echo "== $s $a: reset, condition, collect"
    (cd "$repo" && PYTHONPATH="$repo" python3 -m scenarios.runner "scenarios/$s.json" --env lab \
        --arm "$a" --run 1 --seed 1 --results "$RES" --date "$DATE") || { echo "run failed: $s $a" >&2; fail=1; }
  done
done
echo "== report"
(cd "$repo" && PYTHONPATH="$repo" python3 analysis/summarize_matrix.py "$RES/$DATE") || fail=1
echo "report: $RES/$DATE/REPORT.md"
if [[ $DASH -eq 1 ]]; then
  dl=$(ls "$repo/$RES/$DATE"/emulated/*/laglens/run1/decisions.jsonl 2>/dev/null | head -n 1)
  if [[ -n $dl ]]; then
    echo "dashboard (replay of the laglens run): http://127.0.0.1:$PORT/  (Ctrl-C to stop)"
    (cd "$repo" && PYTHONPATH="$repo" python3 -m laglens --replay "$dl" --port "$PORT")
  else
    echo "no laglens decisions.jsonl in this demo (arm laglens not run); no dashboard"
  fi
fi
exit $fail
