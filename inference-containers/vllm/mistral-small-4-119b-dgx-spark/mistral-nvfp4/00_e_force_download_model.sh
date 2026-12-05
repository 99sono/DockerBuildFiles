#!/bin/bash
source ../../../../commonScripts/lib.sh
set -euo pipefail
MODEL_ID="mistralai/Mistral-Small-4-119B-2603-NVFP4"
echo "Force re-downloading model: $MODEL_ID to global cache"
mkdir -p "$HOME/.cache/huggingface"
export HF_XET_HIGH_PERFORMANCE=1
hf_download_with_check "$(shared_env_name)" "$MODEL_ID" "" "true"
echo ""
echo "Download complete! Weights stored in $HOME/.cache/huggingface"
