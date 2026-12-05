#!/bin/bash
source ../../../commonScripts/lib.sh
set -euo pipefail
hf_download_with_check "$(shared_env_name)" "sakamakismile/Qwen3.6-27B-Text-NVFP4-MTP" "" "true"
