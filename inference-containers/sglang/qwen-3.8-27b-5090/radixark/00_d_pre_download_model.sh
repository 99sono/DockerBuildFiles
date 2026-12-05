#!/bin/bash
source ../../../../commonScripts/lib.sh
set -euo pipefail
hf_download_with_check "$(shared_env_name)" "RadixArk/Qwen3.8-27B-NVFP4" "" "false" "models"
