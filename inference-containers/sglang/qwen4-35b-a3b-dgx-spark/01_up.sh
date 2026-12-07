#!/bin/bash
source ../../../commonScripts/lib.sh
load_env
echo "Starting Qwen4-35B-A3B-NVFP4 + DFlash2 on DGX Spark GB10 (SGLang)..."
docker_compose_up
