#!/bin/bash
source ../../../commonScripts/lib.sh
set -euo pipefail
hf_download_with_check "$(shared_env_name)" "nvidia/Gemma-4-26B-A4B-NVFP4" "" "true"
