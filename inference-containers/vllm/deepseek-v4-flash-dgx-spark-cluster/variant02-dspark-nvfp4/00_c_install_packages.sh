#!/bin/bash
# Install/refresh the shared host-side conda env (idempotent).
source ../../../../commonScripts/lib.sh
ensure_shared_conda_env "update"
