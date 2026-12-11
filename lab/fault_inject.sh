#!/usr/bin/env bash
# Longer fault-injection run: the ISP line steps down while a download keeps running, so the
# rate stability AFTER a verified rate cut can be measured (EMULATED, SMOKE ONLY).
# UNVERIFIED until run on the Linux VM (needs root, the testbed up, nft, tc, iperf3).
#
#   sudo ./lab/testbed.sh up           # once
#   sudo OUT=results ./lab/fault_inject.sh
#
# Env (seconds unless noted):
#   IDLE_S=10        idle probe before the load
#   LOAD_S=120       the 4-flow download runs for the whole window
#   STEP_AT=20       the ISP download rate steps this long after the load starts
#   STEP_TO=20mbit   new ISP download rate (the stability report uses it as the true rate)
#   STEP_BACK_AT=    optional: restore DOWN (default 100mbit) this long after the load starts
#                    (tests genuine capacity recovery; must be > STEP_AT and < LOAD_S)
#   OUT=results      a new run dir <OUT>/<stamp>-fault-laglens is created, never reused
# Writes timeline.txt (epoch and seconds relative to the step), decisions.jsonl,
# stability.json, summary.json. Upward rate events after load end are reported separately.
# stability.json: rate stats share one window (keep_ts, window_end_ts] (ends at the step-back if
# any); *_total fields hold whole-run values; final_rate_kbit is the end-of-run rate. With
# STEP_BACK_AT the regain target is relative to min(DOWN, cap) where cap = DOWN x shape_frac
# (configs/lab.json wans[0].shape_frac, the value the daemon enforces), passed as --cap-kbit.
set -euo pipefail

here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
LOAD_S=${LOAD_S:-120}
IDLE_S=${IDLE_S:-10}
# shellcheck source=lab/testbed.sh
source "$here/testbed.sh"
STEP_AT=${STEP_AT:-20}; STEP_TO=${STEP_TO:-20mbit}; STEP_BACK_AT=${STEP_BACK_AT:-}

now() { date +%s.%N; }

