# Muse Glimmer 1.5 30B (NVFP4 + DFlash2) on RTX 5090 (vLLM)

> Meta dense 29.6B vision-language model • NVFP4 QAT weights • DFlash2 speculative decoding • channel-scoped reasoning + ATEM tool calls • 262K context, 4 sessions

**Target Hardware:** 1x NVIDIA RTX 5090 (32 GB GDDR7, Blackwell SM120, amd64) under Windows 11 / WSL2
**Model:** [`meta-models/Muse-Glimmer-1.5-30B-NVFP4`](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-NVFP4) (~17.4 GB, Apache-2.0)
**Drafter:** [`meta-models/Muse-Glimmer-1.5-30B-NVFP4-assistant`](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-NVFP4-assistant) (~1.9 GB, DFlash2)
**Engine:** vLLM day-0 image `vllm/vllm-openai:muse-glimmer-15` (CUDA 13.0, `muse_glimmer` parsers baked in)
**Server Port:** `8000` (internal) — exposed only via `nginx-https-5090-wsl2` (443 → `/inference/...`)

Dense 30B is the point: unlike sparse MoE (e.g. Qwen4-35B-A3B), all parameters
engage per token → deeper multi-step reasoning and cleaner code synthesis for
agentic work, at ~300–413+ tok/s single-stream decode with DFlash2 (vLLM blog
numbers). This model is **RTX 5090-targeted** — on DGX Spark GB10 the dense
compute is too slow to be worthwhile there.

## ⚠️ Before you start: one model per GPU

The `qwengine` qwen4-35b-a3b container (`inference-containers/qwengine/qwen4-35b-a3b-rtx5090/`)
occupies the same RTX 5090 and owns the `inference-server` hostname that the
nginx proxy routes to. **Starting Muse Glimmer alongside it will OOM the card
(and flip the engine out from under anything talking through nginx).** Bring-up
is a deliberate engine swap, run from WSL2:

```bash
# 1. Stop the current engine (from its own project folder)
cd ../qwengine/qwen4-35b-a3b-rtx5090 && ./02_down.sh

# 2. Start Muse Glimmer (from this folder)
cd ../vllm/muse-glimmer-30b-5090 && ./01_up.sh

# 3. RESTART nginx so it re-resolves inference-server (it caches DNS at
#    config-load time; the new container gets a new IP):
docker restart nginx-https-5090-wsl2
```

## Quick Start

Run from WSL2 (the shared conda env + the HF cache live there).

```bash
# 1. Pull the day-0 image (~9.7 GB amd64)
./00_a_pull_image.sh

# 2. Create/refresh the shared host-side conda env (once per machine; provides
#    the `hf` CLI + hf-xet/hf-transfer, which matter for a 19.3 GB pull).
./00_b_create_conda_env.sh

# 3. Pre-download the weights into the shared HF cache (~19.3 GB total).
#    SLOW — start it early and let it run; resumable if interrupted.
./00_d_pre_download_model.sh

# 4. Start (first boot: weights load + CUDA graph capture, several minutes)
./01_up.sh
./05_a_follow_logs.sh        # watch until /health goes green

# 5. Test (INFERENCE_SERVER_URL via nginx; see .env.example)
./04_test_curl.sh
```

Prefer reusing an existing conda env instead of creating `env_models`? lib.sh
supports it: `INFERENCE_CONDA_ENV=<envname>` (in `.env` or shell) — any env
with the `hf` CLI works, but env_models ships the fast transfer backends.

### Scripts

```
muse-glimmer-30b-5090/
├── 00_a_pull_image.sh          # Pull vllm/vllm-openai:muse-glimmer-15
├── 00_b_create_conda_env.sh    # Create shared env_models conda env (once per machine)
├── 00_c_install_packages.sh    # Refresh shared env (idempotent)
├── 00_d_pre_download_model.sh  # Pre-download target + assistant (~19.3 GB) → shared cache
├── 00_e_force_download_model.sh# Force re-download (corrupt/update recovery)
├── 01_up.sh                     # Start server (docker compose up -d; ensures dev network)
├── 02_down.sh                   # Stop server
├── 03_enter_container.sh        # Bash into the running container
├── 04_test_curl.sh              # Test API call (wraps commonScripts/test_client.py)
├── 05_a_follow_logs.sh          # Live tail of logs
├── 05_b_dump_logs.sh            # Dump logs to metadata/<date>/ (masked)
├── .env.example                  # Environment template (copy to .env)
├── docker-compose.yml
└── README.md
```

## Configuration

Defaults combine the **official vLLM recipe for `rtx_5090 + nvfp4`**
(validated fit: `--max-num-seqs 8`, `--max-model-len auto`, video disabled)
with the **requested agent envelope** (262144 context, 4 sessions) where
requested:

