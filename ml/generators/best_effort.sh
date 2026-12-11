#!/usr/bin/env bash
# best_effort: short transfers (iperf3 -n 200K) with random gaps of 1-8 s.
# Usage: best_effort.sh SECONDS [fixed|random]
here=$(cd "$(dirname "$0")" && pwd); source "$here/_common.sh"
parse_args "$@"; need iperf3
if [[ $PORTMODE == random ]]; then PORT=$(random_port); else PORT=5201; fi
start_bg iperf3 -s -p "$PORT"
end=$(( SECONDS + DUR ))
while (( SECONDS < end )); do
  $NS_CLI iperf3 -c "$SRV_IP" -p "$PORT" -n 200K >/dev/null || true
  sleep $(( 1 + RANDOM % 8 ))
done
