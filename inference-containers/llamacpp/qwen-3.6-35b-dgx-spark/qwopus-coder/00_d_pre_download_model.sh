#!/bin/bash
source ../../../../commonScripts/lib.sh
set -euo pipefail
hf_download_with_check "$(shared_env_name)" "Jackrong/Qwopus3.6-35B-A3B-Coder-MTP-GGUF" "Qwopus3.6-35B-A3B-Coder-MTP-Q8_0.gguf"
