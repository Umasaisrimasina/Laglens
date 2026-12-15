#!/usr/bin/env bash
# Real-home quick A/B: interleaved arms (none, laglens, none, laglens ...) on the live gateway.
# Usage (root, in the VM): lab/real_quick_orchestrator.sh [--dry-run]
# Env: ARMS="none laglens" N=2 IDLE=10 LOAD=30 WAN_IF=... LAN_IF=... CONFIG=configs/home_pc.local.json
#      DATE=20261213 OUT_ROOT=results (output: $OUT_ROOT/$DATE/real_home_quick/S1/<arm>/run<k>/)
# Per run: arm setup -> big cue + wait for Enter (sync with laptop) -> ping -D -i 0.1 1.1.1.1 for
# IDLE+LOAD s (split by epoch timestamp) -> WAN byte counters at load start/end -> tc snapshots,
# decisions.jsonl (laglens), manifest.txt -> stop daemon -> deploy/reset.sh -> 10 s pause.
#
# Verified from code: CLI is `python3 -m laglens --config FILE`; dashboard host/port come from the
# config keys dashboard.host/dashboard.port (no CLI flag; defaults 127.0.0.1:8080), so the config
# must keep those defaults; decisions go to config key log_path (default results/live/decisions.jsonl);
# daemon traps SIGINT/SIGTERM into safe mode (static CAKE) and exits; deploy/reset.sh takes an
# optional config path and needs root.
# UNVERIFIED (Mac sandbox has no root/Linux): ping -D on iproute2/iputils in the VM, tc output,
# real behaviour of the daemon under load. Only enp0s1 is never touched; iperf3 service is not touched.
set -uo pipefail

here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$here/.." && pwd)
dry=0
for a in "$@"; do
  case $a in
    --dry-run) dry=1;;
    -h|--help) sed -n 2,8p "$0"; exit 0;;
    *) echo "unknown argument: $a" >&2; exit 2;;
  esac
done

ARMS=${ARMS:-"none laglens"}
N=${N:-2}
IDLE=${IDLE:-10}
LOAD=${LOAD:-30}
if [[ -z ${WAN_IF:-} ]]; then
  echo "WAN_IF is required; set it to the real WAN interface" >&2
  exit 2
fi
if [[ -z ${LAN_IF:-} ]]; then
  echo "LAN_IF is required; set it to the real LAN interface" >&2
  exit 2
fi
CONFIG=${CONFIG:-configs/home_pc.local.json}
DATE=${DATE:-20261213}
OUT_ROOT=${OUT_ROOT:-results}
TARGET=1.1.1.1

valid_if() { [[ $1 =~ ^[A-Za-z0-9_.:-]{1,15}$ ]]; }
for v in "$WAN_IF" "$LAN_IF"; do
  valid_if "$v" || { echo "invalid interface name: $v" >&2; exit 2; }
  [[ $v == enp0s1 ]] && { echo "refusing to use management interface enp0s1" >&2; exit 2; }
  ip link show dev "$v" >/dev/null 2>&1 || {
    echo "interface not found: $v" >&2
    exit 2
  }
done
for v in "$N" "$IDLE" "$LOAD"; do
  [[ $v =~ ^[0-9]+$ && $v -ge 1 ]] || { echo "N, IDLE, LOAD must be positive integers" >&2; exit 2; }
done
for a in $ARMS; do
  [[ $a == none || $a == laglens ]] || { echo "unknown arm: $a (use none|laglens)" >&2; exit 2; }
