#!/usr/bin/env bash
# voice: 20 ms / 160 B UDP both ways (irtt), docs/04 section 5. Fixed port is inside the RTC range.
# Usage: voice.sh SECONDS [fixed|random]
here=$(cd "$(dirname "$0")" && pwd); source "$here/_common.sh"
parse_args "$@"; need irtt
if [[ $PORTMODE == random ]]; then PORT=$(random_port); else PORT=3478; fi
start_bg irtt server -b ":$PORT"
exec $NS_CLI irtt client -i 20ms -l 160 -d "${DUR}s" -q "$SRV_IP:$PORT"
