#!/bin/bash
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/../../../commonScripts/lib.sh"
set -euo pipefail
# Wrong env family (was testSGLangQwen) — use the shared host-side conda env.
ENV_NAME="$(shared_env_name)"
( cd "$SCRIPT_DIR" && load_env && conda run --no-capture-output -n "$ENV_NAME" python3 ../../../commonScripts/test_client.py )
