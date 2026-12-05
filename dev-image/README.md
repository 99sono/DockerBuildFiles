# Docker Compose — Dev Environment (local build)

Purpose
This compose file launches the developer environment container built locally from the `docker_builds` repository (https://github.com/99sono/docker_builds) — it is the run setup for that 4-stage image, not a published template. It launches the dev environment container only (no extra services), participating in the shared `development-network` to talk to other development services (the RTX 5090 inference engine, Ollama) via container hostnames.

## Built images and why they are NOT published

The images are **built on this machine**, not pulled from Docker Hub:

```bash
cd /home/nuno/dev/docker_builds/development_image && ./scripts/build_all.sh
```

This produces the four stacked stages at tag `:1.0.0`:

| Stage | Image |
|---|---|
| 01 | development-level01-basic-software:1.0.0 |
| 02 | development-level02-dev-environments:1.0.0 |
| 03 | development-level03-coding-agents:1.0.0 |
| 04 | development-level04-project-stubs:1.0.0 |

The compose file points at the local Layer 04 tag (`development-level04-project-stubs:1.0.0`). Change `IMAGE_VERSION` in `.env` if you build a different tag.

**Do not publish/push these images.** Stage 01 bakes personal TLS certificates (spark01/spark02 self-signed nginx certs, git-ignored `certs/` folder) into `/usr/local/share/ca-certificates/`. A published image would leak them. The images are local-only, like the real `.env`.

## How the .env feeds the container

`.env` (git-ignored; copy `.env.example` → `.env`) is read automatically by `docker compose` and passed to the container as runtime env vars:

- **`SPARK01_IP` / `SPARK02_IP`** → the baked `/usr/local/bin/ensure_inference_hosts.sh` (wired at container start and at every login) ensures dummy `127.0.0.1` `/etc/hosts` entries exist and — when these are set — rewrites `/etc/hosts` with the real LAN IPs (via NOPASSWD sudo). Leave empty for dummy hosts + the login banner warning. Do not add `extra_hosts` — the baked dummies win (first-match in the resolver) and the runtime rewrite is the reliable mechanism. Note: `spark02` is powered off at time of writing; the IP is recorded for when it is up.
- **`OPENCODE_SPARK01_API_KEY` / `OPENCODE_SPARK02_API_KEY` / `OPENCODE_RYZEN9_API_KEY`** → read by OpenCode at runtime via `{env:...}` placeholders in the baked config template (`/home/developer/opencode-config/opencode.config.template.jsonc`). The template never carries real keys.
- **`OPENAI_*` / `OPENROUTER_API_KEY` / `GEMINI_API_KEY`** → used directly by qwen-code / Gemini CLI.
- **`IMAGE_VERSION`, `SSH_HOST_PORT`, `SSH_CONTAINER_PORT`** → image tag and SSH port mapping.

### OpenCode inference setup (inside the container)

The baked template + helper live in `/home/developer/opencode-config/`. To install the local config (first time only — never overwrites an existing real config):

```bash
/home/developer/opencode-config/setup_opencode_config.sh
```

This copies the template to `~/.config/opencode/opencode.jsonc` (chmod 600) and prints the `{env:...}` placeholders that must be set in the environment (never prints values). Then run OpenCode normally. Expected connectivity: `inference-server` resolves automatically inside the container (same `development-network`); `spark01`/`spark02` resolve via the hosts patch above. The 5090 engine is reached at `http://inference-server:8000/v1` (hardcoded in the template).

Agentic coding environment variables
Some coding agents (e.g., qwen-code and OpenAI-compatible tools) require runtime environment variables. This template passes them via docker-compose variable substitution. Recommended workflow:
- Copy .env.example to .env in the same directory as this docker-compose.yml
- Fill your real values in .env (do NOT commit .env; only commit .env.example)
- docker compose will automatically substitute these into the service environment

Compose snippet (already present in docker-compose.yml):
```
environment:
  # OpenAI-compatible variables used by qwen-code and similar tools
  OPENAI_API_KEY: ${OPENAI_API_KEY:-}
  OPENAI_BASE_URL: ${OPENAI_BASE_URL:-}
  OPENAI_MODEL: ${OPENAI_MODEL:-}
  # Other agent-specific keys (optional)
  OPENROUTER_API_KEY: ${OPENROUTER_API_KEY:-}
  GEMINI_API_KEY: ${GEMINI_API_KEY:-}
```

Provider examples for your .env (do not commit secrets)
A) OpenRouter (validated)
```
OPENAI_API_KEY=your_openrouter_key
OPENAI_BASE_URL=https://openrouter.ai/api/v1
OPENAI_MODEL=qwen/qwen3-coder:free
```

