#!/usr/bin/env bash
# Game role: small UDP, about 60 packets/s of 100 B in both directions (48 kbit/s each way).
# Output: OUTDIR/game.json (iperf3 UDP, bidirectional; needs iperf3 3.7 or newer)
set -euo pipefail
usage() { echo "usage: $0 SERVER SECONDS [OUTDIR]  (SERVER = gateway-side test server IP or name)" >&2; exit 2; }
[[ $# -ge 2 ]] || usage
SERVER=$1; SECS=$2; OUT=${3:-out}
[[ $SERVER =~ ^[A-Za-z0-9._:-]+$ ]] || usage
[[ $SECS =~ ^[0-9]+$ && $SECS -gt 0 && $SECS -le 600 ]] || { echo "SECONDS must be 1-600" >&2; exit 2; }
need() { command -v "$1" >/dev/null 2>&1 || { echo "missing tool: $1 (see clients/README.md)" >&2; exit 1; }; }
mkdir -p "$OUT"
for f in game.json; do
  [[ ! -e "$OUT/$f" ]] || { echo "$OUT/$f exists: use a new OUTDIR (a run is never overwritten)" >&2; exit 2; }
done
need iperf3
iperf3 -c "$SERVER" -u -b 48k -l 100 -t "$SECS" --bidir -J > "$OUT/game.json"
echo "done: $OUT/game.json"