| Setting | Default | Why |
|---|---|---|
| `--gpu-memory-utilization` | `0.88` | ≈27.5 GB budget: ~19.3 GB weights + KV + CUDA graphs |
| `--max-model-len` | `262144` | Requested agent context (~260K). Recipe's validated 32 GB default is `auto` — first fallback if boot fails on KV pool size |
| `--max-num-seqs` | `4` | Requested single-user agent envelope (recipe validated 8) |
| `--max-num-batched-tokens` | `16384` | Prefill budget; 32768 for heavy multimodal |
| `--limit-mm-per-prompt` | `{"video":0}` | Recipe disables video on 32 GB as part of the fit; raise `INFERENCE_VIDEO_LIMIT` to enable (tighter memory) |
| `--speculative-config` | dflash, 15 tokens | Official recipe. Flat 15 ≡ the adaptive per-batch schedule at ≤7 concurrent |
| `--generation-config auto` | — | Model's stop tokens from `generation_config.json` |
| `--reasoning-parser` / `--tool-call-parser` | `muse_glimmer` | MANDATORY (underscores): channel-scoped reasoning → `reasoning`, ATEM tool calls → `tool_calls`, answer → `content` |
| `VLLM_WORKER_MULTIPROC_METHOD` | `spawn` | WSL2 + Blackwell stability |
| `PYTORCH_CUDA_ALLOC_CONF` | `expandable_segments:True` | Reduces VRAM fragmentation |
| `VLLM_MAX_MEDIA_REQUEST_DECODE_BYTES` | `0` | Lifts the media decode cap (recipe known issue); harmless while video is off |
| `restart:` | omitted | Crashes surface immediately (repo convention) |

Env knobs: `INFERENCE_MAX_MODEL_LEN`, `INFERENCE_MAX_NUM_SEQS`,
`INFERENCE_GPU_MEMORY_UTILIZATION`, `INFERENCE_MAX_NUM_BATCHED_TOKENS`,
`INFERENCE_VIDEO_LIMIT`, `INFERENCE_DFLASH_TOKENS`, `INFERENCE_MODEL_ALIAS`,
`INFERENCE_API_KEY`, `INFERENCE_SERVER_URL` (see `.env.example`).

### If it won't boot (KV pool / OOM)

1. `INFERENCE_MAX_MODEL_LEN=auto` (the recipe's validated sizing) — vLLM will
   pick what fits.
2. Add `--kv-cache-dtype fp8` to the command (halves KV; the hybrid attention
   keeps only 13 global layers' full KV, so this is cheap headroom).
3. Lower `INFERENCE_GPU_MEMORY_UTILIZATION` only if something else shares the
   GPU; otherwise `INFERENCE_MAX_NUM_SEQS=8` + video off is the recipe's
   proven envelope.

## Client Usage

Meta-recommended sampling: `temperature 1.0`, `top_p 0.95`, `top_k 64`
(`test_client.py` covers temp/top_p via `INFERENCE_TEMP`/`INFERENCE_TOP_P`;
pass `top_k` via `extra_body` in custom clients). Reasoning effort:
`low`/`medium`/`high`/`xhigh` (default `xhigh`; coding/agentic → `high` or
`xhigh`). **No reasoning-off toggle** — reasoning tokens count toward
`max_tokens`, so agentic/test requests need headroom and `stream: true` for
long generations.

```python
resp = client.chat.completions.create(
    model="muse-glimmer-30b-nvfp4",
    messages=[{"role": "user", "content": "Hello!"}],
    reasoning_effort="high",
    temperature=1.0, top_p=0.95,
    extra_body={"top_k": 64},
    stream=True,
)
# reasoning → resp.choices[0].message.reasoning ; answer → .content
```

## Known Issues (from the official recipe)

- **`Muse-Glimmer-1.5-30B-INT4` does not load** — Meta's packed INT4 is for
  engine authors/converters. Only NVFP4 (Blackwell) and BF16 (59.6 GB) work.
- **Long/high-res videos rejected** without
  `VLLM_MAX_MEDIA_REQUEST_DECODE_BYTES=0` — already set in compose; video
  itself is disabled by default on 32 GB (see video knob above).
- **vLLM ≥ 0.36.0 is not released** (nightly wheel) — the pinned image is the
  supported path; don't expect `pip install vllm` to work.
- **Engine swap → nginx restart**: nginx caches `inference-server` DNS at
  config-load. After swapping engines, `docker restart nginx-https-5090-wsl2`.

## References

- vLLM recipe (rtx_5090 + nvfp4): https://recipes.vllm.ai/meta-models/Muse-Glimmer-1.5-30B?hardware=rtx_5090&variant=nvfp4
- Model card: https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B
- vLLM PR: https://github.com/vllm-project/vllm/pull/75696
- Meta announcement: https://research.meta.ai/blog/muse-glimmer-1-5
