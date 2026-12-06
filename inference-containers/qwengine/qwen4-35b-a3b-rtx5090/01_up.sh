#!/bin/bash
source ../../../commonScripts/lib.sh
load_env
echo "Starting Qwen4-35B-A3B NVFP4 on RTX 5090 (qwengine)..."
docker_compose_up
