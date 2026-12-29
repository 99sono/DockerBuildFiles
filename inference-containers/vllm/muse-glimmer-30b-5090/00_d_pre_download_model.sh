#!/bin/bash
# Pre-download Muse Glimmer 1.5 30B NVFP4 (~17.4 GB) + its DFlash2 assistant
# drafter (~1.9 GB) into the SHARED HuggingFace cache (~/.cache/huggingface).
# docker-compose.yml resolves both repos by id from that cache — no local
# copies, no runtime downloads.
#
# ⚠️ Run this from WSL2 (not the dev container): it needs the shared conda
# env (env_models) with the `hf` CLI, and the weights must land in the WSL2
# user's ~/.cache/huggingface — which is what the compose file mounts.
# If env_models doesn't exist on this machine yet: ./00_b_create_conda_env.sh
# Resumable: re-running skips already-downloaded files.
source ../../../commonScripts/lib.sh
set -euo pipefail
load_env

ENV_NAME="$(shared_env_name)"
TARGET_ID="${INFERENCE_MODEL_REPO:-meta-models/Muse-Glimmer-1.5-30B-NVFP4}"
ASSISTANT_ID="${TARGET_ID}-assistant"

echo "📥 Pre-downloading $TARGET_ID (~17.4 GB) and $ASSISTANT_ID (~1.9 GB)"
echo "   Destination: shared HF cache (~/.cache/huggingface)"
mkdir -p "$HOME/.cache/huggingface"
export HF_XET_HIGH_PERFORMANCE=1

hf_download_with_check "$ENV_NAME" "$TARGET_ID" "" "false"
hf_download_with_check "$ENV_NAME" "$ASSISTANT_ID" "" "false"

echo ""
echo "✅ Download complete! Weights stored in $HOME/.cache/huggingface"
