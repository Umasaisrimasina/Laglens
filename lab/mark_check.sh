#!/usr/bin/env bash
# Daemon-level nft mark refresh check (EMULATED, SMOKE ONLY).
# UNVERIFIED until run on the Linux VM (needs root, the testbed up, nft, iperf3).
#
#   sudo ./lab/testbed.sh up                      # once
#   sudo OUT=results ./lab/mark_check.sh          # marks only
#   sudo OUT=results BOOST=1 ./lab/mark_check.sh  # also POST a boost for the client
#
# Runs the laglens daemon in ll-rtr with a 4-flow download from the client (10.0.1.2) and
# samples `nft -n list set inet laglens bulk4` every SAMPLE_S seconds into mark_samples.txt.
# The marks are refreshed by the daemon itself (destroy + add, timeout 60 s, once per tick),
# never by a manual nft call. Checks (details in mark_check.json):
#   1. bulk4 holds elements for the client IP
#   2. the daemon refreshes them: an element's `expires` rose again after it had fallen, or
#      the same element was still there >= 62 s after it was first seen with expires >= 55 s
#   3. decisions.jsonl has no `error` events and no log contains 'No such file'
#      (samples taken before the daemon created its table, i.e. before the first successful
#      listing, are ignored; later ones count)
#   BOOST=1: POST /api/intent/boost (loopback dashboard, token from LAGLENS_TOKEN) for the client
#      IP during the run; boost4 must show the element with expires <= BOOST_MIN x 60 s and the
#      value must only fall. The daemon adds a boost once (it does not refresh it), so "refresh"
#      here means the element stays and counts down.
# Env: LOAD_S=100 (>= 40; check 2 needs first-seen delay + 62 s + one sample period, so keep it >= 90)
#      SAMPLE_S=5  CLIENT_IP=10.0.1.2  BOOST=0  BOOST_MIN=2  OUT=results
# Writes mark_samples.txt, (boost_samples.txt, boost_response.json), mark_check.json,
# decisions.jsonl, daemon.log, manifest.txt (status=ok or status=failed).
set -euo pipefail

here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
LOAD_S=${LOAD_S:-100}
# shellcheck source=lab/testbed.sh
source "$here/testbed.sh"
SAMPLE_S=${SAMPLE_S:-5}; CLIENT_IP=${CLIENT_IP:-10.0.1.2}; BOOST=${BOOST:-0}; BOOST_MIN=${BOOST_MIN:-2}
MARK_NEW=0; MARK_DIR=""; MARK_FAIL=""

