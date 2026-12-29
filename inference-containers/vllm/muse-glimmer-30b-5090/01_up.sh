#!/bin/bash
source ../../../commonScripts/lib.sh
load_env
echo "Starting Muse Glimmer 1.5 30B NVFP4 + DFlash2 on RTX 5090 (vLLM)..."
echo "⚠️  Make sure the qwengine qwen4 container is STOPPED (one model per GPU)."
docker_compose_up
