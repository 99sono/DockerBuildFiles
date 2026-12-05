#!/bin/bash
# Create the shared host-side conda env (shared across all inference projects).
source ../../../../commonScripts/lib.sh
ensure_shared_conda_env "prompt"
