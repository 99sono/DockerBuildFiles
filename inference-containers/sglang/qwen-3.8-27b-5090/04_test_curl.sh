#!/bin/bash
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/../../../commonScripts/lib.sh"
set -euo pipefail
# Use the shared host-side conda env (was testSGLangQwen).
ENV_NAME="$(shared_env_name)"
( cd "$SCRIPT_DIR" && load_env && conda run --no-capture-output -n "$ENV_NAME" python3 ../../../commonScripts/test_client.py )
