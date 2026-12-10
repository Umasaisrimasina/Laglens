#!/usr/bin/env bash
# Remove every LagLens kernel object and nothing else. Mirrors
# laglens.net.commands.reset(): nft table `inet laglens`, PATH rule (fwmark
# 0x200/0x200 -> table 200), per-WAN CAKE root + ingress qdisc and the IFB device,
# and Wi-Fi airtime weights back to default.
#
# Usage (root): deploy/reset.sh [config.json]      (default: configs/home_pc.local.json)
#               deploy/reset.sh --all [config.json] also undo pc_gateway_setup.sh
# Env: WANS="usb0 enx1" (overrides the config), IFB_<n> not needed: ifb = config ifb or ifb-<wan>.
set -uo pipefail

here=$(cd "$(dirname "$0")" && pwd)
all=0
if [[ ${1:-} == "--all" ]]; then all=1; shift; fi
cfg=${1:-$here/../configs/home_pc.local.json}

if [[ $EUID -ne 0 ]]; then echo "reset.sh must run as root" >&2; exit 1; fi

# Each step tolerates "object absent": reset must be idempotent.
quiet() { "$@" >/dev/null 2>&1 || true; }
valid_if() { [[ $1 =~ ^[A-Za-z0-9_.:-]{1,15}$ ]]; }

wans=()   # entries "wan:ifb"
wifi_if=""; wifi_default=256; macs=()
if [[ -n ${WANS:-} ]]; then
  for w in $WANS; do wans+=("$w:ifb-$w"); done
elif [[ -f $cfg ]] && command -v jq >/dev/null 2>&1; then
  while IFS=$'\t' read -r w i; do wans+=("$w:$i"); done < <(
    jq -r '.wans[] | [.iface, (if (.ifb // "") == "" then "ifb-" + .iface else .ifb end)] | @tsv' "$cfg")
  wifi_if=$(jq -r '.wifi.iface // ""' "$cfg")
  wifi_default=$(jq -r '.wifi.default_weight // 256' "$cfg")
  mapfile -t macs < <(jq -r '.devices[] | select((.mac // "") != "") | .mac' "$cfg")
else
  echo "no WANS env and no usable config/jq: only nft and PATH state will be removed" >&2
fi

echo "== LagLens reset =="
quiet nft delete table inet laglens
quiet ip rule del fwmark 0x200/0x200 lookup 200
quiet ip route flush table 200

for pair in "${wans[@]}"; do
  w=${pair%%:*}; ifb=${pair#*:}
  if ! valid_if "$w" || ! valid_if "$ifb"; then echo "skip invalid iface name: $pair" >&2; continue; fi
  quiet tc qdisc del dev "$w" root
  quiet tc qdisc del dev "$w" ingress
  quiet ip link del "$ifb"
  echo "cleared $w and $ifb"
done

if [[ -n $wifi_if ]] && valid_if "$wifi_if"; then
  for m in "${macs[@]}"; do
    [[ $m =~ ^([0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}$ ]] || continue
    quiet iw dev "$wifi_if" station set "$m" airtime_weight "$wifi_default"
  done
fi

if [[ $all -eq 1 ]]; then
  quiet "$here/pc_gateway_setup.sh" down
fi

# Verify: nothing of ours remains.
rc=0
if nft list table inet laglens >/dev/null 2>&1; then echo "FAIL nft table inet laglens still present" >&2; rc=1; fi
for pair in "${wans[@]}"; do
  w=${pair%%:*}
  if tc qdisc show dev "$w" 2>/dev/null | grep -q cake; then echo "FAIL cake still on $w" >&2; rc=1; fi
done
[[ $rc -eq 0 ]] && echo "clean"
exit $rc
