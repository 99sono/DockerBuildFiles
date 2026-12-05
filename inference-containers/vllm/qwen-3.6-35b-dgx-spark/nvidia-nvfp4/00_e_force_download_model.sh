#!/bin/bash
# Fixed: wrong lib.sh depth (was ../../../, now ../../../../).
source ../../../../commonScripts/lib.sh
set -euo pipefail
MODEL_ID="nvidia/Qwen3.6-35B-A3B-NVFP4"
echo "📥 Pre-downloading model: $MODEL_ID to global cache"
mkdir -p "$HOME/.cache/huggingface"
export HF_XET_HIGH_PERFORMANCE=1
hf_download_with_check "$(shared_env_name)" "$MODEL_ID" "" "true"
echo ""
echo "✅ Download complete! Weights stored in $HOME/.cache/huggingface"
