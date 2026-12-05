#!/bin/bash
# Force re-download NVIDIA Gemma 4 model weights to local HuggingFace cache.
source ../../../commonScripts/lib.sh
set -euo pipefail
echo "📥 Preparing to force-download model to cache:"
echo "   - Model: nvidia/Gemma-4-26B-A4B-NVFP4"
echo "   - Cache: $HOME/.cache/huggingface"
echo "🚀 Starting download of model..."
hf_download_with_check "$(shared_env_name)" "nvidia/Gemma-4-26B-A4B-NVFP4" "" "true"
echo ""
echo "✅ Download complete!"
