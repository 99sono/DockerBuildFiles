#!/bin/bash
source ../../../commonScripts/lib.sh
set -euo pipefail
load_env

# Quick smoke test against the bare-metal spark.cu server on the host.
# No API key is sent: spark.cu has no built-in auth (see README "Security").
BASE="http://127.0.0.1:${INFERENCE_SERVER_PORT:-8000}"

echo "📡 GET ${BASE}/health"
curl -sf -m 5 "${BASE}/health"
echo

echo "📡 GET ${BASE}/v1/models"
curl -sf -m 5 "${BASE}/v1/models"
echo

echo "🌐 (optional) GET https://spark01/inference/v1/models"
if curl -sf -m 5 "https://spark01/inference/v1/models" > /dev/null; then
  echo "✅ Proxy endpoint reachable."
else
  echo "⚠️  Optional proxy check failed — direct :8000 checks above still passed."
fi

echo "✅ Direct health/models checks passed."
