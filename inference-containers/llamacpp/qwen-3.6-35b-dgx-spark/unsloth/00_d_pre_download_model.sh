#!/bin/bash
# Orphaned env (testLlamaCppQwen35BMtp) fixed → shared env_models.
source ../../../../commonScripts/lib.sh
set -euo pipefail
hf_download_with_check "$(shared_env_name)" "unsloth/Qwen3.6-35B-A3B-MTP-GGUF" "UD-Q4_K_XL/Qwen3.6-35B-A3B-UD-Q4_K_XL-00001-of-00002.gguf"
