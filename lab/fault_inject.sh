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
#   LOAD_DIR=down    which direction carries the 4-flow load: down | up | both (default down).
#                    up runs `iperf3 -c 10.0.3.2 -P 4 -t LOAD_S` (no -R) into upload.json; both runs
#                    the download and the upload at once (upload server on port 5202, started here)
#   STEP_DIR=down    which ISP direction steps: down | up (default down). up needs LOAD_DIR up or
#                    both and down needs LOAD_DIR down or both. STEP_DIR=up shapes the ISP upload
#                    through isp_line, which leaves a netem root on ll-isp i1 alone, so it is
#                    refused while netem is there (a silent no-op would measure nothing).
#   OUT=results      a new run dir <OUT>/<stamp>-fault-laglens is created, never reused
# stability.json is for the stepped direction (isp = STEP_TO); with a loaded other direction
# stability_other.json counts that direction's rate events (idle/loaded check).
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
LOAD_DIR=${LOAD_DIR:-down}; STEP_DIR=${STEP_DIR:-down}

now() { date +%s.%N; }

step_line() {  # step_line RATE: set the stepped ISP direction, the other one stays nominal
  if [[ $STEP_DIR == up ]]; then isp_line "$DOWN" "$1"; else isp_line "$1" "$UP"; fi
}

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
  case $LOAD_DIR in down|up|both) ;; *) echo "LOAD_DIR must be down, up or both" >&2; return 1;; esac
  case $STEP_DIR in down|up) ;; *) echo "STEP_DIR must be down or up" >&2; return 1;; esac
  if [[ $STEP_DIR == up && $LOAD_DIR == down ]]; then
    echo "STEP_DIR=up needs LOAD_DIR=up or both (no upload load to measure)" >&2; return 1
  fi
  if [[ $STEP_DIR == down && $LOAD_DIR == up ]]; then
    echo "STEP_DIR=down needs LOAD_DIR=down or both (no download load to measure)" >&2; return 1
  fi
  if [[ $STEP_DIR == up ]] && tc -n ll-isp qdisc show dev i1 2>/dev/null | grep -q netem; then
    echo "STEP_DIR=up cannot shape the ISP upload: netem is the root on ll-isp i1 (isp_line leaves it alone)" >&2
    return 1
  fi
  local isp_kbit nominal nominal_kbit
  isp_kbit=$(rate_kbit "$STEP_TO")
  if [[ $STEP_DIR == up ]]; then nominal=$UP; else nominal=$DOWN; fi
  nominal_kbit=$(rate_kbit "$nominal")

  local out_new=0 dir
  [[ -d $OUT ]] || out_new=1
  dir=$(new_run_dir fault-laglens) || return 1   # never reuses a dir (-2, -3 on a same-second run)
  FAULT_DIR=$dir FAULT_NEW=$out_new FAULT_FAIL=""
  trap fault_cleanup EXIT INT TERM

  isp_line "$DOWN" "$UP"            # start from the nominal line
  # 5 s arm sleep + idle + 1 s + load, plus 30 s so the daemon outlives the window
  RUN_DIR=$dir                      # a router_mode failure marks this run failed (run_abort)
  router_mode laglens "$dir" "$(( 5 + IDLE_S + 1 + LOAD_S + 30 ))"
  RUN_DIR=""; trap fault_cleanup EXIT INT TERM  # router_mode drops its own EXIT trap on success
  { echo "mode=laglens-fault DOWN=$DOWN UP=$UP STEP_TO=$STEP_TO STEP_AT=$STEP_AT STEP_BACK_AT=${STEP_BACK_AT:-none} LOAD_DIR=$LOAD_DIR STEP_DIR=$STEP_DIR IDLE_S=$IDLE_S LOAD_S=$LOAD_S kernel=$(uname -r)"
    echo "label=EMULATED, SMOKE ONLY, UNVERIFIED until run on the VM"
    tc -n ll-rtr -s qdisc show; tc -n ll-isp qdisc show; } > "$dir/manifest.txt"

  record_isp "$dir" start
  echo "[fault] idle probe ${IDLE_S}s"
  probe "$IDLE_S" > "$dir/idle_rtt.txt"
  check_base_rtt "$dir/idle_rtt.txt" "$dir" \
    || { FAULT_FAIL="idle RTT check failed (see $dir/isp_qdisc_start.txt)"; return 1; }
  local t_load; t_load=$(now)
  echo "[fault] ${LOAD_S}s load ($LOAD_DIR); ISP $STEP_DIR -> $STEP_TO at +${STEP_AT}s"
  local ipf="" ipu="" up_port=5201
  if [[ $LOAD_DIR == both ]]; then   # one iperf3 server serves one test at a time
    up_port=5202
    ip netns exec ll-srv iperf3 -s -p "$up_port" -D -I "$dir/iperf3_up_server.pid" >/dev/null
  fi
  if [[ $LOAD_DIR == down || $LOAD_DIR == both ]]; then
    ip netns exec ll-cli iperf3 -c 10.0.3.2 -R -P 4 -t "$LOAD_S" -J > "$dir/download.json" &
    ipf=$!
  fi
  if [[ $LOAD_DIR == up || $LOAD_DIR == both ]]; then
    ip netns exec ll-cli iperf3 -c 10.0.3.2 -p "$up_port" -P 4 -t "$LOAD_S" -J > "$dir/upload.json" &
    ipu=$!
  fi
  probe "$LOAD_S" > "$dir/load_rtt.txt" &
  local prb=$!
  sleep "$STEP_AT"
  local t_step; t_step=$(now)
  step_line "$STEP_TO"
  local t_back=""
  if [[ -n $STEP_BACK_AT ]]; then
    sleep "$(( STEP_BACK_AT - STEP_AT ))"
    t_back=$(now); step_line "$nominal"
  fi
  local irc=0 iuc=0 prc=0
  [[ -z $ipf ]] || wait "$ipf" || irc=$?
  [[ -z $ipu ]] || wait "$ipu" || iuc=$?
  local t_end; t_end=$(now)
  wait "$prb" || prc=$?
  [[ $irc -eq 0 ]] || FAULT_FAIL="iperf3 load exited $irc (see $dir/download.json)"
  [[ $iuc -eq 0 ]] || FAULT_FAIL="${FAULT_FAIL:+$FAULT_FAIL; }iperf3 upload load exited $iuc (see $dir/upload.json)"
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
      "$nominal_kbit" "$sf") || { FAULT_FAIL="bad shape_frac: $sf"; return 1; }
    sb_args=(--step-back-ts "$t_back" --back-isp-kbit "$nominal_kbit" --cap-kbit "$cap_kbit")
  fi
  python3 -I "$here/stability.py" "$dir/decisions.jsonl" --isp-kbit "$isp_kbit" --dir "$STEP_DIR" \
    --end-ts "$t_end" --load-end-ts "$t_end" --step-ts "$t_step" ${sb_args[@]+"${sb_args[@]}"} \
    --out "$dir/stability.json" \
    || FAULT_FAIL="${FAULT_FAIL:+$FAULT_FAIL; }stability.py failed"
  if [[ $LOAD_DIR != down ]]; then   # upload is loaded: report the non-stepped direction's rate events
    local other=up loaded=0; [[ $STEP_DIR == up ]] && other=down
    [[ $LOAD_DIR == both ]] && loaded=1
    python3 -I - "$dir/decisions.jsonl" "$other" "$t_load" "$t_end" "$dir/stability_other.json" "$loaded" <<'PY' \
      || FAULT_FAIL="${FAULT_FAIL:+$FAULT_FAIL; }stability_other report failed"
