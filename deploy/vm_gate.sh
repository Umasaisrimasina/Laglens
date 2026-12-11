#!/usr/bin/env bash
# VM network verification gate G1-G7 (docs/01 section 1). Prints PASS/FAIL per check
# and exits nonzero if any check fails.
# Usage (root): LAN_IF=eno1 WAN_IF=usb0 [CLIENT_NET=192.168.29.] deploy/vm_gate.sh
# G5 needs a LAN client: run `traceroute 1.1.1.1` on it first (or during the wait);
# the VM must show forwarded flows from the client. G6 needs a client iperf3 (or any
# bulk transfer) running during the G6_WAIT window (default 20 s).
# The gate removes the qdiscs and the IFB it creates before exiting.
# Optional: GATE_OUT=results/<date>/vm_gate.txt (or the first argument) also writes the
# per-check lines plus a final "gate: PASS" or "gate: FAIL" line there; scenarios/runner.py
# needs that file with a PASS line before it accepts REAL HOME runs (D14). Default: stdout only.
set -uo pipefail

here=$(cd "$(dirname "$0")" && pwd)
GATE_OUT=${1:-${GATE_OUT:-}}
LOG=""
: "${LAN_IF:?set LAN_IF}"; : "${WAN_IF:?set WAN_IF}"
CLIENT_NET=${CLIENT_NET:-192.168.29.}
G6_WAIT=${G6_WAIT:-20}
GATE_IFB=ifbgate0
[[ $EUID -eq 0 ]] || { echo "vm_gate.sh must run as root" >&2; exit 1; }
for i in "$LAN_IF" "$WAN_IF"; do
  [[ $i =~ ^[A-Za-z0-9_.:-]{1,15}$ ]] || { echo "invalid iface $i" >&2; exit 2; }
done
[[ $CLIENT_NET =~ ^[0-9a-fA-F.:]+$ ]] || { echo "invalid CLIENT_NET" >&2; exit 2; }
[[ $G6_WAIT =~ ^[0-9]+$ ]] || { echo "invalid G6_WAIT" >&2; exit 2; }

fails=0
pass() { echo "PASS $1: $2"; LOG+="PASS $1: $2"$'\n'; }
fail() { echo "FAIL $1: $2"; LOG+="FAIL $1: $2"$'\n'; fails=$((fails + 1)); }
write_gate() {  # $1 = PASS|FAIL
  [[ -n $GATE_OUT ]] || return 0
  mkdir -p "$(dirname "$GATE_OUT")" \
    && printf '# vm_gate.sh %s on %s commit %s\n%sgate: %s\n' "$(date -Iseconds)" "$(uname -n)" \
         "$(git -C "$here/.." rev-parse HEAD 2>/dev/null || echo unknown)" "$LOG" "$1" >> "$GATE_OUT" \
    && echo "gate result written to $GATE_OUT"
}
check() { local id=$1 msg=$2; shift 2; if "$@" >/dev/null 2>&1; then pass "$id" "$msg"; else fail "$id" "$msg"; fi; }

cleanup() {
  tc qdisc del dev "$LAN_IF" root >/dev/null 2>&1 || true
  tc qdisc del dev "$WAN_IF" root >/dev/null 2>&1 || true
  tc qdisc del dev "$WAN_IF" ingress >/dev/null 2>&1 || true
  ip link del "$GATE_IFB" >/dev/null 2>&1 || true
}
trap cleanup EXIT

# G1: both NICs present
check G1 "ip -br link shows $LAN_IF and $WAN_IF" \
  bash -c 'ip -br link show "$1" && ip -br link show "$2"' _ "$LAN_IF" "$WAN_IF"

# G2: WAN has an address and reaches the internet through itself
if ip -4 -br addr show dev "$WAN_IF" | grep -qE '([0-9]+\.){3}[0-9]+' \
   && curl -s --max-time 10 --interface "$WAN_IF" https://1.1.1.1 >/dev/null; then
  pass G2 "$WAN_IF has DHCP address and curl --interface works"
else
  fail G2 "$WAN_IF missing address or curl --interface failed"
fi

# G3: forwarding on
sysctl -qw net.ipv4.ip_forward=1 net.ipv6.conf.all.forwarding=1 >/dev/null 2>&1
if [[ $(sysctl -n net.ipv4.ip_forward) == 1 && $(sysctl -n net.ipv6.conf.all.forwarding) == 1 ]]; then
  pass G3 "ip_forward=1 and ipv6 forwarding=1"
else
  fail G3 "forwarding not enabled"
