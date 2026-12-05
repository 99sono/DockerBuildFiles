#!/bin/bash
source ../../../../commonScripts/lib.sh
set -euo pipefail
hf_download_with_check "$(shared_env_name)" "Jackrong/Qwopus3.6-27B-Coder-MTP-GGUF" "Qwopus3.6-27B-Coder-MTP-Q5_K_M.gguf"
