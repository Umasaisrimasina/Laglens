#!/usr/bin/env bash
# video: DASH-like bursts, loop "iperf3 -R -n 3M" then sleep 2-4 s. Port 443 (fixed) or random.
# Usage: video.sh SECONDS [fixed|random]
here=$(cd "$(dirname "$0")" && pwd); source "$here/_common.sh"
parse_args "$@"; need iperf3
if [[ $PORTMODE == random ]]; then PORT=$(random_port); else PORT=443; fi
start_bg iperf3 -s -p "$PORT"
end=$(( SECONDS + DUR ))
while (( SECONDS < end )); do
  $NS_CLI iperf3 -c "$SRV_IP" -p "$PORT" -R -n 3M >/dev/null || true
  sleep $(( 2 + RANDOM % 3 ))
done
