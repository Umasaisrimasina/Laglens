#!/usr/bin/env bash
# bulk: long download, 2 streams (iperf3 -R -P 2). Port 5201 (fixed) or random.
# Usage: bulk.sh SECONDS [fixed|random]
here=$(cd "$(dirname "$0")" && pwd); source "$here/_common.sh"
parse_args "$@"; need iperf3
if [[ $PORTMODE == random ]]; then PORT=$(random_port); else PORT=5201; fi
start_bg iperf3 -s -p "$PORT"
exec $NS_CLI iperf3 -c "$SRV_IP" -p "$PORT" -R -P 2 -t "$DUR"
