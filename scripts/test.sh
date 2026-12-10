#!/usr/bin/env bash
# Run all unit tests from the repo root. Uses pytest if installed, else unittest.
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONPATH="$PWD${PYTHONPATH:+:$PYTHONPATH}"
if python3 -c "import pytest" 2>/dev/null; then
  exec python3 -m pytest tests -q "$@"
fi
exec python3 -m unittest discover -s tests -q "$@"
