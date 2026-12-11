#!/usr/bin/env bash
# Download role: bulk download from the server (iperf3 -R). Optional RATE caps the bitrate
# (use it on mobile data: docs/12 3b), e.g. RATE=20M. Output: OUTDIR/download.json
set -euo pipefail
usage() { echo "usage: $0 SERVER SECONDS [OUTDIR]  (SERVER = gateway-side test server IP or name)" >&2; exit 2; }
[[ $# -ge 2 ]] || usage
SERVER=$1; SECS=$2; OUT=${3:-out}
[[ $SERVER =~ ^[A-Za-z0-9._:-]+$ ]] || usage
[[ $SECS =~ ^[0-9]+$ && $SECS -gt 0 && $SECS -le 600 ]] || { echo "SECONDS must be 1-600" >&2; exit 2; }
need() { command -v "$1" >/dev/null 2>&1 || { echo "missing tool: $1 (see clients/README.md)" >&2; exit 1; }; }
mkdir -p "$OUT"
for f in download.json; do
  [[ ! -e "$OUT/$f" ]] || { echo "$OUT/$f exists: use a new OUTDIR (a run is never overwritten)" >&2; exit 2; }
done
need iperf3
args=(-c "$SERVER" -R -t "$SECS" -J)
[[ -n ${RATE:-} ]] && { [[ $RATE =~ ^[0-9]+[KMG]?$ ]] || { echo "bad RATE" >&2; exit 2; }; args+=(-b "$RATE"); }
iperf3 "${args[@]}" > "$OUT/download.json"
echo "done: $OUT/download.json"
