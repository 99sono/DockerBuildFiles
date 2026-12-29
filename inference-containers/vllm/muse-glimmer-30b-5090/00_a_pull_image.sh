#!/bin/bash
echo "Pulling vLLM Muse Glimmer 1.5 day-0 image (vllm/vllm-openai:muse-glimmer-15, CUDA 13.0, amd64)..."
source ../../../commonScripts/lib.sh
docker_compose_pull
