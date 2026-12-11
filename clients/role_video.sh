#!/usr/bin/env bash
# Video role: DASH-like chunks. Downloads CHUNK (default 4M) every 4 s for SECONDS.
# Output: OUTDIR/video_chunks.log (one line per chunk: epoch seconds, exit code)
set -euo pipefail
usage() { echo "usage: $0 SERVER SECONDS [OUTDIR]  (SERVER = gateway-side test server IP or name)" >&2; exit 2; }
[[ $# -ge 2 ]] || usage
SERVER=$1; SECS=$2; OUT=${3:-out}
[[ $SERVER =~ ^[A-Za-z0-9._:-]+$ ]] || usage
[[ $SECS =~ ^[0-9]+$ && $SECS -gt 0 && $SECS -le 600 ]] || { echo "SECONDS must be 1-600" >&2; exit 2; }
need() { command -v "$1" >/dev/null 2>&1 || { echo "missing tool: $1 (see clients/README.md)" >&2; exit 1; }; }
mkdir -p "$OUT"
for f in video_chunks.log; do
  [[ ! -e "$OUT/$f" ]] || { echo "$OUT/$f exists: use a new OUTDIR (a run is never overwritten)" >&2; exit 2; }
done
need iperf3
CHUNK=${CHUNK:-4M}
[[ $CHUNK =~ ^[0-9]+[KMG]?$ ]] || { echo "bad CHUNK" >&2; exit 2; }
end=$(( $(date +%s) + SECS )); : > "$OUT/video_chunks.log"
while (( $(date +%s) < end )); do
  start=$(date +%s); rc=0
  iperf3 -c "$SERVER" -R -n "$CHUNK" -J > "$OUT/video_chunk_last.json" || rc=$?
  echo "$start $rc" >> "$OUT/video_chunks.log"
  wait_s=$(( 4 - ($(date +%s) - start) )); (( wait_s > 0 )) && sleep "$wait_s"
done
echo "done: $OUT/video_chunks.log"
