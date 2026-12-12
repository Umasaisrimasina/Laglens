#!/usr/bin/env bash
# LagLens Round-1 evidence testbed (EMULATED home network on one Linux machine).
#
#   cli ──── rtr (device under test) ──── isp (bloated bottleneck) ──── srv
#
# The isp namespace models an ISP line with an oversized FIFO buffer (tbf with a long
# latency budget), which is where bufferbloat normally lives. rtr is our router: in mode
# "none" it just forwards; in mode "cake" it shapes upload with CAKE on its WAN side and
# download with CAKE (ingress) on an IFB, slightly below the line rate, so the queue moves
# into CAKE where it is managed.
#
# Scenario "download": measure a call-like probe (ping every 20 ms) idle, then while a
# 4-flow bulk download runs (the brief's "ISO download during a video call").
#
# Usage (root):
#   ./testbed.sh up                 # build namespaces (IPv4 + IPv6)
#   ./testbed.sh run none           # scenario with no QoS
#   ./testbed.sh run laglens        # scenario with the LagLens daemon in ll-rtr (needs repo + nft)
#   ./testbed.sh run cake           # scenario with CAKE on the router (needs sch_cake + ifb)
#   ./testbed.sh clear              # remove router qdiscs and the IFB (failure cleanup)
#   ./testbed.sh step 20mbit        # change the ISP line rate on the fly (100 -> 20 Mbps test)
#   ./testbed.sh down               # remove everything
# Optional extras (off by default; existing modes behave exactly as before):
#   CLIENTS=1 ./testbed.sh up       # also tv1-tv3 and game on bridge br-lan in ll-rtr (S3)
#   ISP2=1 ./testbed.sh up          # also a second ISP namespace ll-isp2 on r2 (S5, EMULATED)
#   ./testbed.sh clients | isp2     # add the same extras to a testbed that is already up
#   ./testbed.sh arm MODE DIR [SECS] # set the router arm: none|cake|laglens|autorate (runner use);
#                                     SECS = how long the laglens daemon runs (must cover the scenario)
#   ./testbed.sh disarm DIR | alive DIR  # stop / probe the laglens daemon armed into run dir DIR
#     autorate = CAKE + cake-autorate; needs CAKE_AUTORATE_DIR (clone) and CAKE_AUTORATE_CONFIG
#     (D6: skip and document if it does not work within 30 min)
# laglens mode also writes daemon.log and decisions.jsonl (this run's events) into the run dir.
# up() sets net.netfilter.nf_conntrack_acct=1 in ll-rtr (per-netns; the collector needs per-flow
# byte counters for bulk classification).
# Env: DOWN=100mbit UP=20mbit BASE_DELAY=10ms LOAD_S=30 IDLE_S=10 OUT=results
set -euo pipefail

DOWN=${DOWN:-100mbit}; UP=${UP:-20mbit}; BASE_DELAY=${BASE_DELAY:-10ms}
LOAD_S=${LOAD_S:-30}; IDLE_S=${IDLE_S:-10}; OUT=${OUT:-results}
NS=(cli rtr isp srv)
EXTRA_NS=(tv1 tv2 tv3 game isp2)  # optional namespaces, removed by "down" if present
DLOG0=0
# pid file of the iperf3 server that `up` starts in ll-srv; `down` stops exactly that pid
SRV_PIDFILE=${LL_SRV_PIDFILE:-/run/laglens-iperf3-srv.pid}
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)

rate_kbit() {  # "100mbit" -> 100000
  local v; v=$(printf '%s' "$1" | tr '[:upper:]' '[:lower:]')  # bash 3.2 safe
  case $v in *gbit) echo $(( ${v%gbit} * 1000000 ));; *mbit) echo $(( ${v%mbit} * 1000 ));;
             *kbit) echo "${v%kbit}";; *) echo "unsupported rate $1" >&2; exit 1;; esac
}

need_tools() {  # fail early with an install hint instead of a bare exec error
  local t pkg missing=0
  for t in ip tc nft conntrack jq iperf3; do
    command -v "$t" >/dev/null 2>&1 && continue
    case $t in ip|tc) pkg=iproute2;; nft) pkg=nftables;; *) pkg=$t;; esac
    echo "missing tool '$t': install it with: sudo apt install -y $pkg" >&2; missing=1
  done
  [[ $missing -eq 0 ]] || exit 1
}

