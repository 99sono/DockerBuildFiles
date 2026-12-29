#!/bin/bash
source ../../../commonScripts/lib.sh
set -euo pipefail
load_env

# Start spark.cu (bare-metal, NOT Docker) against the HF-cache snapshot
# for INFERENCE_MODEL_REPO. One model at a time on GB10: start.sh refuses
# to start unless >=85 GiB MemAvailable (stop the vLLM container first).
RECIPE_DIR="${RECIPE_DIR:-/home/sono99/dev/thirdparty/Mistral5-NemoChonk-Nano-DGX-Spark}"
SPARKCU_HOME="${SPARKCU_HOME:-$HOME/sparkcu}"
MODEL_REPO="${INFERENCE_MODEL_REPO:-mistralai/NemoChonk-Nano-95B-A7B-Preview}"
HF_CACHE="${HF_HOME:-$HOME/.cache/huggingface}"

[ -f "${RECIPE_DIR}/scripts/sparkcu/start.sh" ] || {
  echo "❌ start.sh not found at ${RECIPE_DIR}/scripts/sparkcu/start.sh" >&2
  exit 1
}

# Resolve the newest HF cache snapshot that actually contains params.json
# (repo id mistralai/... -> hub dir models--mistralai--...).
SNAPSHOT_DIR=""
for candidate in "${HF_CACHE}/hub/models--${MODEL_REPO//\//--}"/snapshots/*/; do
  if [ -f "${candidate}params.json" ]; then
    if [ -z "$SNAPSHOT_DIR" ] || [ "${candidate%/}" -nt "$SNAPSHOT_DIR" ]; then
      SNAPSHOT_DIR="${candidate%/}"
    fi
  fi
done

if [ -z "$SNAPSHOT_DIR" ]; then
  echo "❌ No HF cache snapshot with params.json for ${MODEL_REPO} under ${HF_CACHE}/hub" >&2
  echo "   Run ./00_b_download_model.sh first." >&2
  exit 1
fi
[ -f "${SNAPSHOT_DIR}/params.json" ] || {
  echo "❌ params.json missing in resolved snapshot: ${SNAPSHOT_DIR}" >&2
  exit 1
}

echo "🚀 Starting spark.cu: MODEL_DIR=${SNAPSHOT_DIR} (SPARKCU_HOME=${SPARKCU_HOME})"
MODEL_DIR="$SNAPSHOT_DIR" \
  SPARKCU_HOME="$SPARKCU_HOME" \
  HOST="${INFERENCE_HOST:-0.0.0.0}" \
  PORT="${INFERENCE_SERVER_PORT:-8000}" \
  NAME="${INFERENCE_MODEL_ALIAS:-nemochonk-nano}" \
  "${RECIPE_DIR}/scripts/sparkcu/start.sh"
