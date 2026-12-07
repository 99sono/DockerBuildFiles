#!/bin/bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/../../../commonScripts/lib.sh"
load_env

CONTAINER="qwen4-35b-a3b-sglang-dgx-spark"
DATE_STR=$(date +%Y-%m-%d)
DATE_DIR="${SCRIPT_DIR}/metadata/${DATE_STR}"
mkdir -p "$DATE_DIR"

# Dump container logs with sensitive masking (lib.sh 4-layer sanitization)
# Default output follows the repo dated-metadata convention (cf. vllm 05_b scripts)
OUTPUT_FILE="${1:-${DATE_DIR}/01_sglang_log.txt}"
docker_logs_dump_container "$CONTAINER" "$OUTPUT_FILE"

# Additional security check: explicitly scrub any occurrence of INFERENCE_API_KEY
if [[ -n "${INFERENCE_API_KEY:-}" ]]; then
  sed -i "s/${INFERENCE_API_KEY}/dummy-key/g" "$OUTPUT_FILE"
fi

# Verify password did not leak
if [[ -n "${INFERENCE_API_KEY:-}" ]] && grep -F -q "$INFERENCE_API_KEY" "$OUTPUT_FILE"; then
  echo "❌ CRITICAL: Password leak detected! Aborting." >&2
  rm -f "$OUTPUT_FILE"
  exit 1
fi

echo "✅ Verified clean of passwords. Log saved to: $OUTPUT_FILE"
