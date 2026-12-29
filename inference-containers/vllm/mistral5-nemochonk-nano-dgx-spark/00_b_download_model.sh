#!/bin/bash
source ../../../commonScripts/lib.sh
set -euo pipefail
load_env
MODEL_ID="${INFERENCE_MODEL_REPO:-mistralai/NemoChonk-Nano-95B-A7B-Preview}"
CACHE_DIR="$HOME/.cache/huggingface"
echo "📥 Pre-downloading model: $MODEL_ID to global cache"
mkdir -p "$CACHE_DIR"
export HF_XET_HIGH_PERFORMANCE=1
export HF_HUB_ENABLE_HF_TRANSFER=1
hf_download_with_check "$(shared_env_name)" "$MODEL_ID" ""
echo ""
echo "✅ Download complete! Weights stored in $CACHE_DIR"