B) OpenAI (generic)
```
OPENAI_API_KEY=sk-...
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_MODEL=gpt-4o-mini
```

C) DashScope (Qwen)
```
OPENAI_API_KEY=your_dashscope_key
OPENAI_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
OPENAI_MODEL=qwen2.5-coder-32b-instruct
```

Notes
- qwen-code honors OPENAI_API_KEY, OPENAI_BASE_URL, and OPENAI_MODEL.
- GEMINI_API_KEY is used by the Google Gemini CLI for API calls.
- Do not hardcode real keys in docker-compose.yml or this README. Use your local .env.

How to use this compose file
1) Build the images (01 → 02 → 03 → 04) on this machine via `scripts/build_all.sh` in the docker_builds repo (or reuse the local tags).
2) Create a local .env (copy from .env.example) next to docker-compose.yml and set your values (do NOT commit .env).
3) Start the dev container:
   ```
   docker compose up -d
   ```
4) Enter the container (if needed):
   ```
   docker exec -it dev-environment bash
   ```

Ports
The compose file maps the container's SSH port to the host via `.env` (`SSH_HOST_PORT` / `SSH_CONTAINER_PORT`, default 2222→22), matching the stack's inherited entrypoint behavior (sshd from the base layers). Adjust in `.env` as needed.

Volumes (optional)
If you want your source code to live on the host and be available in the container, uncomment and modify:
```
# volumes:
#   - ./workspace:/home/developer/workspace
```

Notes on layered structure
- Layer 01: Base software (sshd, base OS setup, personal certs + hosts mechanism)
- Layer 02: Dev environments (Java, Node.js + npm, Miniforge/Python, Rust 1.100.1, build tools)
- Layer 03: Coding agents (Cline, OpenCode, Antigravity, OpenAI Codex + RTK) + baked OpenCode template/helper
- Layer 04: Project stubs (final assembly image; recommended for use in this compose file)

## Shared Development Network

This container participates in the shared `development-network` Docker network, enabling communication with other development-related services.

### Architecture

- **External Network Design**: Uses Docker's external network feature to bypass project-name prefixing
- **Network Reference**: docker-compose.yml references `development-network: {external: true}`
- **Automatic Creation**: Startup script (`02_start_dev.sh`) automatically creates the network if needed via `../commonScripts/create_development_network.sh`

### Service Communication

- **Ollama Access**: Connect via `http://ollama:11434` (API calls, model interactions)
- **Service Discovery**: Access other services using their container hostnames
- **Verified**: Confirmed working with successful `ping ollama` from within dev environment

### Example Usage

```bash
# From within dev-environment container:
curl http://ollama:11434/api/tags           # List available models
curl http://ollama:11434/api/generate -X POST -H "Content-Type: application/json" -d '{"model":"your-model","prompt":"Hello"}'
```

### For Future Development Services

When adding new development service folders:
1. Reference `networks: development-network: {external: true}` in docker-compose.yml
2. Include network creation in startup scripts: `../commonScripts/create_development_network.sh`
3. Use service hostnames for cross-container communication
4. Independent folders remain possible - can start any service first

## Troubleshooting
- If the container starts but you cannot exec:
  - Check `docker ps` for container status.
  - Review logs: `docker logs dev-environment`
- If coding agents fail to run due to missing keys:
  - Confirm the environment variables are correctly passed (docker compose config).
  - Verify the agent CLI's own documentation for additional setup needs.

Documentation references
- Gemini CLI: https://github.com/google-gemini/gemini-cli
- Qwen Code: https://github.com/QwenLM/qwen-code

Security considerations
- Do not commit actual API keys to version control.
- Only commit .env.example (placeholders). Keep your real .env local and gitignored.
- Avoid embedding real keys in docker-compose.yml or README.
- Do NOT publish or push these images (or this directory's images) — they carry personal certificates baked in at stage 01 (see above). Everything here is local-only.
