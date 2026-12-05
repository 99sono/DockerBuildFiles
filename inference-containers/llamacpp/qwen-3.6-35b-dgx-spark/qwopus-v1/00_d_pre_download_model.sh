#!/bin/bash
# Orphaned env (testLlamaCppQwopus35BMtp) fixed → shared env_models.
source ../../../../commonScripts/lib.sh
set -euo pipefail
hf_download_with_check "$(shared_env_name)" "Jackrong/Qwopus3.6-35B-A3B-v1-MTP-GGUF" "Qwopus3.6-35B-A3B-v1-MTP-Q4_K_M.gguf"