proc_args() {  # command line of pid $1 (/proc on Linux, ps elsewhere)
  if [[ -r /proc/$1/cmdline ]]; then tr '\0' ' ' < "/proc/$1/cmdline"; else ps -p "$1" -o args= 2>/dev/null; fi
}

stop_srv() {  # stop the iperf3 -s -D started by `up` (its pid file only; never the system iperf3 service)
  local pid i; pid=$(cat "$SRV_PIDFILE" 2>/dev/null) || return 0
  if [[ $pid =~ ^[0-9]+$ ]] && kill -0 "$pid" 2>/dev/null \
      && proc_args "$pid" | grep -Eq 'iperf3.* -s( |$)'; then  # guard against a recycled pid
    kill -TERM "$pid" 2>/dev/null || true
    for i in 1 2 3 4 5 6 7 8 9 10; do kill -0 "$pid" 2>/dev/null || break; sleep 0.2; done
    kill -0 "$pid" 2>/dev/null && kill -KILL "$pid" 2>/dev/null || true
  fi
  rm -f "$SRV_PIDFILE"
  return 0
}

up() {
  need_tools
  for n in "${NS[@]}"; do ip netns add "ll-$n"; ip -n "ll-$n" link set lo up; done
  # links: cli<->rtr (lan), rtr<->isp (wan), isp<->srv (core)
  ip link add c0 netns ll-cli type veth peer name r0 netns ll-rtr
  ip link add r1 netns ll-rtr type veth peer name i0 netns ll-isp
  ip link add i1 netns ll-isp type veth peer name s0 netns ll-srv
  addr() { ip -n "ll-$1" addr add "$3" dev "$2"; ip -n "ll-$1" link set "$2" up; }
  addr cli c0 10.0.1.2/24; addr rtr r0 10.0.1.1/24; addr rtr r1 10.0.2.1/24
  addr isp i0 10.0.2.2/24; addr isp i1 10.0.3.1/24; addr srv s0 10.0.3.2/24
  for n in rtr isp; do ip netns exec "ll-$n" sysctl -qw net.ipv4.ip_forward=1; done
  # per-netns: per-flow byte/packet counters in ll-rtr so the collector can classify bulk flows
  ip netns exec ll-rtr sysctl -qw net.netfilter.nf_conntrack_acct=1 2>/dev/null || true
  ip -n ll-cli route add default via 10.0.1.1; ip -n ll-rtr route add default via 10.0.2.2
  ip -n ll-isp route add 10.0.1.0/24 via 10.0.2.1; ip -n ll-srv route add default via 10.0.3.1
  if [[ -d /proc/sys/net/ipv6 ]]; then  # dual-stack (brief: IPv6 where available)
    addr cli c0 fd00:1::2/64; addr rtr r0 fd00:1::1/64; addr rtr r1 fd00:2::1/64
    addr isp i0 fd00:2::2/64; addr isp i1 fd00:3::1/64; addr srv s0 fd00:3::2/64
    for n in rtr isp; do ip netns exec "ll-$n" sysctl -qw net.ipv6.conf.all.forwarding=1; done
    ip -n ll-cli -6 route add default via fd00:1::1; ip -n ll-rtr -6 route add default via fd00:2::2
    ip -n ll-isp -6 route add fd00:1::/64 via fd00:2::1; ip -n ll-srv -6 route add default via fd00:3::1
    sleep 2  # IPv6 duplicate address detection
  else
    echo "note: kernel has no IPv6; running IPv4 only" >&2
  fi
  # base RTT on the core link, if netem exists in this kernel (before isp_line, which keeps a netem root)
  if ! tc -n ll-isp qdisc add dev i1 root netem delay "$BASE_DELAY" 2>/dev/null; then
    echo "note: netem unavailable; base RTT not emulated (queueing delay still is)" >&2
  fi
  isp_line "$DOWN" "$UP"
  stop_srv   # never leave a server of an earlier `up` behind
  ip netns exec ll-srv iperf3 -s -D -I "$SRV_PIDFILE" >/dev/null
  echo "testbed up: DOWN=$DOWN UP=$UP (EMULATED)"
  if [[ ${CLIENTS:-0} == 1 ]]; then up_clients; fi
  if [[ ${ISP2:-0} == 1 ]]; then up_isp2; fi
  return 0
}

