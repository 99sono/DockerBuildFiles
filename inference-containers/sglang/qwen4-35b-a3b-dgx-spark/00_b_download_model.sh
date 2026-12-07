#!/bin/bash
# Pre-download the Qwen4-35B-A3B NVFP4 target (~47 GB) and the DFlash2 drafter
# (~0.8 GB) into $INFERENCE_MODEL_DIR (default ~/qwen4 — the recipe's download
# location), the layout docker-compose.yml mounts read-only. No HF login needed.
# The server runs with HF_HUB_OFFLINE=1, so this MUST run before 01_up.sh.
source ../../../commonScripts/lib.sh
set -euo pipefail
load_env
MODEL_DIR="${INFERENCE_MODEL_DIR:-$HOME/qwen4}"
# Expand a leading ~ that may have come verbatim from .env.
MODEL_DIR="${MODEL_DIR/#\~/$HOME}"
TARGET_ID="RadixArk/Qwen4-35B-A3B-NVFP4"
DRAFT_ID="RadixArk/Qwen4-35B-A3B-Dflash2"
echo "📥 Pre-downloading $TARGET_ID and $DRAFT_ID to $MODEL_DIR"
mkdir -p "$MODEL_DIR/cache-sglang"
export HF_XET_HIGH_PERFORMANCE=1
hf_download_with_check "$(shared_env_name)" "$TARGET_ID" "" "false" "$MODEL_DIR/Qwen4-35B-A3B-NVFP4"
hf_download_with_check "$(shared_env_name)" "$DRAFT_ID" "" "false" "$MODEL_DIR/Qwen4-35B-A3B-Dflash2"
echo ""
echo "✅ Download complete! Weights stored in $MODEL_DIR"
