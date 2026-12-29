#!/bin/bash
source ../../../commonScripts/lib.sh
set -euo pipefail
load_env

# Install spark.cu (bare-metal, NOT Docker): clones and builds
# andginja/spark.cu into ${SPARKCU_HOME} and downloads the ~210 MB
# EAGLE-3 drafter. Requires CUDA 13 (nvcc), g++, git, hf, make.
# Safe to re-run: install.sh skips an existing clone and rebuilds.
RECIPE_DIR="${RECIPE_DIR:-/home/sono99/dev/thirdparty/Mistral5-NemoChonk-Nano-DGX-Spark}"
SPARKCU_HOME="${SPARKCU_HOME:-$HOME/sparkcu}"

[ -f "${RECIPE_DIR}/scripts/sparkcu/install.sh" ] || {
  echo "❌ install.sh not found at ${RECIPE_DIR}/scripts/sparkcu/install.sh" >&2
  exit 1
}

echo "🔧 Installing spark.cu into ${SPARKCU_HOME} (source: ${RECIPE_DIR})"
SPARKCU_HOME="$SPARKCU_HOME" "${RECIPE_DIR}/scripts/sparkcu/install.sh"
echo "✅ spark.cu install complete (binary: ${SPARKCU_HOME}/src/build/spark-cu)"
