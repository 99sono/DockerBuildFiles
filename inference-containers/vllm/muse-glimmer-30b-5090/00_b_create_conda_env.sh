#!/bin/bash
# Create the shared host-side conda env (shared across all inference projects).
# Creates `env_models` (or $INFERENCE_CONDA_ENV) with the canonical tool list:
# hf CLI + hf-transfer/hf-xet (fast downloads) + openai/python-dotenv (tests).
source ../../../commonScripts/lib.sh
ensure_shared_conda_env "prompt"
