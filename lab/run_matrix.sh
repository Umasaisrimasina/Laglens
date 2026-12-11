#!/usr/bin/env bash
# Lab matrix (EMULATED): scenarios x arms x N runs, interleaved by arm (docs/04 section 4).
#
#   sudo ./lab/run_matrix.sh --scenarios S1,S2,S3,F --arms none,static,laglens --runs 5
#   ./lab/run_matrix.sh --dry-run --scenarios S1,S2 --arms none,static,laglens --runs 2
#
# Order: for each scenario, for run k = 1..N, for each arm in the list. So with arms
# none,static,laglens the sequence is none-1, static-1, laglens-1, none-2, ... and slow
# drift hits all arms equally. Each run is one `python3 -m scenarios.runner` call (reset,
# arm, idle, condition, collect, summarise) and writes manifest.txt itself.
#
# Options:
#   --scenarios LIST   comma list of scenarios/<name>.json   (default S1,S2,S3,F)
#   --arms LIST        comma list of none,static,autorate,laglens,none-AA (default none,static,laglens)
#   --runs N           runs per cell                          (default 5)
#   --date YYYYMMDD    result day folder                      (default today)
#   --results DIR      results root                           (default results)
#   --seed N           base label; run k is labelled N+k (recorded in manifest.txt only:
#                      nothing in the lab is random, so it does not make a run reproducible) (default 1)
#   --ipv6             also run one S1v6 run per arm (S1 over IPv6, LL_SRV=fd00:3::2);
#                      results go to emulated/S1v6/<arm>/run1
#   --dry-run          print the order, run nothing, no root needed
# Existing run folders are never overwritten or deleted: a cell that already exists is
# skipped. A folder with status=failed or aborted is renamed to <run>.<status>-HHMMSS and the
# cell is run again, so N stays equal across arms. A failed run does not stop the matrix; failures
# are listed at the end and in results/<date>/matrix_failures.txt. An arm that cannot
# start (autorate without CAKE_AUTORATE_DIR) is skipped for the rest of the matrix and
# the reason is appended to results/<date>/skipped.txt (D6).
# S3 runs with CLIENTS=1 and S5 with ISP2=1 (testbed extras).
set -uo pipefail

here=$(cd "$(dirname "$0")" && pwd)
repo=$(cd "$here/.." && pwd)
SCENARIOS=S1,S2,S3,F; ARMS=none,static,laglens; RUNS=5
DATE=$(date +%Y%m%d); RESULTS=results; SEED=1; IPV6=0; DRY=0

usage() { sed -n '2,/^set -uo/p' "$0" | sed '$d' | sed 's/^# \{0,1\}//'; }
while [[ $# -gt 0 ]]; do
  case $1 in
    --scenarios) SCENARIOS=${2:?}; shift 2;;
    --arms) ARMS=${2:?}; shift 2;;
    --runs) RUNS=${2:?}; shift 2;;
    --date) DATE=${2:?}; shift 2;;
    --results) RESULTS=${2:?}; shift 2;;
    --seed) SEED=${2:?}; shift 2;;
    --ipv6) IPV6=1; shift;;
    --dry-run) DRY=1; shift;;
    -h|--help) usage; exit 0;;
    *) echo "unknown option: $1" >&2; usage >&2; exit 2;;
  esac
done

[[ $RUNS =~ ^[0-9]+$ && $RUNS -ge 1 ]] || { echo "--runs must be a positive integer" >&2; exit 2; }
[[ $SEED =~ ^[0-9]+$ ]] || { echo "--seed must be an integer" >&2; exit 2; }
[[ $DATE =~ ^[0-9]{8}$ ]] || { echo "--date must be YYYYMMDD" >&2; exit 2; }
IFS=, read -r -a SC <<< "$SCENARIOS"
IFS=, read -r -a AR <<< "$ARMS"
[[ $IPV6 -eq 1 && ! -f $repo/scenarios/S1v6.json ]] && { echo "scenarios/S1v6.json missing" >&2; exit 2; }
for s in "${SC[@]}"; do
  [[ $s =~ ^[A-Za-z0-9_.-]{1,40}$ ]] || { echo "bad scenario name: $s" >&2; exit 2; }
  [[ -f $repo/scenarios/$s.json ]] || { echo "no such scenario file: scenarios/$s.json" >&2; exit 2; }
done
for a in "${AR[@]}"; do
  case $a in none|static|autorate|laglens|none-AA) ;; *) echo "bad arm: $a" >&2; exit 2;; esac
done