isp_line() {  # bloated FIFO bottleneck: tbf with ~500 ms of buffer each way
  tc -n ll-isp qdisc replace dev i0 root tbf rate "$1" burst 64kbit latency 500ms  # download
  # i1 may carry the netem base delay: leave a netem root alone (upload shaping then sits on rtr)
  if ! tc -n ll-isp qdisc show dev i1 2>/dev/null | grep -q netem; then
    tc -n ll-isp qdisc replace dev i1 root tbf rate "$2" burst 32kbit latency 500ms 2>/dev/null || true
  fi
}

router_clear() {  # remove any router qdisc/IFB config; safe to call at any point
  tc -n ll-rtr qdisc del dev r1 root 2>/dev/null || true
  tc -n ll-rtr qdisc del dev r1 ingress 2>/dev/null || true
  ip -n ll-rtr link del ifb-wan 2>/dev/null || true
  return 0
}

router_mode() {
  local mode=$1
  router_clear
  if [[ $mode == none ]]; then
    return 0
  fi
  # set -e aborts on the first failing command below; this trap then removes the partial
  # setup and keeps the original exit status. It is dropped once setup succeeded.
  trap '_rc=$?; router_clear; run_abort "$_rc"; exit "$_rc"' EXIT
  if [[ $mode == laglens ]]; then  # the daemon does its own setup (static CAKE, marks, control)
    local secs=${LAGLENS_SECONDS:-${3:-$(( IDLE_S + LOAD_S + 15 ))}}
    DLOG0=$({ wc -l < "$here/../results/live/decisions.jsonl"; } 2>/dev/null || echo 0)  # append-only log
    disarm "$2"   # never leave an earlier daemon running beside this one
    # exec keeps the subshell pid as the daemon pid, so disarm can signal it
    ( cd "$here/.." && exec ip netns exec ll-rtr env PYTHONPATH="$PWD" python3 -m laglens \
        --config configs/lab.json --no-dashboard --seconds "$secs" \
        >> "$2/daemon.log" 2>&1 ) &
    echo $! > "$2/daemon.pid"
    sleep 5  # let setup finish before measuring
    trap - EXIT
    return 0
  fi
  if [[ $mode == cake || $mode == autorate ]]; then
    local d u; d=$(( $(rate_kbit "$DOWN") * 90 / 100 )); u=$(( $(rate_kbit "$UP") * 90 / 100 ))
    modprobe ifb 2>/dev/null || true
    ip -n ll-rtr link add ifb-wan type ifb
    ip -n ll-rtr link set ifb-wan up
    tc -n ll-rtr qdisc add dev r1 root cake bandwidth "${u}kbit" diffserv4 dual-srchost nat
    tc -n ll-rtr qdisc add dev r1 handle ffff: ingress
    tc -n ll-rtr filter add dev r1 parent ffff: matchall action mirred egress redirect dev ifb-wan
    tc -n ll-rtr qdisc add dev ifb-wan root cake bandwidth "${d}kbit" diffserv4 dual-dsthost nat ingress
    if [[ $mode == autorate ]]; then
      start_autorate "$2"
    fi
    trap - EXIT
    return 0
  fi
  echo "unknown mode $mode" >&2; exit 1   # keeps the EXIT trap: clears the router and marks a run failed
}

daemon_alive() {  # exit 0 if the laglens daemon recorded in run dir $1 is running
  local pid; pid=$(cat "$1/daemon.pid" 2>/dev/null) || return 1
  [[ -n $pid ]] && kill -0 "$pid" 2>/dev/null
}

disarm() {  # stop the laglens daemon of run dir $1 (SIGTERM, wait up to 20 s, then SIGKILL)
  local pid i; pid=$(cat "$1/daemon.pid" 2>/dev/null) || return 0
  [[ -n $pid ]] || return 0
  if kill -0 "$pid" 2>/dev/null; then
    kill -TERM "$pid" 2>/dev/null || true
    for i in $(seq 1 40); do kill -0 "$pid" 2>/dev/null || break; sleep 0.5; done
    kill -0 "$pid" 2>/dev/null && kill -KILL "$pid" 2>/dev/null || true
  fi
  rm -f "$1/daemon.pid"
}

