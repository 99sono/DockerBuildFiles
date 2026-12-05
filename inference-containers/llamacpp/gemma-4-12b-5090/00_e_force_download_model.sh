#!/bin/bash
# Force re-download Gemma 4 12B UD-Q4_K_XL GGUF via shared env.
source ../../../commonScripts/lib.sh
set -euo pipefail
hf_download_with_check "$(shared_env_name)" "unsloth/gemma-4-12b-it-GGUF" "gemma-4-12b-it-UD-Q4_K_XL.gguf" "true"
