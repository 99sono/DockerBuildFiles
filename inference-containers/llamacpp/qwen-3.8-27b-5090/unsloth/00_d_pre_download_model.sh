#!/bin/bash
source ../../../../commonScripts/lib.sh
set -euo pipefail
hf_download_with_check "$(shared_env_name)" "unsloth/Qwen3.8-27B-GGUF" "Qwen3.8-27B-UD-Q4_K_XL.gguf" "false" "models"
