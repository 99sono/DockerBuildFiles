#!/bin/bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/../../../commonScripts/lib.sh"
load_env

CONTAINER="qwen4-35b-a3b-sglang-dgx-spark"

# Default output per mission spec: metadata/sglang_logs.txt (overridable via $1)
OUTPUT_FILE="${1:-${SCRIPT_DIR}/metadata/sglang_logs.txt}"
mkdir -p "$(dirname "$OUTPUT_FILE")"

# Dump container logs with sensitive masking (lib.sh 4-layer sanitization)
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
