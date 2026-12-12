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
#   --retries N        bounded retries of a failed run, 0..5  (default 1). Every failed attempt
#                      is kept as <run>.failed-HHMMSS (never overwritten); the retry uses the
#                      freed cell. No retry for an arm that cannot start (autorate skipped) or
#                      for a usage error (runner exit 2). Attempts go to matrix_failures.txt
#                      and matrix_manifest.txt. MATRIX_RETRY_PAUSE=SECS waits between attempts (default 5).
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
DATE=$(date +%Y%m%d); RESULTS=results; SEED=1; IPV6=0; DRY=0; RETRIES=1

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
    --retries) RETRIES=${2:?}; shift 2;;
    --dry-run) DRY=1; shift;;
    -h|--help) usage; exit 0;;
    *) echo "unknown option: $1" >&2; usage >&2; exit 2;;
  esac
done

[[ $RUNS =~ ^[0-9]+$ && $RUNS -ge 1 ]] || { echo "--runs must be a positive integer" >&2; exit 2; }
[[ $RETRIES =~ ^[0-5]$ ]] || { echo "--retries must be an integer 0..5" >&2; exit 2; }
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

created_dirs=()   # parents of $day that do not exist yet (filled just before mkdir), top-most first

give_back() {  # under sudo, hand the matrix output back to the invoking user (never fatal)
  [[ $EUID -eq 0 && -n ${SUDO_USER:-} && $SUDO_USER != root ]] || return 0
  local grp d; grp=$(id -gn "$SUDO_USER" 2>/dev/null || echo "$SUDO_USER")
  # directories this run created above the day folder (e.g. the --results root): hand back only
  # those, not recursively and not through symlinks. Pre-existing directories are left alone.
  for d in ${created_dirs[@]+"${created_dirs[@]}"}; do
    chown -h "$SUDO_USER:$grp" "$d" 2>/dev/null || true
  done
  chown -R "$SUDO_USER:$grp" "$day" 2>/dev/null || true
  return 0
}

teardown() {  # after the last run: `testbed.sh down` stops the last run's iperf3 -s -D (pidfile) and
  # removes the namespaces. Runs only at matrix end (never between runs), so no measured window moves.
  # MATRIX_TESTBED overrides the script (tests); the stubbed-shell mode (MATRIX_SKIP_PRIV_CHECK=1)
  # does nothing unless it is set. Never fatal.
  local tb=${MATRIX_TESTBED:-}
  [[ -n $tb || ${MATRIX_SKIP_PRIV_CHECK:-0} != 1 ]] || return 0
  [[ -n $tb ]] || tb="$repo/lab/testbed.sh"
  [[ -x $tb ]] || return 0
  "$tb" down >/dev/null 2>&1 || true
  return 0
}

if [[ $DRY -eq 0 ]]; then
  if [[ ${MATRIX_SKIP_PRIV_CHECK:-0} != 1 ]]; then   # =1 is for the stubbed shell tests only
  [[ $(uname -s) == Linux ]] || { echo "run_matrix.sh needs Linux (use --dry-run elsewhere)" >&2; exit 1; }
  [[ $EUID -eq 0 ]] || { echo "run_matrix.sh must run as root (network namespaces)" >&2; exit 1; }
  fi
  p=$(dirname "$day"); new=()
  while [[ $p != . && $p != / && ! -e $p && ! -L $p ]]; do new=("$p" ${new[@]+"${new[@]}"}); p=$(dirname "$p"); done
  created_dirs=(${new[@]+"${new[@]}"})
  mkdir -p "$day"
  # real runs only (never --dry-run): chown the day tree back to the invoking user on every
  # exit path (success, exit 1, or interrupt). _rc keeps the script's own exit status intact.
  trap '_rc=$?; teardown; give_back; trap - EXIT; exit $_rc' EXIT INT TERM
  mf="$day/matrix_manifest.txt"
  {  # appended, never overwritten: one block per invocation
    echo "== matrix started $(date -Iseconds)"
    echo "scenarios=$SCENARIOS arms=$ARMS runs=$RUNS retries=$RETRIES seed_base=$SEED ipv6=$IPV6 label=EMULATED"
    echo "kernel=$(uname -r)"
    echo "git_commit=$(git -C "$repo" rev-parse HEAD 2>/dev/null || echo unknown)"
    echo "git_dirty=$(git -C "$repo" status --porcelain 2>/dev/null | wc -l | tr -d ' ')"
    echo "host=$(uname -n)"
  } >> "$mf"
fi

echo "matrix: ${#SC[@]} scenarios x ${#AR[@]} arms x $RUNS runs = $runs_total runs (EMULATED), retries=$RETRIES, results in $day"
skipped_arms=" "; failures=(); n=0; done_n=0; skip_n=0

aside_name() {  # run-dir status -> unused <run>.<status>-HHMMSS (suffix -N if taken); never overwrites
  local base="$1.$2-$(date +%H%M%S)" c n=1
  c=$base
  while [[ -e $c ]]; do n=$((n + 1)); c="$base-$n"; done
  echo "$c"
}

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
      local aside; aside=$(aside_name "$out" "$st")
      mv "$out" "$aside" && echo "[$n/$runs_total] $sc $arm run$k: moved $st run to $aside, re-running" || true
    fi
  fi
  if [[ -e $out ]]; then
    echo "[$n/$runs_total] $sc $arm run$k: exists (status=${st:-unknown}), not overwritten"
    skip_n=$((skip_n + 1)); return
  fi
  local attempt=1 max=$(( RETRIES + 1 )) log rc
  while :; do
    echo "[$n/$runs_total] $sc $arm run$k seed=$seed attempt $attempt/$max"
    log=$(mktemp)
    rc=0
    (cd "$repo" && env "$@" PYTHONPATH="$repo" python3 -m scenarios.runner "scenarios/$sc.json" \
        --env lab --arm "$arm" --run "$k" --seed "$seed" --results "$RESULTS" --date "$DATE") \
        >"$log" 2>&1 || rc=$?
    if [[ $rc -eq 0 ]]; then
      done_n=$((done_n + 1)); tail -n 1 "$log"
      [[ $attempt -eq 1 ]] || echo "$sc $arm run$k ok on attempt $attempt/$max" >> "$day/matrix_failures.txt"
      rm -f "$log"; return
    fi
    tail -n 5 "$log" >&2
    echo "$sc $arm run$k attempt $attempt/$max exit=$rc: $(tail -n 1 "$log")" >> "$day/matrix_failures.txt"
    if [[ $arm == autorate ]] && grep -q "arm autorate skipped" "$log" 2>/dev/null; then
      skipped_arms+="autorate "
      echo "autorate | $(grep -m1 'arm autorate skipped' "$log")" >> "$day/skipped.txt"
      rc=3   # arm cannot start: not retried
    fi
    rm -f "$log"
    if [[ $rc -eq 2 || $rc -eq 3 || $attempt -ge $max ]]; then break; fi   # usage/skip: no retry; bound reached
    if [[ -e $out ]]; then   # keep the failed attempt's evidence, free the cell
      local aside; aside=$(aside_name "$out" failed)
      mv "$out" "$aside" || break
      echo "[$n/$runs_total] $sc $arm run$k: attempt $attempt failed, kept as $aside, retrying"
      echo "$sc $arm run$k attempt $attempt kept as $aside" >> "$day/matrix_manifest.txt"
    fi
    attempt=$((attempt + 1))
    sleep "${MATRIX_RETRY_PAUSE:-5}"
  done
  failures+=("$sc $arm run$k (exit $rc, $attempt of $max attempts)")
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
