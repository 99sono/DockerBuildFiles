#!/bin/bash
source ../../../commonScripts/lib.sh
set -euo pipefail
load_env

# Tail the latest spark.cu server log under ${SPARKCU_HOME}/logs/
# (start.sh writes server_<UTC-timestamp>.log and refreshes the
# server_latest.log symlink). Ctrl-C to detach; server keeps running.
SPARKCU_HOME="${SPARKCU_HOME:-$HOME/sparkcu}"
LOG_DIR="${SPARKCU_HOME}/logs"

if [ -f "${LOG_DIR}/server_latest.log" ]; then
  LOG_FILE="$(readlink -f "${LOG_DIR}/server_latest.log")"
else
  LOG_FILE="$(ls -t "${LOG_DIR}"/server_*.log 2>/dev/null | head -n 1 || true)"
fi

if [ -z "${LOG_FILE:-}" ] || [ ! -f "$LOG_FILE" ]; then
  echo "❌ No spark.cu log found under ${LOG_DIR}/ (is spark.cu running? Run ./01_up.sh first.)" >&2
  exit 1
fi

echo "📜 Tailing ${LOG_FILE} (Ctrl-C to detach)"
tail -f "$LOG_FILE"
