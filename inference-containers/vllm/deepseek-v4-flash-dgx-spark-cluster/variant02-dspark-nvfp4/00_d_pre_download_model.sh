#!/bin/bash
source ../../../../commonScripts/lib.sh
set -euo pipefail
mkdir -p "$HOME/.cache/huggingface"
echo "Pre-downloading model: deepseek-ai/DeepSeek-V4-Flash-DSpark to global cache"
hf_download_with_check "$(shared_env_name)" "deepseek-ai/DeepSeek-V4-Flash-DSpark" ""
echo ""
echo "Download complete! Weights stored in $HOME/.cache/huggingface"
