#!/bin/bash
echo "Pulling SGLang Qwen4 day-0 image (linux/arm64, pinned by digest)..."
source ../../../commonScripts/lib.sh
docker_compose_pull
