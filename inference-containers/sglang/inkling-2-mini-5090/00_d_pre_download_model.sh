#!/bin/bash
source ../../../commonScripts/lib.sh
set -euo pipefail
# Wrong env family (was testSGLangQwen) — inkling is served by NInfer; shared env used.
hf_download_with_check "$(shared_env_name)" "thinkingmachines/Inkling-2-Mini" ""
