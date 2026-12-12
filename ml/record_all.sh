#!/usr/bin/env bash
# Record the classifier training set in the EMULATED lab (testbed must be up; run as root).
#   sudo bash ml/record_all.sh            # 6 sessions x 5 classes, 3 min each (about 1.6 h)
# voice and game: sessions 01-03 use the fixed port, 04-06 a random port; other classes use fixed.
# Rows append to ml/data/flows.csv. Log: /tmp/record_all.log. Stops on the first failure.
# Needs the laglens daemon running in ll-rtr (its nft table makes conntrack see the flows).
# Env: SESSIONS=6 MINUTES=3 GEN_SECS=200 CLASSES="voice game video bulk best_effort"
set -uo pipefail
cd "$(dirname "$0")/.."
SESSIONS=${SESSIONS:-6}; MINUTES=${MINUTES:-3}; GEN_SECS=${GEN_SECS:-200}
CLASSES=${CLASSES:-voice game video bulk best_effort}
LOG=${LOG:-/tmp/record_all.log}
say() { echo "$(date +%T) $*" | tee -a "$LOG"; }

# Generators that `exec` their client skip their EXIT trap, so servers started in the lab
# namespaces can outlive the session. Kill only processes that appeared there during this session.
ns_pids() { ip netns pids ll-srv ll-cli 2>/dev/null | sort -u; }
reap_new() {  # $1 = file with the pids present before the session
  local p
  for p in $(ns_pids | comm -13 "$1" -); do kill "$p" 2>/dev/null || true; done
}
leftovers() { pgrep -af 'ml/generators/' || true; }
rows() { [[ -f ml/data/flows.csv ]] && echo $(( $(wc -l < ml/data/flows.csv) - 1 )) || echo 0; }

for c in $CLASSES; do
  for i in $(seq 1 "$SESSIONS"); do
    n=$(printf '%02d' "$i"); mode=fixed
    if [[ $c == voice || $c == game ]] && (( i > SESSIONS / 2 )); then mode=random; fi
    say "START $c-$n mode=$mode"
    before=$(mktemp); ns_pids > "$before"; rows0=$(rows)
    ml/generators/$c.sh "$GEN_SECS" "$mode" >>"$LOG" 2>&1 &
    gen=$!
    sleep 3
    if ! ip netns exec ll-rtr env PYTHONPATH="$PWD" python3 -m ml.record_flows \
         --config configs/lab.json --label "$c" --session "$c-$n" --minutes "$MINUTES" >>"$LOG" 2>&1; then
      say "FAILED record_flows for $c-$n"; kill "$gen" 2>/dev/null; exit 1
    fi
    wait "$gen"; rc=$?
    say "generator $c-$n exit=$rc"
    sleep 1
    reap_new "$before"; rm -f "$before"; sleep 1
    new=$(( $(rows) - rows0 ))
    if (( new <= 0 )); then say "FAILED $c-$n wrote 0 rows (is the laglens daemon running in ll-rtr? conntrack needs its nft table)"; exit 1; fi
    left=$(leftovers)
    if [[ -n $left ]]; then say "LEFTOVER processes after $c-$n:"; say "$left"; exit 1; fi
    say "DONE $c-$n rows=$new rows_total=$(rows)"
  done
done
say "ALL DONE"