day="$RESULTS/$DATE"
runs_total=$(( ${#SC[@]} * ${#AR[@]} * RUNS ))
[[ $IPV6 -eq 1 ]] && runs_total=$(( runs_total + ${#AR[@]} ))

if [[ $DRY -eq 0 ]]; then
  [[ $(uname -s) == Linux ]] || { echo "run_matrix.sh needs Linux (use --dry-run elsewhere)" >&2; exit 1; }
  [[ $EUID -eq 0 ]] || { echo "run_matrix.sh must run as root (network namespaces)" >&2; exit 1; }
  mkdir -p "$day"
  mf="$day/matrix_manifest.txt"
  {  # appended, never overwritten: one block per invocation
    echo "== matrix started $(date -Iseconds)"
    echo "scenarios=$SCENARIOS arms=$ARMS runs=$RUNS seed_base=$SEED ipv6=$IPV6 label=EMULATED"
    echo "kernel=$(uname -r)"
    echo "git_commit=$(git -C "$repo" rev-parse HEAD 2>/dev/null || echo unknown)"
    echo "git_dirty=$(git -C "$repo" status --porcelain 2>/dev/null | wc -l | tr -d ' ')"
    echo "host=$(uname -n)"
  } >> "$mf"
fi

echo "matrix: ${#SC[@]} scenarios x ${#AR[@]} arms x $RUNS runs = $runs_total runs (EMULATED), results in $day"
skipped_arms=" "; failures=(); n=0; done_n=0; skip_n=0

run_cell() {  # scenario arm k seed subfolder-label [env assignments...]
  local sc=$1 arm=$2 k=$3 seed=$4 sub=$5; shift 5
  n=$((n + 1))
  local out="$day/$sub/$sc/$arm/run$k"
  if [[ $skipped_arms == *" $arm "* ]]; then
    echo "[$n/$runs_total] $sc $arm run$k: arm skipped earlier"; skip_n=$((skip_n + 1)); return
  fi
  if [[ $DRY -eq 1 ]]; then echo "[$n/$runs_total] $sc $arm run$k seed=$seed -> $out"; return; fi
  if [[ -e $out ]]; then
    local st; st=$(sed -n 's/^status=//p' "$out/manifest.txt" 2>/dev/null)
    if [[ $st == failed || $st == aborted ]]; then   # keep the evidence, free the cell so N stays paired
      local aside="$out.$st-$(date +%H%M%S)"
      mv "$out" "$aside" && echo "[$n/$runs_total] $sc $arm run$k: moved $st run to $aside, re-running" || true
    fi
  fi
  if [[ -e $out ]]; then
    echo "[$n/$runs_total] $sc $arm run$k: exists (status=${st:-unknown}), not overwritten"
    skip_n=$((skip_n + 1)); return
  fi
  echo "[$n/$runs_total] $sc $arm run$k seed=$seed"
  local log; log=$(mktemp)
  if (cd "$repo" && env "$@" PYTHONPATH="$repo" python3 -m scenarios.runner "scenarios/$sc.json" \
        --env lab --arm "$arm" --run "$k" --seed "$seed" --results "$RESULTS" --date "$DATE") \
        >"$log" 2>&1; then
    done_n=$((done_n + 1)); tail -n 1 "$log"
  else
    local rc=$?
    tail -n 5 "$log" >&2
    failures+=("$sc $arm run$k (exit $rc)")
    echo "$sc $arm run$k exit=$rc: $(tail -n 1 "$log")" >> "$day/matrix_failures.txt"
    if [[ $arm == autorate && $rc -ne 0 ]] && grep -q "arm autorate skipped" "$log" 2>/dev/null; then
      skipped_arms+="autorate "
      echo "autorate | $(grep -m1 'arm autorate skipped' "$log")" >> "$day/skipped.txt"
    fi
  fi
  rm -f "$log"
}

for sc in "${SC[@]}"; do
  extra=()
  [[ $sc == S3 ]] && extra=(CLIENTS=1)
  [[ $sc == S5 ]] && extra=(ISP2=1)
  for ((k = 1; k <= RUNS; k++)); do
    for arm in "${AR[@]}"; do
      run_cell "$sc" "$arm" "$k" $((SEED + k)) emulated "${extra[@]+"${extra[@]}"}"
    done
  done
done

if [[ $IPV6 -eq 1 ]]; then  # one S1v6 run per arm (brief: IPv6), a separate scenario folder from the IPv4 cells
  for arm in "${AR[@]}"; do
    run_cell S1v6 "$arm" 1 $((SEED + 1)) emulated LL_SRV=fd00:3::2
  done
fi

echo "matrix done: ok=$done_n skipped=$skip_n failed=${#failures[@]} of $runs_total"
if [[ ${#failures[@]} -gt 0 ]]; then
  printf 'failed: %s\n' "${failures[@]}" >&2
  exit 1
fi
exit 0