fault_run() {
  need_tools
  ip netns list | grep -q '^ll-rtr' || { echo "testbed is not up: run ./lab/testbed.sh up" >&2; return 1; }
  [[ $STEP_AT =~ ^[0-9]+$ && $LOAD_S =~ ^[0-9]+$ && $IDLE_S =~ ^[0-9]+$ ]] \
    || { echo "IDLE_S, LOAD_S and STEP_AT must be whole seconds" >&2; return 1; }
  (( STEP_AT < LOAD_S )) || { echo "STEP_AT must be less than LOAD_S" >&2; return 1; }
  if [[ -n $STEP_BACK_AT ]]; then
    [[ $STEP_BACK_AT =~ ^[0-9]+$ ]] && (( STEP_BACK_AT > STEP_AT && STEP_BACK_AT < LOAD_S )) \
      || { echo "STEP_BACK_AT must be a whole number between STEP_AT and LOAD_S" >&2; return 1; }
  fi
  local isp_kbit; isp_kbit=$(rate_kbit "$STEP_TO")

  local out_new=0 dir
  [[ -d $OUT ]] || out_new=1
  mkdir -p "$OUT"
  dir="$OUT/$(date +%Y%m%d-%H%M%S)-fault-laglens"
  mkdir "$dir"                      # fails if it exists: a run dir is never overwritten
  FAULT_DIR=$dir FAULT_NEW=$out_new FAULT_FAIL=""
  trap fault_cleanup EXIT INT TERM

  isp_line "$DOWN" "$UP"            # start from the nominal line
  # 5 s arm sleep + idle + 1 s + load, plus 30 s so the daemon outlives the window
  RUN_DIR=$dir                      # a router_mode failure marks this run failed (run_abort)
  router_mode laglens "$dir" "$(( 5 + IDLE_S + 1 + LOAD_S + 30 ))"
  RUN_DIR=""; trap fault_cleanup EXIT INT TERM  # router_mode drops its own EXIT trap on success
  { echo "mode=laglens-fault DOWN=$DOWN UP=$UP STEP_TO=$STEP_TO STEP_AT=$STEP_AT STEP_BACK_AT=${STEP_BACK_AT:-none} IDLE_S=$IDLE_S LOAD_S=$LOAD_S kernel=$(uname -r)"
    echo "label=EMULATED, SMOKE ONLY, UNVERIFIED until run on the VM"
    tc -n ll-rtr -s qdisc show; tc -n ll-isp qdisc show; } > "$dir/manifest.txt"

  record_isp "$dir" start
  echo "[fault] idle probe ${IDLE_S}s"
  probe "$IDLE_S" > "$dir/idle_rtt.txt"
  check_base_rtt "$dir/idle_rtt.txt" "$dir" \
    || { FAULT_FAIL="idle RTT check failed (see $dir/isp_qdisc_start.txt)"; return 1; }
  local t_load; t_load=$(now)
  echo "[fault] ${LOAD_S}s download; ISP -> $STEP_TO at +${STEP_AT}s"
  ip netns exec ll-cli iperf3 -c 10.0.3.2 -R -P 4 -t "$LOAD_S" -J > "$dir/download.json" &
  local ipf=$!
  probe "$LOAD_S" > "$dir/load_rtt.txt" &
  local prb=$!
  sleep "$STEP_AT"
  local t_step; t_step=$(now)
  isp_line "$STEP_TO" "$UP"
  local t_back=""
  if [[ -n $STEP_BACK_AT ]]; then
    sleep "$(( STEP_BACK_AT - STEP_AT ))"
    t_back=$(now); isp_line "$DOWN" "$UP"
  fi
  local irc=0 prc=0
  wait "$ipf" || irc=$?
  local t_end; t_end=$(now)
  wait "$prb" || prc=$?
  [[ $irc -eq 0 ]] || FAULT_FAIL="iperf3 load exited $irc (see $dir/download.json)"
  [[ $prc -eq 0 ]] || FAULT_FAIL="${FAULT_FAIL:+$FAULT_FAIL; }load probe exited $prc"
  if ! daemon_alive "$dir"; then   # the daemon must outlive the load window
    FAULT_FAIL="${FAULT_FAIL:+$FAULT_FAIL; }laglens daemon exited before the load ended (see $dir/daemon.log)"
  fi
  tc -n ll-rtr -s qdisc show > "$dir/qdisc_after.txt"
  record_isp "$dir" end

  sleep 3
  disarm "$dir"
  ( cd "$here/.." && ip netns exec ll-rtr env PYTHONPATH="$PWD" python3 -m laglens \
      --config configs/lab.json --reset >> "$dir/daemon.log" 2>&1 ) || true
  tail -n +"$(( ${DLOG0:-0} + 1 ))" "$here/../results/live/decisions.jsonl" \
    > "$dir/decisions.jsonl" 2>/dev/null || echo "note: no decision log found to copy" >&2

  local first; first=$(python3 -I -c '
import json, sys
for line in open(sys.argv[1]):
    try: print(json.loads(line)["ts"]); break
    except Exception: pass' "$dir/decisions.jsonl" 2>/dev/null || true)
  python3 -I - "$dir/timeline.txt" "${first:-}" "$t_load" "$t_step" "${t_back:-}" "$t_end" <<'PY'
import sys
out, first, load, step, back, end = sys.argv[1:7]
f = lambda s: float(s) if s else None
first, load, step, back, end = map(f, (first, load, step, back, end))
rows = [("load_start", load), ("isp_step", step), ("isp_step_back", back), ("load_end", end)]
with open(out, "w") as fh:
    fh.write("event epoch_s rel_to_step_s rel_to_first_daemon_event_s  (EMULATED, SMOKE ONLY)\n")
    for name, t in rows:
        if t is None:
            continue
        r2 = f"{t - first:.1f}" if first else "n/a"
        fh.write(f"{name} {t:.3f} {t - step:+.1f} {r2}\n")
PY
  local sb_args=()
  if [[ -n ${t_back:-} ]]; then
    local sf cap_kbit   # always the shape_frac the daemon enforces (configs/lab.json, wans[0])
    sf=$(python3 -I -c '
import json, sys
print(json.load(open(sys.argv[1]))["wans"][0]["shape_frac"])' "$here/../configs/lab.json" 2>/dev/null) \
      || { FAULT_FAIL="cannot read shape_frac from configs/lab.json"; return 1; }
    cap_kbit=$(python3 -I -c 'import sys; print(round(float(sys.argv[1]) * float(sys.argv[2])))' \
      "$(rate_kbit "$DOWN")" "$sf") || { FAULT_FAIL="bad shape_frac: $sf"; return 1; }
    sb_args=(--step-back-ts "$t_back" --back-isp-kbit "$(rate_kbit "$DOWN")" --cap-kbit "$cap_kbit")
  fi
  python3 -I "$here/stability.py" "$dir/decisions.jsonl" --isp-kbit "$isp_kbit" --dir down \
    --end-ts "$t_end" --load-end-ts "$t_end" ${sb_args[@]+"${sb_args[@]}"} --out "$dir/stability.json" \
    || FAULT_FAIL="${FAULT_FAIL:+$FAULT_FAIL; }stability.py failed"
  python3 -I "$here/summarize.py" "$dir" \
    || FAULT_FAIL="${FAULT_FAIL:+$FAULT_FAIL; }summarize.py failed"
  if [[ -n $FAULT_FAIL ]]; then
    echo "[fault] FAILED: $FAULT_FAIL" >&2
    return 1   # fault_cleanup records status=failed and keeps the evidence
  fi
  echo "status=ok" >> "$dir/manifest.txt"
  echo "[fault] done: $dir (EMULATED, SMOKE ONLY; UNVERIFIED until run on the VM)"
}

fault_cleanup() {
  local rc=$?
  trap - EXIT INT TERM
  jobs -p | xargs kill 2>/dev/null || true
  if [[ -n ${FAULT_DIR:-} ]]; then
    if [[ $rc -ne 0 ]]; then   # evidence stays; only status lines are appended
      [[ -z ${FAULT_FAIL:-} ]] || echo "failure=$FAULT_FAIL" >> "$FAULT_DIR/manifest.txt" 2>/dev/null || true
      echo "status=failed exit=$rc" >> "$FAULT_DIR/manifest.txt" 2>/dev/null || true
    fi
    disarm "$FAULT_DIR" || true
    isp_line "$DOWN" "$UP" 2>/dev/null || true       # always leave the ISP at its nominal rate
    router_clear
    give_back "$FAULT_DIR" "${FAULT_NEW:-0}" "$OUT"
  fi
  exit "$rc"
}

if [[ ${BASH_SOURCE[0]} == "$0" ]]; then fault_run; fi
