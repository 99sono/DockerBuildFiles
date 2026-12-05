#!/bin/bash
# Force re-download model via shared env.
source ../../../commonScripts/lib.sh
set -euo pipefail
hf_download_with_check "$(shared_env_name)" "Qwen/Qwen3.6-27B-FP8" "" "true"
