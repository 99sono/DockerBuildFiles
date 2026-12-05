#!/bin/bash
# Pre-download PrismaQuant 4.75-bit weights (was mis-named 00_b; content fixed).
source ../../../../commonScripts/lib.sh
set -euo pipefail
MODEL_ID="rdtand/Qwen3.6-35B-A3B-PrismaQuant-4.75bit"
echo "📥 Preparing to pre-download model: $MODEL_ID to global cache"
mkdir -p "$HOME/.cache/huggingface"
hf_download_with_check "$(shared_env_name)" "$MODEL_ID" ""
echo ""
echo "✅ Download complete! Weights are stored in $HOME/.cache/huggingface"
