# Shared helpers for the class traffic generators (sourced, not run).
# EMULATED lab: client in netns ll-cli, server in ll-srv (lab/testbed.sh up). Run as root.
# Override NS_CLI / NS_SRV (e.g. NS_CLI="" NS_SRV="") to run without namespaces.
set -euo pipefail
SRV_IP=${SRV_IP:-10.0.3.2}
NS_CLI=${NS_CLI-ip netns exec ll-cli}
NS_SRV=${NS_SRV-ip netns exec ll-srv}
_PIDS=()

usage() { echo "usage: $0 SECONDS [fixed|random]  (port mode; default fixed)" >&2; exit 2; }

parse_args() {
  DUR=${1:-}; PORTMODE=${2:-fixed}
  [[ $DUR =~ ^[0-9]+$ && $DUR -gt 0 ]] || usage
  [[ $PORTMODE == fixed || $PORTMODE == random ]] || usage
}

# A random unprivileged port, outside the RTC ranges the rule classifier knows.
random_port() {
  local p
  while :; do
    p=$(( 20000 + RANDOM % 25000 ))
    (( p >= 50000 )) || break
  done
  echo "$p"
}

need() { command -v "$1" >/dev/null 2>&1 || { echo "missing tool: $1" >&2; exit 1; }; }

# Start a background server in the server namespace; killed on exit.
start_bg() { $NS_SRV "$@" >/dev/null 2>&1 & _PIDS+=($!); sleep 1; }
cleanup() { for p in "${_PIDS[@]:-}"; do [[ -n $p ]] && kill "$p" 2>/dev/null || true; done; }
trap cleanup EXIT