import json, sys
path, other, t0, t1, out, loaded = sys.argv[1:7]
t0, t1 = float(t0), float(t1)
rows = []
for line in open(path):
    try:
        e = json.loads(line)
    except ValueError:
        continue
    if e.get("type") == "rate" and e.get("dir") == other and t0 <= e.get("ts", 0) <= t1:
        rows.append(e)
src = {}
for e in rows:
    k = e.get("source", "estimator")
    src[k] = src.get(k, 0) + 1
rep = {"dir": other, "loaded": loaded == "1", "rate_events": len(rows), "rate_sources": src,
       "upward_events": sum(1 for e in rows if (e.get("new_kbit") or 0) > (e.get("old_kbit") or 0)),
       "label": "EMULATED, SMOKE ONLY"}
json.dump(rep, open(out, "w"), indent=2)
print(json.dumps(rep))
PY
  fi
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
    [[ ! -s $FAULT_DIR/iperf3_up_server.pid ]] || kill "$(cat "$FAULT_DIR/iperf3_up_server.pid")" 2>/dev/null || true
    isp_line "$DOWN" "$UP" 2>/dev/null || true       # always leave the ISP at its nominal rate
    router_clear
    give_back "$FAULT_DIR" "${FAULT_NEW:-0}" "$OUT"
  fi
  exit "$rc"
}

if [[ ${BASH_SOURCE[0]} == "$0" ]]; then fault_run; fi
