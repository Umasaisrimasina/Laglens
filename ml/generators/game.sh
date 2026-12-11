#!/usr/bin/env bash
# game: ~60 pps, 100 B UDP both ways (iperf3 -u --bidir), random port in random mode,
# 27015 in fixed mode (a typical game port outside the RTC ranges).
# Usage: game.sh SECONDS [fixed|random]
here=$(cd "$(dirname "$0")" && pwd); source "$here/_common.sh"
parse_args "$@"; need iperf3
if [[ $PORTMODE == random ]]; then PORT=$(random_port); else PORT=27015; fi
start_bg iperf3 -s -p "$PORT"
exec $NS_CLI iperf3 -c "$SRV_IP" -p "$PORT" -u -b 50K -l 100 --bidir -t "$DUR"