start_autorate() {  # cake-autorate (lynxthecat) on top of static CAKE; the commit goes in the run dir
  local dir=${CAKE_AUTORATE_DIR:-} cfg=${CAKE_AUTORATE_CONFIG:-}
  if [[ -z $dir || ! -f $dir/cake-autorate.sh || -z $cfg || ! -f $cfg ]]; then
    echo "arm autorate skipped: set CAKE_AUTORATE_DIR (clone with cake-autorate.sh) and" \
         "CAKE_AUTORATE_CONFIG; record the reason in REPORT and HANDOFF (D6)" >&2
    exit 3
  fi
  git -C "$dir" rev-parse HEAD > "$1/autorate_commit.txt" 2>/dev/null || echo unknown > "$1/autorate_commit.txt"
  ( cd "$dir" && ip netns exec ll-rtr bash ./cake-autorate.sh "$cfg" >> "$1/autorate.log" 2>&1 ) &
  sleep 3
}

# --- optional extras: S3 client namespaces on a bridge, S5 second ISP -----------------------
up_clients() {  # tv1-tv3 + game on bridge br-lan inside ll-rtr (10.0.4.0/24, fd00:4::/64)
  ip netns list | grep -q '^ll-rtr' || { echo "run up first" >&2; exit 1; }
  ip -n ll-rtr link add br-lan type bridge
  ip -n ll-rtr addr add 10.0.4.1/24 dev br-lan; ip -n ll-rtr link set br-lan up
  ip -n ll-isp route add 10.0.4.0/24 via 10.0.2.1
  local v6=0; [[ -d /proc/sys/net/ipv6 ]] && v6=1
  if [[ $v6 -eq 1 ]]; then
    ip -n ll-rtr addr add fd00:4::1/64 dev br-lan
    ip -n ll-isp -6 route add fd00:4::/64 via fd00:2::1
  fi
  local n host=11 ip4
  for n in tv1 tv2 tv3 game; do
    if [[ $n == game ]]; then host=20; fi
    ip netns add "ll-$n"; ip -n "ll-$n" link set lo up
    ip link add e0 netns "ll-$n" type veth peer name "b-$n" netns ll-rtr
    ip -n ll-rtr link set "b-$n" master br-lan; ip -n ll-rtr link set "b-$n" up
    ip4=10.0.4.$host
    ip -n "ll-$n" addr add "$ip4/24" dev e0; ip -n "ll-$n" link set e0 up
    ip -n "ll-$n" route add default via 10.0.4.1
    if [[ $v6 -eq 1 ]]; then
      ip -n "ll-$n" addr add "fd00:4::$host/64" dev e0
      ip -n "ll-$n" -6 route add default via fd00:4::1
    fi
    host=$(( host + 1 ))
  done
  echo "clients up: tv1-tv3 10.0.4.11-13, game 10.0.4.20 on br-lan (EMULATED)"
}

up_isp2() {  # second ISP: rtr r2 <-> isp2 <-> srv s1; policy routing/NAT for S5 is set by the scenario
  ip netns list | grep -q '^ll-rtr' || { echo "run up first" >&2; exit 1; }
  ip netns add ll-isp2; ip -n ll-isp2 link set lo up
  ip link add r2 netns ll-rtr type veth peer name j0 netns ll-isp2
  ip link add j1 netns ll-isp2 type veth peer name s1 netns ll-srv
  addr() { ip -n "ll-$1" addr add "$3" dev "$2"; ip -n "ll-$1" link set "$2" up; }
  addr rtr r2 10.0.5.1/24; addr isp2 j0 10.0.5.2/24
  addr isp2 j1 10.0.6.1/24; addr srv s1 10.0.6.2/24
  ip netns exec ll-isp2 sysctl -qw net.ipv4.ip_forward=1
  ip -n ll-isp2 route add 10.0.1.0/24 via 10.0.5.1; ip -n ll-isp2 route add 10.0.4.0/24 via 10.0.5.1
  ip -n ll-isp2 route add default via 10.0.6.2
  ip -n ll-srv route add 10.0.5.0/24 via 10.0.6.1
  tc -n ll-isp2 qdisc replace dev j0 root tbf rate "${DOWN2:-50mbit}" burst 64kbit latency 500ms
  echo "isp2 up: 10.0.5.0/24 (rtr) and 10.0.6.0/24 (srv), line ${DOWN2:-50mbit} (EMULATED)"
}

