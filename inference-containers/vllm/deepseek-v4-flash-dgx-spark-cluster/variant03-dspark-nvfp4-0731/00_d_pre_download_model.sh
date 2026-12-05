#!/bin/bash
# Variant03 — pre-download DeepSeek-V4-Flash-0731 (official) to global HF cache. Model ID overridable via $MODEL_ID. Env: shared env (was testVllmDeepSeek).
source ../../../../commonScripts/lib.sh
set -euo pipefail
MODEL_ID="${MODEL_ID:-deepseek-ai/DeepSeek-V4-Flash-0731}"
CACHE_DIR="${HF_HOME:-$HOME/.cache/huggingface}"
ENV_NAME="$(shared_env_name)"
echo "Model:        $MODEL_ID"
echo "Target cache: $CACHE_DIR"
echo "Conda env:    $ENV_NAME"
echo ""
if ! conda_env_exists "$ENV_NAME"; then
  echo "ERROR: conda env '$ENV_NAME' not found." >&2
  exit 1
fi
mkdir -p "$CACHE_DIR"
echo "Starting download (resumable)..."
hf_download_with_check "$ENV_NAME" "$MODEL_ID" ""
echo ""
echo "Done. Verify with:"
echo "  ls $CACHE_DIR/hub/models--deepseek-ai--DeepSeek-V4-Flash-0731"
echo "  du -sh $CACHE_DIR/hub/models--deepseek-ai--DeepSeek-V4-Flash-0731"
