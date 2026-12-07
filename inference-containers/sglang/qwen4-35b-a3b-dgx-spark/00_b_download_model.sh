#!/bin/bash
# Populate the SHARED HF cache (~/.cache/huggingface) with the Qwen4-35B-A3B
# NVFP4 target (~47 GB) and the DFlash2 drafter (~0.8 GB), by repo id. The
# server (docker-compose.yml) serves BOTH by repo id from this cache with
# HF_HUB_OFFLINE=1 — there are no per-project local weight dirs anymore. No HF
# login needed. This MUST run before 01_up.sh (the offline server cannot
# download at runtime). Re-running is a no-op when the cache is already complete.
source ../../../commonScripts/lib.sh
set -euo pipefail
load_env
# INFERENCE_MODEL_DIR now only locates the persistent compile/JIT cache
# (cache-sglang, mounted at /root/.cache); the weights live in the HF cache.
MODEL_DIR="${INFERENCE_MODEL_DIR:-$HOME/qwen4}"
# Expand a leading ~ that may have come verbatim from .env.
MODEL_DIR="${MODEL_DIR/#\~/$HOME}"
TARGET_ID="RadixArk/Qwen4-35B-A3B-NVFP4"
DRAFT_ID="RadixArk/Qwen4-35B-A3B-Dflash2"
echo "📥 Populating the HF cache with $TARGET_ID and $DRAFT_ID"
mkdir -p "$MODEL_DIR/cache-sglang"
export HF_XET_HIGH_PERFORMANCE=1
# Empty local_dir (5th arg) -> `hf download` writes into the default HF cache
# (~/.cache/huggingface), which is what docker-compose.yml mounts into the container.
hf_download_with_check "$(shared_env_name)" "$TARGET_ID" "" "false" ""
hf_download_with_check "$(shared_env_name)" "$DRAFT_ID" "" "false" ""
echo ""
echo "✅ HF cache ready. The server serves both models by repo id (offline)."
