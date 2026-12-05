#!/bin/bash
# ============================================================================
# 00_b_pre_download_model.sh
# ============================================================================
# Downloads the NVFP4 model weights to the local Hugging Face cache:
#   ~/.cache/huggingface/hub/
#
# Uses the shared host-side conda env (env_models) for the `hf` CLI.
# Usage:
#   bash 00_b_pre_download_model.sh
# Overriding model ID:
#   MODEL_ID="nvidia/Qwen3.8-Flash-Next-NVFP4" bash 00_b_pre_download_model.sh
# ============================================================================
set -euo pipefail
source ../../../../commonScripts/lib.sh

ENV_NAME="$(shared_env_name)"
if ! conda_env_exists "$ENV_NAME"; then
    echo "❌ Conda env '$ENV_NAME' not found. Run 00_b_create_conda_env.sh and 00_c_install_packages.sh first." >&2
    exit 1
fi

MODEL_ID="${MODEL_ID:-Mia-AiLab/Qwen3.8-Flash-Next-NVFP4}"
HF_CACHE_DIR="${HF_HOME:-$HOME/.cache/huggingface}"
HUB_PATH="$HF_CACHE_DIR/hub"

echo "=== Downloading Model: $MODEL_ID ==="
echo "Target cache: $HUB_PATH"
echo "Using conda env: $ENV_NAME"
mkdir -p "$HUB_PATH"

HF_HOME="$HF_CACHE_DIR" conda run --no-capture-output -n "$ENV_NAME" hf download "$MODEL_ID" --cache-dir "$HUB_PATH"

ORG="${MODEL_ID%%/*}"
NAME="${MODEL_ID##*/}"
MODEL_PATH="$HUB_PATH/models--${ORG}--${NAME}"

if [ -d "$MODEL_PATH" ]; then
    SIZE=$(du -sh "$MODEL_PATH" 2>/dev/null | cut -f1)
    echo "✅ Download complete: $MODEL_PATH ($SIZE)"
else
    echo "❌ Download completed but directory $MODEL_PATH was not found."
    exit 1
fi