probe() {  # call-like probe: ping every 20 ms, prints one RTT (ms) per line
  ip netns exec ll-cli ping -n -i 0.02 -w "$1" 10.0.3.2 2>/dev/null \
    | sed -n 's/.*time=\([0-9.]*\) ms.*/\1/p'
}

base_ms() {  # BASE_DELAY like "10ms" -> 10; 0 when it is not a plain ms value
  local v=${BASE_DELAY:-0}
  case $v in
    *[!0-9.ms]*|"") echo 0 ;;
    *ms) v=${v%ms}; case $v in ""|*[!0-9.]*) echo 0 ;; *) echo "$v" ;; esac ;;
    *) echo 0 ;;
  esac
}

record_isp() {  # record_isp DIR start|end: ISP qdisc snapshot; never fails the run
  { echo "# $2 $(date +%s)"; tc -n ll-isp qdisc show; } > "$1/isp_qdisc_$2.txt" 2>&1 || true
  return 0
}

check_base_rtt() {  # check_base_rtt IDLEFILE DIR: the idle RTT must show the emulated base delay
  local bms; bms=$(base_ms)
  if awk -v b="$bms" 'BEGIN { exit !(b + 0 == 0) }' || [[ ${ALLOW_NO_NETEM:-0} == 1 ]]; then
    return 0
  fi
  if ! grep -q netem "$2/isp_qdisc_start.txt" 2>/dev/null; then
    echo "base RTT check failed: no netem on ll-isp i1 (see $2/isp_qdisc_start.txt); set ALLOW_NO_NETEM=1 to accept" >&2
    return 1
  fi
  local n=0 p50
  [[ ! -s $1 ]] || n=$(grep -c . "$1" || true)
  if [[ $n -eq 0 ]]; then
    echo "base RTT check failed: no idle RTT samples in $1" >&2
    return 1
  fi
  p50=$(sort -n "$1" | awk '{ v[NR] = $1 } END { print (NR % 2) ? v[(NR + 1) / 2] : (v[NR / 2] + v[NR / 2 + 1]) / 2 }')
  if awk -v p="$p50" -v b="$bms" 'BEGIN { exit !(p + 0 < b / 2) }'; then
    echo "base RTT check failed: idle p50 ${p50} ms is below half of BASE_DELAY=$BASE_DELAY (netem not effective)" >&2
    return 1
  fi
  return 0
}

give_back() {  # under sudo, hand the run output back to the invoking user
  [[ $EUID -eq 0 && -n ${SUDO_USER:-} && $SUDO_USER != root ]] || return 0
  local own; own="$SUDO_USER:$(id -gn "$SUDO_USER" 2>/dev/null || echo "$SUDO_USER")"
  chown -R "$own" "$1" 2>/dev/null || true
  if [[ $2 -eq 1 ]]; then chown "$own" "$3" 2>/dev/null || true; fi
  return 0
}

RUN_DIR=""   # set while run() owns a result dir; run_abort uses it

run_abort() {  # failure cleanup (EXIT trap): stop background work, undo router config, mark the run
  local rc=${1:-1} d=$RUN_DIR
  [[ -n $d ]] || return 0
  RUN_DIR=""   # idempotent
  trap - EXIT
  local pids; pids=$(jobs -p 2>/dev/null) || pids=""
  [[ -z $pids ]] || kill $pids 2>/dev/null || true   # load generators / probes of this run
  disarm "$d" || true
  router_clear
  give_back "$d" 0 "$OUT"   # keep the result dir owned by the invoking user after a failure
  # evidence stays: only a status line is appended, nothing under $d is removed
  echo "status=failed exit=$rc" >> "$d/manifest.txt" 2>/dev/null || true
  echo "run failed (exit $rc); partial router config cleared, evidence kept in $d" >&2
  return 0
}

new_run_dir() {  # print a fresh result dir; never reuses one (two runs in one second get -2, -3 ...)
  local base="$OUT/$(date +%Y%m%d-%H%M%S)-$1" d n=1
  mkdir -p "$OUT"
  d=$base
  until mkdir "$d" 2>/dev/null; do
    n=$(( n + 1 ))
    [[ $n -le 99 ]] || { echo "cannot create a unique run dir under $OUT" >&2; return 1; }
    d="$base-$n"
  done
  echo "$d"
}

