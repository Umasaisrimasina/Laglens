#!/usr/bin/env bash
# Turn the Ubuntu VM into the Topology A gateway (docs/01 section 5).
#   up   : LAN IP, IPv4/IPv6 forwarding, NAT on the WAN, dnsmasq DHCP on the LAN,
#          and a firewall rule allowing the dashboard port from the LAN iface only.
#   down : remove exactly what `up` added.
# Usage (root): LAN_IF=eno1 WAN_IF=usb0 deploy/pc_gateway_setup.sh [up|down]
# Env: LAN_IF WAN_IF (required for up) LAN_ADDR=192.168.29.2/24 DHCP_START=192.168.29.100
#      DHCP_END=192.168.29.200 DASH_PORT=8080
# Own tables only: `ip laglens_nat` and `inet laglens_ui`. No other nft rule is touched,
# and `inet laglens` (the enforcer's table) is left to the daemon and reset.sh.
set -euo pipefail

mode=${1:-up}
LAN_ADDR=${LAN_ADDR:-192.168.29.2/24}
DHCP_START=${DHCP_START:-192.168.29.100}
DHCP_END=${DHCP_END:-192.168.29.200}
DASH_PORT=${DASH_PORT:-8080}
SYSCTL_FILE=/etc/sysctl.d/90-laglens.conf
DNSMASQ_FILE=/etc/dnsmasq.d/laglens.conf

[[ $EUID -eq 0 ]] || { echo "must run as root" >&2; exit 1; }
valid_if() { [[ $1 =~ ^[A-Za-z0-9_.:-]{1,15}$ ]]; }

down() {
  nft delete table ip laglens_nat 2>/dev/null || true
  nft delete table inet laglens_ui 2>/dev/null || true
  rm -f "$SYSCTL_FILE" "$DNSMASQ_FILE"
  systemctl restart dnsmasq 2>/dev/null || true
  echo "gateway setup removed (forwarding/accounting sysctls stay until reboot; LAN address kept)"
}

if [[ $mode == "down" ]]; then down; exit 0; fi
[[ $mode == "up" ]] || { echo "usage: $0 [up|down]" >&2; exit 2; }

: "${LAN_IF:?set LAN_IF (e.g. eno1)}"
: "${WAN_IF:?set WAN_IF (e.g. usb0)}"
if ! valid_if "$LAN_IF" || ! valid_if "$WAN_IF"; then echo "invalid interface name" >&2; exit 2; fi
[[ $DASH_PORT =~ ^[0-9]{1,5}$ ]] || { echo "invalid DASH_PORT" >&2; exit 2; }
[[ $LAN_ADDR =~ ^[0-9.]+/[0-9]+$ ]] || { echo "invalid LAN_ADDR" >&2; exit 2; }
gw=${LAN_ADDR%/*}

# 1. LAN address (idempotent)
ip link set "$LAN_IF" up
ip addr replace "$LAN_ADDR" dev "$LAN_IF"

# 2. Forwarding and conntrack accounting, now and across reboots
cat >"$SYSCTL_FILE" <<SYS
net.ipv4.ip_forward=1
net.ipv6.conf.all.forwarding=1
net.netfilter.nf_conntrack_acct=1
SYS
sysctl -qw net.ipv4.ip_forward=1 net.ipv6.conf.all.forwarding=1 net.netfilter.nf_conntrack_acct=1

# 3. NAT and dashboard firewall: our own tables, replaced atomically
nft delete table ip laglens_nat 2>/dev/null || true
nft delete table inet laglens_ui 2>/dev/null || true
nft -f - <<NFT
table ip laglens_nat {
  chain postrouting {
    type nat hook postrouting priority srcnat; policy accept;
    oifname "$WAN_IF" masquerade
  }
}
table inet laglens_ui {
  chain input {
    type filter hook input priority filter; policy accept;
    iifname != "$LAN_IF" iifname != "lo" tcp dport $DASH_PORT drop
  }
}
NFT

# 4. DHCP and DNS on the LAN only
mkdir -p /etc/dnsmasq.d
cat >"$DNSMASQ_FILE" <<DNS
interface=$LAN_IF
bind-interfaces
dhcp-range=$DHCP_START,$DHCP_END,12h
dhcp-option=option:router,$gw
dhcp-option=option:dns-server,$gw
DNS
systemctl restart dnsmasq

echo "gateway up: LAN $LAN_IF=$LAN_ADDR WAN $WAN_IF; dashboard port $DASH_PORT reachable from $LAN_IF only"
echo "next: deploy/vm_gate.sh, then a client traceroute 1.1.1.1 shows $gw as hop 1"
