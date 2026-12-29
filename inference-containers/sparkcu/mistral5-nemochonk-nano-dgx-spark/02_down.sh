#!/bin/bash
source ../../../commonScripts/lib.sh
set -euo pipefail
load_env

# Stop only the spark.cu server started by 01_up.sh (its own pid).
# Does not touch nginx-proxy-hostmode, open-webui, or any Docker container.
RECIPE_DIR="${RECIPE_DIR:-/home/sono99/dev/thirdparty/Mistral5-NemoChonk-Nano-DGX-Spark}"
SPARKCU_HOME="${SPARKCU_HOME:-$HOME/sparkcu}"

[ -f "${RECIPE_DIR}/scripts/sparkcu/stop.sh" ] || {
  echo "❌ stop.sh not found at ${RECIPE_DIR}/scripts/sparkcu/stop.sh" >&2
  exit 1
}

echo "🛑 Stopping spark.cu (SPARKCU_HOME=${SPARKCU_HOME})"
SPARKCU_HOME="$SPARKCU_HOME" "${RECIPE_DIR}/scripts/sparkcu/stop.sh"
