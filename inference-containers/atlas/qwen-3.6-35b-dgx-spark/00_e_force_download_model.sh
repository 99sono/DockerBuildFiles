#!/bin/bash
# Force re-download model via shared env.
source ../../../commonScripts/lib.sh
set -euo pipefail
hf_download_with_check "$(shared_env_name)" "RedHatAI/Qwen3.6-35B-A3B-NVFP4" "" "true"
