#!/bin/bash
# Pre-download model via shared env (00_b/00_c create/install it).
source ../../../commonScripts/lib.sh
set -euo pipefail
hf_download_with_check "$(shared_env_name)" "Qwen/Qwen3.6-27B-FP8" ""