run() {
  need_tools
  local mode=$1 dir out_new=0 fail=""
  [[ -d $OUT ]] || out_new=1
  dir=$(new_run_dir "$mode") || exit 1
  RUN_DIR=$dir
  trap '_rc=$?; if [[ $_rc -ne 0 ]]; then run_abort "$_rc"; fi' EXIT
  router_mode "$mode" "$dir"
  trap '_rc=$?; if [[ $_rc -ne 0 ]]; then run_abort "$_rc"; fi' EXIT   # router_mode clears its own trap
  { echo "mode=$mode DOWN=$DOWN UP=$UP BASE_DELAY=$BASE_DELAY kernel=$(uname -r)"
    tc -n ll-rtr -s qdisc show; tc -n ll-isp qdisc show; } > "$dir/manifest.txt"
  record_isp "$dir" start
  echo "[$mode] idle probe ${IDLE_S}s"; probe "$IDLE_S" > "$dir/idle_rtt.txt"
  check_base_rtt "$dir/idle_rtt.txt" "$dir" || return 1
  echo "[$mode] probe under 4-flow download ${LOAD_S}s"
  ip netns exec ll-cli iperf3 -c 10.0.3.2 -R -P 4 -t "$LOAD_S" -J > "$dir/download.json" &
  local ipf=$!; sleep 1
  probe "$((LOAD_S - 2))" > "$dir/load_rtt.txt"
  local irc=0; wait "$ipf" || irc=$?
  [[ $irc -eq 0 ]] || fail="iperf3 load exited $irc (see $dir/download.json)"
  tc -n ll-rtr -s qdisc show > "$dir/qdisc_after.txt"
  record_isp "$dir" end
  if [[ $mode == laglens ]]; then  # the daemon must outlive the load and must not fail
    local dpid; dpid=$(cat "$dir/daemon.pid" 2>/dev/null || true)
    if ! daemon_alive "$dir"; then
      fail="${fail:+$fail; }laglens daemon exited before the load ended (see $dir/daemon.log)"
    fi
    if [[ -n $dpid ]]; then
      local drc=0; wait "$dpid" || drc=$?   # daemon ends by --seconds; its exit status counts
      [[ $drc -eq 0 ]] || fail="${fail:+$fail; }laglens daemon exited $drc (see $dir/daemon.log)"
    fi
  fi
  if [[ -n $fail ]]; then
    echo "$fail" >&2
    echo "failure=$fail" >> "$dir/manifest.txt"
    return 1   # the EXIT trap (run_abort) disarms, clears the router and records status=failed
  fi
  python3 -I "$here/summarize.py" "$dir"
  if [[ $mode == laglens ]]; then  # leave the namespace clean for the next run
    wait || true
    disarm "$dir"   # drop its pid file so the pid is never reused
    ( cd "$here/.." && ip netns exec ll-rtr env PYTHONPATH="$PWD" python3 -m laglens \
        --config configs/lab.json --reset >> "$dir/daemon.log" 2>&1 ) || true
    tail -n +"$(( ${DLOG0:-0} + 1 ))" "$here/../results/live/decisions.jsonl" \
      > "$dir/decisions.jsonl" 2>/dev/null \
      || echo "note: no decision log found to copy" >&2
  fi
  echo "status=ok" >> "$dir/manifest.txt"
  RUN_DIR=""; trap - EXIT
  give_back "$dir" "$out_new" "$OUT"
}

main() {
  case ${1:-} in
    up) up ;;
    run) run "${2:?mode none|cake|laglens}" ;;
    step) isp_line "${2:?rate}" "$UP"; DOWN=$2; echo "ISP download rate now $2" ;;
    clients) up_clients ;;
    isp2) up_isp2 ;;
    clear) router_clear ;;
    disarm) disarm "${2:?run dir}" ;;
    alive) daemon_alive "${2:?run dir}" ;;
    arm) need_tools; router_mode "${2:?mode none|cake|laglens|autorate}" "${3:?run dir}" "${4:-}" ;;
    down) stop_srv; for n in "${NS[@]}" "${EXTRA_NS[@]}"; do ip netns del "ll-$n" 2>/dev/null || true; done; echo "removed" ;;
    *) sed -n '2,33p' "$0"; exit 1 ;;
  esac
}

if [[ ${BASH_SOURCE[0]} == "$0" ]]; then main "$@"; fi
