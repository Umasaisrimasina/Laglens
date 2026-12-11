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
#   ./testbed.sh step 20mbit        # change the ISP line rate on the fly (100 -> 20 Mbps test)
#   ./testbed.sh down               # remove everything
# laglens mode also writes daemon.log and decisions.jsonl (this run's events) into the run dir.
# Env: DOWN=100mbit UP=20mbit BASE_DELAY=10ms LOAD_S=30 IDLE_S=10 OUT=results
set -euo pipefail

DOWN=${DOWN:-100mbit}; UP=${UP:-20mbit}; BASE_DELAY=${BASE_DELAY:-10ms}
LOAD_S=${LOAD_S:-30}; IDLE_S=${IDLE_S:-10}; OUT=${OUT:-results}
NS=(cli rtr isp srv)
DLOG0=0
here=$(cd "$(dirname "$0")" && pwd)

rate_kbit() {  # "100mbit" -> 100000
  local v=${1,,}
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
  isp_line "$DOWN" "$UP"
  # base RTT on the core link, if netem exists in this kernel
  if ! tc -n ll-isp qdisc add dev i1 root netem delay "$BASE_DELAY" 2>/dev/null; then
    echo "note: netem unavailable; base RTT not emulated (queueing delay still is)" >&2
  fi
  ip netns exec ll-srv iperf3 -s -D >/dev/null
  echo "testbed up: DOWN=$DOWN UP=$UP (EMULATED)"
}

isp_line() {  # bloated FIFO bottleneck: tbf with ~500 ms of buffer each way
  tc -n ll-isp qdisc replace dev i0 root tbf rate "$1" burst 64kbit latency 500ms  # download
  tc -n ll-isp qdisc replace dev i1 root tbf rate "$2" burst 32kbit latency 500ms 2>/dev/null \
    || true  # i1 may carry netem; upload shaping then sits on rtr in cake mode
}

router_mode() {
  local mode=$1
  tc -n ll-rtr qdisc del dev r1 root 2>/dev/null || true
  tc -n ll-rtr qdisc del dev r1 ingress 2>/dev/null || true
  ip -n ll-rtr link del ifb-wan 2>/dev/null || true
  [[ $mode == none ]] && return
  if [[ $mode == laglens ]]; then  # the daemon does its own setup (static CAKE, marks, control)
    local secs=$(( IDLE_S + LOAD_S + 15 ))
    DLOG0=$(wc -l < "$here/../results/live/decisions.jsonl" 2>/dev/null || echo 0)  # append-only log
    ( cd "$here/.." && ip netns exec ll-rtr env PYTHONPATH="$PWD" python3 -m laglens \
        --config configs/lab.json --no-dashboard --seconds "$secs" \
        >> "$2/daemon.log" 2>&1 ) &
    sleep 5  # let setup finish before measuring
    return
  fi
  if [[ $mode == cake ]]; then
    local d u; d=$(( $(rate_kbit "$DOWN") * 90 / 100 )); u=$(( $(rate_kbit "$UP") * 90 / 100 ))
    modprobe ifb 2>/dev/null || true
    ip -n ll-rtr link add ifb-wan type ifb
    ip -n ll-rtr link set ifb-wan up
    tc -n ll-rtr qdisc add dev r1 root cake bandwidth "${u}kbit" diffserv4 dual-srchost nat
    tc -n ll-rtr qdisc add dev r1 handle ffff: ingress
    tc -n ll-rtr filter add dev r1 parent ffff: matchall action mirred egress redirect dev ifb-wan
    tc -n ll-rtr qdisc add dev ifb-wan root cake bandwidth "${d}kbit" diffserv4 dual-dsthost nat ingress
    return
  fi
  echo "unknown mode $mode" >&2; exit 1
}

probe() {  # call-like probe: ping every 20 ms, prints one RTT (ms) per line
  ip netns exec ll-cli ping -n -i 0.02 -w "$1" 10.0.3.2 2>/dev/null \
    | sed -n 's/.*time=\([0-9.]*\) ms.*/\1/p'
}

give_back() {  # under sudo, hand the run output back to the invoking user
  [[ $EUID -eq 0 && -n ${SUDO_USER:-} && $SUDO_USER != root ]] || return 0
  chown -R "$SUDO_USER": "$1" 2>/dev/null || true
  [[ $2 -eq 1 ]] && { chown "$SUDO_USER": "$3" 2>/dev/null || true; }
  return 0
}

run() {
  need_tools
  local mode=$1 dir out_new=0; dir="$OUT/$(date +%Y%m%d-%H%M%S)-$mode"
  [[ -d $OUT ]] || out_new=1
  mkdir -p "$dir"
  router_mode "$mode" "$dir"
  { echo "mode=$mode DOWN=$DOWN UP=$UP BASE_DELAY=$BASE_DELAY kernel=$(uname -r)"
    tc -n ll-rtr -s qdisc show; tc -n ll-isp qdisc show; } > "$dir/manifest.txt"
  echo "[$mode] idle probe ${IDLE_S}s"; probe "$IDLE_S" > "$dir/idle_rtt.txt"
  echo "[$mode] probe under 4-flow download ${LOAD_S}s"
  ip netns exec ll-cli iperf3 -c 10.0.3.2 -R -P 4 -t "$LOAD_S" -J > "$dir/download.json" &
  local ipf=$!; sleep 1
  probe "$((LOAD_S - 2))" > "$dir/load_rtt.txt"
  wait "$ipf" || true
  tc -n ll-rtr -s qdisc show > "$dir/qdisc_after.txt"
  python3 -I "$here/summarize.py" "$dir"
  if [[ $mode == laglens ]]; then  # leave the namespace clean for the next run
    wait || true
    ( cd "$here/.." && ip netns exec ll-rtr env PYTHONPATH="$PWD" python3 -m laglens \
        --config configs/lab.json --reset >> "$dir/daemon.log" 2>&1 ) || true
    tail -n +"$(( ${DLOG0:-0} + 1 ))" "$here/../results/live/decisions.jsonl" \
      > "$dir/decisions.jsonl" 2>/dev/null \
      || echo "note: no decision log found to copy" >&2
  fi
  give_back "$dir" "$out_new" "$OUT"
}

case ${1:-} in
  up) up ;;
  run) run "${2:?mode none|cake|laglens}" ;;
  step) isp_line "${2:?rate}" "$UP"; DOWN=$2; echo "ISP download rate now $2" ;;
  down) for n in "${NS[@]}"; do ip netns del "ll-$n" 2>/dev/null || true; done; echo "removed" ;;
  *) sed -n '2,25p' "$0"; exit 1 ;;
esac
