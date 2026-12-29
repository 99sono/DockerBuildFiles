#!/bin/bash
# Force re-download of both repos (corrupt/update recovery) via shared env.
source ../../../commonScripts/lib.sh
set -euo pipefail
load_env

ENV_NAME="$(shared_env_name)"
TARGET_ID="${INFERENCE_MODEL_REPO:-meta-models/Muse-Glimmer-1.5-30B-NVFP4}"
ASSISTANT_ID="${TARGET_ID}-assistant"

echo "📥 Force re-downloading $TARGET_ID and $ASSISTANT_ID into the shared HF cache"
mkdir -p "$HOME/.cache/huggingface"
export HF_XET_HIGH_PERFORMANCE=1

hf_download_with_check "$ENV_NAME" "$TARGET_ID" "" "true"
hf_download_with_check "$ENV_NAME" "$ASSISTANT_ID" "" "true"

echo ""
echo "✅ Force download complete! Weights stored in $HOME/.cache/huggingface"
