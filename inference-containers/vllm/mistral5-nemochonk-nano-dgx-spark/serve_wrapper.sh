#!/usr/bin/env bash
set -euo pipefail

# Runs INSIDE the container. Resolves the HF cache snapshot directory for
# mistralai/NemoChonk-Nano-95B-A7B-Preview so Mistral's --load-format mistral
# gets a real local directory without duplicating 63 GB of weights.

cd /work
mkdir -p /work/cache /work/hfcache

if [ ! -x /work/venv/bin/vllm ]; then
  echo "ERROR: /work/venv/bin/vllm not found."
  echo "Run ./00_c_setup_fork_and_venv.sh first."
  exit 1
fi

MODEL_REPO="${INFERENCE_MODEL_REPO:-mistralai/NemoChonk-Nano-95B-A7B-Preview}"
CACHE_SLUG="models--${MODEL_REPO//\//--}"
SNAPSHOT_ROOT="/root/.cache/huggingface/hub/${CACHE_SLUG}/snapshots"

if [ ! -d "$SNAPSHOT_ROOT" ]; then
  echo "ERROR: HF snapshot directory not found: $SNAPSHOT_ROOT"
  echo "Run ./00_b_download_model.sh first."
  exit 1
fi

MODEL_PATH="$(ls -1d "${SNAPSHOT_ROOT}"/* 2>/dev/null | head -n 1)"
if [ -z "$MODEL_PATH" ] || [ ! -d "$MODEL_PATH" ]; then
  echo "ERROR: No snapshot found under $SNAPSHOT_ROOT"
  exit 1
fi

SPEC_ARGS=()
if [ "${INFERENCE_MTP:-1}" = "1" ]; then
  SPEC_ARGS=(--speculative-config "{\"method\": \"mtp\", \"num_speculative_tokens\": ${INFERENCE_MTP_TOKENS:-3}}")
fi

exec /work/venv/bin/vllm serve "$MODEL_PATH" \
  --served-model-name "${INFERENCE_MODEL_ALIAS:-nemochonk-nano}" \
  --api-key "${INFERENCE_API_KEY:-dummy-key}" \
  --host 0.0.0.0 --port 8000 \
  --tokenizer-mode mistral --config-format mistral --load-format mistral \
  --reasoning-parser mistral --tool-call-parser mistral --enable-auto-tool-choice \
  --mm-encoder-attn-backend TORCH_SDPA \
  --max-model-len "${INFERENCE_MAX_MODEL_LEN:-1048576}" \
  --max-num-seqs "${INFERENCE_MAX_NUM_SEQS:-16}" \
  --max-num-batched-tokens "${INFERENCE_MAX_NUM_BATCHED_TOKENS:-8192}" \
  --gpu-memory-utilization "${INFERENCE_GPU_MEMORY_UTILIZATION:-0.75}" \
  "${SPEC_ARGS[@]}" \
  "$@"