fi

# G4: CAKE on the LAN NIC, IFB ingress redirect on the WAN NIC, offloads off
g4=0
tc qdisc replace dev "$LAN_IF" root cake bandwidth 20mbit >/dev/null 2>&1 || g4=1
ip link add "$GATE_IFB" type ifb >/dev/null 2>&1 && ip link set "$GATE_IFB" up >/dev/null 2>&1 || g4=1
tc qdisc replace dev "$GATE_IFB" root cake bandwidth 20mbit >/dev/null 2>&1 || g4=1
tc qdisc del dev "$WAN_IF" ingress >/dev/null 2>&1 || true
tc qdisc add dev "$WAN_IF" handle ffff: ingress >/dev/null 2>&1 || g4=1
tc filter add dev "$WAN_IF" parent ffff: protocol all prio 10 matchall \
  action mirred egress redirect dev "$GATE_IFB" >/dev/null 2>&1 || g4=1
tc -s qdisc show dev "$LAN_IF" 2>/dev/null | grep -q cake || g4=1
ethtool -K "$LAN_IF" gro off gso off tso off >/dev/null 2>&1 || g4=1
ethtool -K "$WAN_IF" gro off gso off tso off >/dev/null 2>&1 || g4=1
if [[ $g4 -eq 0 ]]; then pass G4 "cake, IFB ingress redirect and ethtool offload off succeeded"
else fail G4 "a tc or ethtool command failed (check sch_cake, ifb, act_mirred modules)"; fi
tc qdisc del dev "$LAN_IF" root >/dev/null 2>&1 || true
tc qdisc del dev "$WAN_IF" ingress >/dev/null 2>&1 || true
ip link del "$GATE_IFB" >/dev/null 2>&1 || true

# G5: client traffic traverses the VM (forwarded flow from the LAN client net)
if command -v conntrack >/dev/null 2>&1 \
   && conntrack -L 2>/dev/null | grep -qE "src=${CLIENT_NET//./\\.}[0-9]+ dst=([0-9]+\.){3}[0-9]+"; then
  pass G5 "conntrack shows forwarded flows from ${CLIENT_NET}x (also confirm traceroute hop 1 on the client)"
else
  fail G5 "no forwarded client flow seen; run traceroute 1.1.1.1 on a LAN client, hop 1 must be the VM"
fi

# G6: CAKE at 5 Mbit on the WAN NIC caps a client transfer and counters rise
sent() { tc -s qdisc show dev "$WAN_IF" 2>/dev/null | awk '/Sent/ {print $2; exit}'; }
if tc qdisc replace dev "$WAN_IF" root cake bandwidth 5mbit >/dev/null 2>&1; then
  b0=$(sent); echo "G6: start a client iperf3/bulk transfer now; measuring ${G6_WAIT}s"
  sleep "$G6_WAIT"; b1=$(sent)
  if [[ -n $b0 && -n $b1 ]]; then
    mbit=$(awk -v a="$b0" -v b="$b1" -v s="$G6_WAIT" 'BEGIN {printf "%.2f", (b - a) * 8 / s / 1e6}')
    if awk -v m="$mbit" 'BEGIN {exit !(m > 0.5 && m <= 5.5)}'; then
      pass G6 "WAN counters rose, rate $mbit Mbit/s (cap 5)"
    else
      fail G6 "rate $mbit Mbit/s not within (0.5, 5.5]: no traffic or shaping not biting"
    fi
  else
    fail G6 "could not read tc counters on $WAN_IF"
  fi
else
  fail G6 "could not install cake 5mbit on $WAN_IF"
fi
tc qdisc del dev "$WAN_IF" root >/dev/null 2>&1 || true

# G7: reset removes all LagLens state and the WAN still works
if "$here/reset.sh" >/dev/null 2>&1 \
   && ! nft list table inet laglens >/dev/null 2>&1 \
   && ! tc qdisc show dev "$WAN_IF" 2>/dev/null | grep -q cake \
   && curl -s --max-time 10 --interface "$WAN_IF" https://1.1.1.1 >/dev/null; then
  pass G7 "reset.sh clean and internet still reachable"
else
  fail G7 "reset.sh failed, state left behind, or internet lost"
fi

echo "---"
if [[ $fails -eq 0 ]]; then echo "GATE PASS (G1-G7)"; write_gate PASS; exit 0; fi
write_gate FAIL
echo "GATE FAIL ($fails check(s) failed): do not claim REAL HOME shaping; see docs/01 section 1"
exit 1
