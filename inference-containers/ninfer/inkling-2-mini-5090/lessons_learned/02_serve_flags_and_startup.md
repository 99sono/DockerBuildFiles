# 02 — `ninfer-serve` Flags & Startup

1. **Removed `--kv-capacity` flag**:
   - Older `ninfer` configs used `--kv-capacity auto`, which fails on the latest `ninfer-serve` with `unknown argument: --kv-capacity` (context capacity now defaults to `auto`).
   - Removed `--kv-capacity auto` from `docker-compose.yml`.

2. **Startup speed**:
   - `ninfer-serve` loaded `18.3 GiB` and booted in ~15 seconds (compared to ~2 minutes on SGLang).

3. **Test script (`04_test_curl.sh`)**:
   - Needs `conda activate testSGLangQwen` so `commonScripts/test_client.py` can import `openai`.
