#!/usr/bin/env bash
# Call role: a call-like probe (UDP/ICMP every 20 ms). One RTT in ms per line -> OUTDIR/call_rtt.txt.
# Uses irtt if USE_IRTT=1 and it is installed (JSON -> call_irtt.json), else ping.
# Ping at 20 ms needs root on Linux/macOS; without root it falls back to 200 ms and says so.
set -euo pipefail
usage() { echo "usage: $0 SERVER SECONDS [OUTDIR]  (SERVER = gateway-side test server IP or name)" >&2; exit 2; }
[[ $# -ge 2 ]] || usage
SERVER=$1; SECS=$2; OUT=${3:-out}
[[ $SERVER =~ ^[A-Za-z0-9._:-]+$ ]] || usage
[[ $SECS =~ ^[0-9]+$ && $SECS -gt 0 && $SECS -le 600 ]] || { echo "SECONDS must be 1-600" >&2; exit 2; }
need() { command -v "$1" >/dev/null 2>&1 || { echo "missing tool: $1 (see clients/README.md)" >&2; exit 1; }; }
mkdir -p "$OUT"
for f in call_rtt.txt call_irtt.json; do
  [[ ! -e "$OUT/$f" ]] || { echo "$OUT/$f exists: use a new OUTDIR (a run is never overwritten)" >&2; exit 2; }
done
if [[ ${USE_IRTT:-0} == 1 ]] && command -v irtt >/dev/null 2>&1; then
  irtt client -i 20ms -l 160 -d "${SECS}s" -o "$OUT/call_irtt.json" "$SERVER"
  echo "irtt result: $OUT/call_irtt.json"; exit 0
fi
need ping
interval=0.02
if [[ $EUID -ne 0 ]]; then interval=0.2; echo "note: not root, probing every 200 ms instead of 20 ms" >&2; fi
case $(uname -s) in
  Darwin) ping -n -i "$interval" -t "$SECS" "$SERVER" ;;
  *)      ping -n -i "$interval" -w "$SECS" "$SERVER" ;;
esac | sed -n 's/.*time[=<]\([0-9.]*\) *ms.*/\1/p' > "$OUT/call_rtt.txt"
echo "probe samples: $(wc -l < "$OUT/call_rtt.txt") -> $OUT/call_rtt.txt"
