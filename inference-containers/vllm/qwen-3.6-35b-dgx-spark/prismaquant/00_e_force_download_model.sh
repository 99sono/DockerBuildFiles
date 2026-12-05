#!/bin/bash
# Fixed: wrong lib.sh depth (was ../../../, now ../../../../).
source ../../../../commonScripts/lib.sh
set -euo pipefail
MODEL_ID="rdtand/Qwen3.6-35B-A3B-PrismaQuant-4.75bit"
echo "📥 Preparing to force-download model: $MODEL_ID to global cache"
mkdir -p "$HOME/.cache/huggingface"
hf_download_with_check "$(shared_env_name)" "$MODEL_ID" "" "true"
echo ""
echo "✅ Download complete! Weights are stored in $HOME/.cache/huggingface"
