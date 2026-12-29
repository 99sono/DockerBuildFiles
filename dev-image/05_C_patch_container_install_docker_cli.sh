#!/bin/bash

# Script to install the Docker CLI (+ compose plugin) inside the dev container
# and grant the 'developer' user access to the mounted docker socket.
#
# Why: the image itself has no docker CLI. The compose file mounts
# /var/run/docker.sock into the container, so with the CLI installed the
# container can drive the HOST docker daemon (docker-out-of-docker) — used
# to test the inference-containers scripts (RTX 5090 stack) from inside.
#
# Like 05_A / 05_B this is a RUNTIME patch: it is lost when the container
# is recreated. Re-run this script after any recreation. The permanent fix
# is baking the CLI into the image (docker_builds repo, branch
# feature/sono99/augment_build_to_have_docker_support: scripts/
# install_docker_cli.sh + setup_docker_socket.sh wired into the entrypoint) —
# once the image is rebuilt with that, this script is only needed for OLD
# images or as a fallback.
#
# SAFETY: every operation below is additive (docker cp, mkdir -p, chmod,
# guarded groupadd, usermod -aG). Nothing is deleted anywhere.

set -e

# Load common environment
source ./00_setup_env.sh || {
    echo "❌ Could not load environment setup. Make sure 00_setup_env.sh exists."
    exit 1
}

echo "=== Installing Docker CLI in ${CONTAINER_NAME} ==="

# Check if container is running
if ! docker ps --format '{{.Names}}' | grep -q "^${CONTAINER_NAME}$"; then
    echo "❌ Container '${CONTAINER_NAME}' is not running."
    echo ""
    echo "To start the container, run:"
    echo "  ./02_start_dev.sh"
    exit 1
fi

# --- Locate the host CLI + compose plugin (Docker Desktop WSL2 paths) ---
# /usr/bin/docker in the distro is a symlink into /mnt/wsl/docker-desktop/cli-tools
DOCKER_BIN="$(readlink -f "$(command -v docker 2>/dev/null)" 2>/dev/null || true)"
if [ -z "$DOCKER_BIN" ] || [ ! -x "$DOCKER_BIN" ]; then
    DOCKER_BIN="/mnt/wsl/docker-desktop/cli-tools/usr/bin/docker"
fi

COMPOSE_BIN="$(readlink -f /usr/local/lib/docker/cli-plugins/docker-compose 2>/dev/null || true)"
if [ -z "$COMPOSE_BIN" ] || [ ! -x "$COMPOSE_BIN" ]; then
    COMPOSE_BIN="$(readlink -f /usr/libexec/docker/cli-plugins/docker-compose 2>/dev/null || true)"
fi

if [ -z "$DOCKER_BIN" ] || [ ! -x "$DOCKER_BIN" ]; then
    echo "❌ docker CLI not found on the host (checked PATH and /mnt/wsl/docker-desktop/cli-tools)."
    exit 1
fi

echo "Host docker CLI: $DOCKER_BIN"

# --- 1. docker CLI into the container (statically linked binary) ---
echo "Copying docker CLI into ${CONTAINER_NAME}:/usr/local/bin/docker ..."
docker cp "$DOCKER_BIN" "${CONTAINER_NAME}:/usr/local/bin/docker"
docker exec --user root "${CONTAINER_NAME}" chmod 755 /usr/local/bin/docker

# --- 2. compose plugin (so 'docker compose ...' works inside) ---
if [ -n "$COMPOSE_BIN" ] && [ -x "$COMPOSE_BIN" ]; then
    echo "Host compose plugin: $COMPOSE_BIN"
    echo "Copying compose plugin into ${CONTAINER_NAME}:/usr/local/lib/docker/cli-plugins/ ..."
    docker exec --user root "${CONTAINER_NAME}" mkdir -p /usr/local/lib/docker/cli-plugins
    docker cp "$COMPOSE_BIN" "${CONTAINER_NAME}:/usr/local/lib/docker/cli-plugins/docker-compose"
    docker exec --user root "${CONTAINER_NAME}" chmod 755 /usr/local/lib/docker/cli-plugins/docker-compose
else
    echo "⚠️  compose plugin not found on the host — 'docker compose' will NOT work inside the container."
fi

# --- 3. Socket access: the socket is root:docker (gid 1001 on the host);
#        'developer' (uid/gid 1000) is not in that group inside the container.
#        Create the group (if missing) and ADD the user to it. Additive only.
SOCK_GID="$(stat -c %g /var/run/docker.sock 2>/dev/null || true)"
if [ -n "$SOCK_GID" ]; then
    echo "Granting socket access to developer (socket gid ${SOCK_GID}) ..."
    docker exec --user root "${CONTAINER_NAME}" bash -c "
        if ! getent group ${SOCK_GID} >/dev/null; then
            groupadd -g ${SOCK_GID} docker
        fi
        GROUP=\$(getent group ${SOCK_GID} | cut -d: -f1)
        if ! id -nG developer | tr ' ' '\n' | grep -qx \"\$GROUP\"; then
            usermod -aG \"\$GROUP\" developer
        fi
        echo \"developer groups now: \$(id -nG developer)\"
    "
else
    echo "⚠️  Could not read the host socket gid — skipping group setup."
fi

# --- 4. Verify ---
echo ""
echo "=== Verifying from inside ${CONTAINER_NAME} ==="
docker exec "${CONTAINER_NAME}" docker version --format 'docker client={{.Client.Version}} server={{.Server.Version}}'
docker exec "${CONTAINER_NAME}" docker compose version
docker exec "${CONTAINER_NAME}" docker ps --format 'table {{.Names}}\t{{.Status}}' | head -8

echo ""
echo "✅ Docker CLI installed in ${CONTAINER_NAME} — you can now run docker (and the"
echo "   inference-containers scripts) from inside the container against the host daemon."
echo "   Reminder: re-run this script after recreating the container (runtime patch)."