#!/bin/bash
source ../../../../commonScripts/lib.sh
set -euo pipefail
hf_download_with_check "$(shared_env_name)" "neroued/Qwen3.8-27B-nvfp4-NInfer" "qwen3_8_27b_nvfp4.ninfer" "false" "models"