done
if [[ $dry -eq 0 && $EUID -ne 0 ]]; then echo "must run as root (or use --dry-run)" >&2; exit 1; fi
[[ $CONFIG == /* ]] || CONFIG=$root/$CONFIG
[[ $OUT_ROOT == /* ]] || OUT_ROOT=$root/$OUT_ROOT

# run: print the command in dry-run mode, execute otherwise.
run() {
  if [[ $dry -eq 1 ]]; then printf '[dry-run]'; printf ' %q' "$@"; printf '\n'; return 0; fi
  "$@"
}

daemon_pid=""
stop_daemon() {
  if [[ -n $daemon_pid ]]; then
    kill -TERM "$daemon_pid" 2>/dev/null
    for _ in 1 2 3 4 5 6 7 8 9 10; do kill -0 "$daemon_pid" 2>/dev/null || break; sleep 1; done
    kill -KILL "$daemon_pid" 2>/dev/null
    wait "$daemon_pid" 2>/dev/null
    daemon_pid=""
  fi
}
do_reset() { run "$root/deploy/reset.sh" "$CONFIG" >/dev/null 2>&1 || true; }
cleaned=0
cleanup() {
  [[ $cleaned -eq 1 ]] && return
  cleaned=1
  echo "cleanup: stopping daemon and resetting" >&2
  if [[ $dry -eq 1 ]]; then echo "[dry-run] stop daemon; deploy/reset.sh $CONFIG"; return; fi
  stop_daemon
  do_reset
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

# Resolve log_path from config (stdlib only); relative paths are relative to the repo root.
log_path=results/live/decisions.jsonl
if [[ -f $CONFIG ]]; then
  lp=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1])).get("log_path",""))' "$CONFIG" 2>/dev/null || true)
  [[ -n $lp ]] && log_path=$lp
elif [[ $dry -eq 0 ]]; then
  echo "config not found: $CONFIG" >&2; exit 2
fi
[[ $log_path == /* ]] || log_path=$root/$log_path

rx() { cat "/sys/class/net/$WAN_IF/statistics/$1" 2>/dev/null || echo NA; }

# Split a ping -D log into per-reply "epoch seq ttl rtt_ms" and idle/load files by load start epoch.
parse_ping() {  # $1 raw, $2 parsed, $3 idle, $4 load, $5 load_start_epoch
  sed -nE 's/^\[([0-9.]+)\] .*icmp_seq=([0-9]+).*ttl=([0-9]+).*time=([0-9.]+) ms.*/\1 \2 \3 \4/p' "$1" > "$2"
  awk -v t="$5" '$1 <  t' "$2" > "$3"
  awk -v t="$5" '$1 >= t' "$2" > "$4"
}

cue() {
  echo
  echo "################################################################"
  echo "#"
  echo "#   RUN $1 · $2 · PRESS ENTER ON LAPTOP NOW"
  echo "#"
  echo "################################################################"
  echo "(then press Enter here to start the ${IDLE}s idle + ${LOAD}s load capture)"
}

one_run() {
  local k=$1 arm=$2 out
  out=$OUT_ROOT/$DATE/real_home_quick/S1/$arm/run$k
  echo "== run $k arm $arm -> $out"
  run mkdir -p "$out"
  do_reset
  if [[ $arm == laglens ]]; then
    if [[ $dry -eq 1 ]]; then
      echo "[dry-run] cd $root && python3 -m laglens --config $CONFIG &  (dashboard 127.0.0.1:8080)"
      echo "[dry-run] sleep 5"
    else
      : > "$log_path" 2>/dev/null || true   # fresh decisions log for this run
      (cd "$root" && exec python3 -m laglens --config "$CONFIG") > "$out/daemon.log" 2>&1 &
      daemon_pid=$!
      sleep 5
      kill -0 "$daemon_pid" 2>/dev/null || { echo "daemon exited early, see $out/daemon.log" >&2; return 1; }
    fi
  fi
  cue "$k" "$arm"
  if [[ $dry -eq 1 ]]; then
    echo "[dry-run] read -r  (wait for Enter)"
  else
    read -r _ || { echo "stdin closed" >&2; return 1; }
  fi
  local t0 tl t1 rx0 tx0 rx1 tx1
  t0=$(date +%s.%N)
  if [[ $dry -eq 1 ]]; then echo "[dry-run] tc -s qdisc show > $out/tc_before.txt"; else tc -s qdisc show > "$out/tc_before.txt" 2>&1 || true; fi
  if [[ $dry -eq 1 ]]; then
    echo "[dry-run] ping -D -i 0.1 -w $((IDLE + LOAD)) $TARGET > $out/ping_raw.txt (in background)"
    echo "[dry-run] sleep $IDLE; read rx_bytes/tx_bytes of $WAN_IF; sleep $LOAD; read again"
    echo "[dry-run] split ping by epoch into idle_rtt.txt / load_rtt.txt (parsed: ping_parsed.txt)"
    echo "[dry-run] tc -s qdisc show > $out/tc_after.txt; cp $log_path $out/decisions.jsonl"
    echo "[dry-run] write $out/manifest.txt"
  else
    ping -D -i 0.1 -w $((IDLE + LOAD)) "$TARGET" > "$out/ping_raw.txt" 2>&1 &
    local ping_pid=$!
    sleep "$IDLE"
    tl=$(date +%s.%N)
    rx0=$(rx rx_bytes); tx0=$(rx tx_bytes)
    sleep "$LOAD"
    rx1=$(rx rx_bytes); tx1=$(rx tx_bytes)
    t1=$(date +%s.%N)
    wait "$ping_pid" 2>/dev/null
    parse_ping "$out/ping_raw.txt" "$out/ping_parsed.txt" "$out/idle_rtt.txt" "$out/load_rtt.txt" "$tl"
    tc -s qdisc show > "$out/tc_after.txt" 2>&1 || true
    tc -s qdisc show dev "$WAN_IF" > "$out/tc_wan_after.txt" 2>&1 || true
    [[ $arm == laglens && -f $log_path ]] && cp "$log_path" "$out/decisions.jsonl"
    {
      echo "label=REAL HOME quick test"
      echo "time=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
      echo "arm=$arm"
      echo "run=$k"
      echo "wan_if=$WAN_IF"
      echo "lan_if=$LAN_IF"
      echo "kernel=$(uname -r)"
      echo "idle_s=$IDLE"
      echo "load_s=$LOAD"
      echo "ping_target=$TARGET"
      echo "start_epoch=$t0"
      echo "load_start_epoch=$tl"
      echo "end_epoch=$t1"
      echo "wan_rx_bytes_start=$rx0"
      echo "wan_rx_bytes_end=$rx1"
      echo "wan_tx_bytes_start=$tx0"
      echo "wan_tx_bytes_end=$tx1"
      echo "config=$CONFIG"
    } > "$out/manifest.txt"
  fi
  stop_daemon
  if [[ $dry -eq 1 ]]; then echo "[dry-run] stop daemon (SIGTERM)"; fi
  do_reset
  run sleep 10
}

for ((k = 1; k <= N; k++)); do
  for arm in $ARMS; do
    one_run "$k" "$arm" || { echo "run $k $arm failed" >&2; exit 1; }
  done
done
echo "done: $OUT_ROOT/$DATE/real_home_quick/S1"
