#!/usr/bin/env bash
# Clones Mistral's NemoChonk vLLM fork at tonyd2wild's pinned commit, applies
# patches/all_patches.diff, and installs it editable into /work/venv inside a
# one-shot container using the pulled vllm-omni nightly image.
#
# Run AFTER:
#   ./00_a_pull_vllm_image.sh
#   ./00_b_download_model.sh
set -euo pipefail
source ../../../commonScripts/lib.sh
load_env

NEMO_HOME="${NEMO_HOME:-$HOME/nemochonk}"
RECIPE_DIR="${RECIPE_DIR:-$HOME/dev/thirdparty/Mistral5-NemoChonk-Nano-DGX-Spark}"
IMAGE="${VLLM_IMAGE:-vllm/vllm-omni:nightly-85bf73ba1c9cd428ebe640201781e17fb92f39c1}"
FORK_URL="https://github.com/mistral/Mistral5-NemoChonk-Preview.git"
FORK_COMMIT="16916ca8d880553d3fa46e40715654c1b6d2f2c3"
PRECOMPILED_COMMIT="5443de9e975463966b139b7d0432f074b3f0cfc2"
PATCH="${RECIPE_DIR}/patches/all_patches.diff"

mkdir -p "$NEMO_HOME/logs" "$NEMO_HOME/cache"

if [ ! -d "$NEMO_HOME/src/.git" ]; then
  git clone "$FORK_URL" "$NEMO_HOME/src"
fi
git -C "$NEMO_HOME/src" fetch -q origin "$FORK_COMMIT" 2>/dev/null || true
git -C "$NEMO_HOME/src" checkout -q "$FORK_COMMIT"

if git -C "$NEMO_HOME/src" apply --reverse --check "$PATCH" 2>/dev/null; then
  echo "patches already applied"
else
  git -C "$NEMO_HOME/src" apply "$PATCH"
  echo "patches applied"
fi

docker run --rm \
  -v "$NEMO_HOME":/work \
  -v "$RECIPE_DIR":/recipe:ro \
  -e PIP_CACHE_DIR=/work/.pipcache \
  -e VLLM_USE_PRECOMPILED=1 \
  -e VLLM_PRECOMPILED_WHEEL_COMMIT="$PRECOMPILED_COMMIT" \
  -e VLLM_MAIN_CUDA_VERSION=13.2 \
  --entrypoint bash \
  "$IMAGE" -c '
    set -euo pipefail
    git config --global --add safe.directory /work/src
    if [ ! -x /work/venv/bin/pip ]; then
      if command -v uv >/dev/null; then
        uv venv --seed --system-site-packages --python /usr/bin/python3 /work/venv
      else
        python3 -m venv --system-site-packages /work/venv
      fi
    fi
    cd /work/src
    /work/venv/bin/pip install "setuptools>=78.1.1,<81.0.0" "setuptools-rust>=1.9.0,<1.14" "setuptools-scm>=8"
    nice -n 10 /work/venv/bin/pip install -e . --no-build-isolation -c /recipe/scripts/constraints.txt
    echo "INSTALL_DONE"
  '