mark_run() {
  need_tools
  ip netns list | grep -q '^ll-rtr' || { echo "testbed is not up: run ./lab/testbed.sh up" >&2; return 1; }
  [[ $LOAD_S =~ ^[0-9]+$ && $SAMPLE_S =~ ^[0-9]+$ && $BOOST_MIN =~ ^[0-9]+$ ]] \
    || { echo "LOAD_S, SAMPLE_S and BOOST_MIN must be whole numbers" >&2; return 1; }
  (( LOAD_S >= 40 )) || { echo "LOAD_S must be at least 40 (the classifier needs a sustained bulk load)" >&2; return 1; }
  (( SAMPLE_S >= 1 )) || { echo "SAMPLE_S must be at least 1" >&2; return 1; }
  case $BOOST in 0|1) ;; *) echo "BOOST must be 0 or 1" >&2; return 1;; esac
  (( BOOST_MIN >= 1 && BOOST_MIN <= 60 )) || { echo "BOOST_MIN must be 1 to 60" >&2; return 1; }
  [[ $CLIENT_IP =~ ^[0-9.]+$ ]] || { echo "CLIENT_IP must be an IPv4 address" >&2; return 1; }

  local dir; [[ -d $OUT ]] || MARK_NEW=1
  dir=$(new_run_dir markcheck-laglens) || return 1   # never reuses a dir (-2, -3 on a same-second run)
  MARK_DIR=$dir
  trap mark_cleanup EXIT INT TERM

  isp_line "$DOWN" "$UP"
  router_clear
  DLOG0=$({ wc -l < "$here/../results/live/decisions.jsonl"; } 2>/dev/null || echo 0)
  local port=8080 ui=(--no-dashboard) secs=$(( 5 + LOAD_S + 20 ))
  if [[ $BOOST == 1 ]]; then
    ui=()
    port=$(python3 -I -c '
import json, sys
print(json.load(open(sys.argv[1]))["dashboard"]["port"])' "$here/../configs/lab.json") \
      || { MARK_FAIL="cannot read the dashboard port from configs/lab.json"; return 1; }
  fi
  { echo "mode=markcheck BOOST=$BOOST BOOST_MIN=$BOOST_MIN LOAD_S=$LOAD_S SAMPLE_S=$SAMPLE_S CLIENT_IP=$CLIENT_IP kernel=$(uname -r)"
    echo "label=EMULATED, SMOKE ONLY, UNVERIFIED until run on the VM"; } > "$dir/manifest.txt"
  # exec keeps the subshell pid as the daemon pid, so disarm can signal it
  ( cd "$here/.." && exec ip netns exec ll-rtr env PYTHONPATH="$PWD" LAGLENS_TOKEN=lab-mark-check \
      python3 -m laglens --config configs/lab.json ${ui[@]+"${ui[@]}"} --seconds "$secs" \
      >> "$dir/daemon.log" 2>&1 ) &
  echo $! > "$dir/daemon.pid"
  sleep 5

  echo "[mark] ${LOAD_S}s 4-flow download, sampling bulk4 every ${SAMPLE_S}s (BOOST=$BOOST)"
  # diagnostics: record the router's conntrack accounting (bulk classification depends on it)
  ip netns exec ll-rtr sysctl net.netfilter.nf_conntrack_acct > "$dir/conntrack_acct.txt" 2>&1 || true
  ip netns exec ll-cli iperf3 -c 10.0.3.2 -R -P 4 -t "$LOAD_S" -J > "$dir/download.json" &
  local ipf=$! t0 posted=0 dumped=0 now_s
  t0=$(date +%s)
  : > "$dir/mark_samples.txt"
  [[ $BOOST == 1 ]] && : > "$dir/boost_samples.txt"
  while kill -0 "$ipf" 2>/dev/null; do
    now_s=$(date +%s)
    { echo "# $now_s"; ip netns exec ll-rtr nft -n list set inet laglens bulk4 2>&1; } >> "$dir/mark_samples.txt" || true
    if (( dumped == 0 )); then   # once during the load: show the client's accounted flows
      dumped=1
      { ip netns exec ll-rtr conntrack -L -o extended 2>&1 | grep "$CLIENT_IP" | head; } \
        > "$dir/conntrack_midrun.txt" 2>&1 || true
    fi
    if [[ $BOOST == 1 ]]; then
      if (( posted == 0 && now_s - t0 >= 10 )); then
        posted=1
        post_boost "$port" > "$dir/boost_response.json" 2>&1 || MARK_FAIL="boost POST failed (see $dir/boost_response.json)"
      fi
      { echo "# $now_s"; ip netns exec ll-rtr nft -n list set inet laglens boost4 2>&1; } >> "$dir/boost_samples.txt" || true
    fi
    sleep "$SAMPLE_S"
  done
  local irc=0; wait "$ipf" || irc=$?
  [[ $irc -eq 0 ]] || MARK_FAIL="${MARK_FAIL:+$MARK_FAIL; }iperf3 load exited $irc (see $dir/download.json)"
  if ! daemon_alive "$dir"; then
    MARK_FAIL="${MARK_FAIL:+$MARK_FAIL; }laglens daemon exited before the load ended (see $dir/daemon.log)"
  fi

  disarm "$dir"
  ( cd "$here/.." && ip netns exec ll-rtr env PYTHONPATH="$PWD" python3 -m laglens \
      --config configs/lab.json --reset >> "$dir/daemon.log" 2>&1 ) || true
  tail -n +"$(( ${DLOG0:-0} + 1 ))" "$here/../results/live/decisions.jsonl" \
    > "$dir/decisions.jsonl" 2>/dev/null || echo "note: no decision log found to copy" >&2

  python3 -I "$here/nft_expires.py" "$dir" "$CLIENT_IP" "$BOOST" "$BOOST_MIN" \
    || MARK_FAIL="${MARK_FAIL:+$MARK_FAIL; }mark checks failed (see $dir/mark_check.json)"
  if [[ -n $MARK_FAIL ]]; then
    echo "[mark] FAILED: $MARK_FAIL" >&2
    return 1   # mark_cleanup records status=failed and keeps the evidence
  fi
  echo "status=ok" >> "$dir/manifest.txt"
  echo "[mark] done: $dir (EMULATED, SMOKE ONLY; UNVERIFIED until run on the VM)"
}

post_boost() {  # POST a boost for CLIENT_IP to the daemon's loopback dashboard inside ll-rtr
  ip netns exec ll-rtr python3 -I - "$1" "$CLIENT_IP" "$BOOST_MIN" <<'PY'
import json, sys, urllib.request
port, ip, minutes = sys.argv[1], sys.argv[2], int(sys.argv[3])
req = urllib.request.Request(
    f"http://127.0.0.1:{port}/api/intent/boost",
    data=json.dumps({"ip": ip, "minutes": minutes}).encode(),
    headers={"Content-Type": "application/json", "Authorization": "Bearer lab-mark-check"})
with urllib.request.urlopen(req, timeout=10) as r:
    print(r.read().decode())
PY
}

mark_cleanup() {
  local rc=$?
  trap - EXIT INT TERM
  jobs -p | xargs kill 2>/dev/null || true
  if [[ -n ${MARK_DIR:-} ]]; then
    if [[ $rc -ne 0 ]]; then   # evidence stays; only status lines are appended
      [[ -z ${MARK_FAIL:-} ]] || echo "failure=$MARK_FAIL" >> "$MARK_DIR/manifest.txt" 2>/dev/null || true
      echo "status=failed exit=$rc" >> "$MARK_DIR/manifest.txt" 2>/dev/null || true
    fi
    disarm "$MARK_DIR" || true
    router_clear
    give_back "$MARK_DIR" "${MARK_NEW:-0}" "$OUT"
  fi
  exit "$rc"
}

if [[ ${BASH_SOURCE[0]} == "$0" ]]; then mark_run; fi
