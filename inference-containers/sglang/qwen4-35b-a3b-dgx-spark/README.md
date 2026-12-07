# Qwen4-35B-A3B-NVFP4 + DFlash2 on DGX Spark (SGLang)

> RadixArk NVFP4 W4A4 checkpoint • DFlash2 speculative decoding • 262K context • 4 concurrent users • prefix caching

**Target Hardware:** 1x NVIDIA DGX Spark (GB10, sm_121, 128 GB unified memory, linux/arm64)
**Model:** [`RadixArk/Qwen4-35B-A3B-NVFP4`](https://huggingface.co/RadixArk/Qwen4-35B-A3B-NVFP4) (~47 GB: NVFP4 W4A4 routed experts, FP8 PLE n-gram table, BF16 dense)
**Drafter:** [`RadixArk/Qwen4-35B-A3B-Dflash2`](https://huggingface.co/RadixArk/Qwen4-35B-A3B-Dflash2) (5-layer DFlash2, BF16, 0.8 GB, block 8 + block verification)
**Engine:** SGLang Qwen4 day-0 image (`lmsysorg/sglang@sha256:ee7b5f2e…4eefaf`, SGLang 0.5.24.dev1+gcd1dc28, linux/arm64, pinned by digest)
**Server Port:** `8000` (internal)

This is a docker-compose port of the production recipe by **sojufx** — the
source of inspiration for this entire setup
([`sojufx/Qwen4-35B-A3B-NVFP4-DGX-Spark-Recipe`](https://github.com/sojufx/Qwen4-35B-A3B-NVFP4-DGX-Spark-Recipe);
cloned at `~/dev/thirdparty/Qwen4-35B-A3B-NVFP4-DGX-Spark-Recipe/`; `start.sh`,
`lossless` profile). Its flag set, env vars, image pin and the one-line
`<image>` fix are carried over exactly, and its benchmark tables + eval
methodology are what make this checkpoint worth serving. The one deliberate
difference is the **model source** — see
[How this differs from the recipe](#how-this-differs-from-the-recipe); the
benchmark story is in [Upstream recipe](#upstream-recipe).

### In plain words (noob corner)

- **SGLang** is the serving engine: it loads the model and answers OpenAI-style
  API requests from anything that speaks the OpenAI protocol (OpenCode, Open
  WebUI, curl, …).
- **NVFP4** is a 4-bit quantization of the model — much smaller and faster than
  the original BF16 weights, with the recipe's quality checks behind it.
- **DFlash2 (speculative decoding)** is a tiny 5-layer "drafter" model that
  guesses the next ~8 tokens; the big model verifies them in one pass. When the
  guesses land (code workloads — ~62% of tokens accepted), you get several
  tokens per step instead of one.
- **Prefix caching**: agent conversations resend their whole history every turn;
  the server remembers the repeated part and skips re-reading it (exact resends
  of long prompts measured ~33× faster here).
- Everything runs in **one Docker container** on the Spark. The numbered scripts
  below do everything in order: `00_*` = prepare (pull image, download weights),
  `01` = start, `02` = stop, `03`–`05` = helpers.

## Performance (recipe's sparkDash DecodeBench, prefix cache on)

| Concurrent | Code, tok/s | Prose, tok/s |
| ---: | ---: | ---: |
| 1 | 184.9 | 79.5 |
| 4 | 523.3 | 194.6 |

Those are the `lossless` numbers this compose file serves. The recipe's optional
`fast` profile (BF16 dense layers converted to MXFP8) reaches 213 / 90 at 1 user
and 578 / 214 at 4 users — see [`fast` profile](#fast-profile-optional-mxfp8)
below. For comparison, the same checkpoint on vLLM with MTP is ~3x slower on
this hardware.

### Measured on this machine (spark01, 2026-12-07)

| single stream (400 tok, temp 0, thinking off) | Code | Prose |
|---|---:|---:|
| decode throughput | **133.3 tok/s** | **49.6 tok/s** |
| DFlash2 acceptance (mean accept-len / rate) | 5.33 / 0.62 | 1.98 / 0.14 |

≈72% / 62% of the recipe's published @1 numbers — an honest gap (different
prompt harness), documented with methodology in the metadata. Full data, the
prefix-cache findings, and general conclusions live in
[`metadata/2026-12-07/`](metadata/2026-12-07/) (log dump, performance report,
summary & conclusions, machine-parsed report).

## Quick Start

Run all scripts from this project folder.

```bash
# 1. Create/refresh the shared host-side conda env (only once; provides `hf`)
#    (shared across all inference projects — see commonScripts/lib.sh)

# 2. Pull the pinned SGLang image (~GBs, linux/arm64)
./00_a_pull_image.sh

# 3. Populate the SHARED HF cache with the target (~47 GB) + drafter (~0.8 GB).
#    The server runs HF_HUB_OFFLINE=1 and serves by repo id — the cache must
#    exist BEFORE first up. (No-op if already cached.)
./00_b_download_model.sh

# 4. Start the server (first boot takes several minutes: weights, JIT, CUDA graphs)
./01_up.sh
./05_a_follow_logs.sh        # watch until /health goes green

# 5. Test
./04_test_curl.sh
```

Ready when `curl -s http://127.0.0.1:8000/v1/models` answers (or, behind the
DGX Spark nginx proxy, `https://localhost/inference/v1/models`).

### Scripts

```
qwen4-35b-a3b-dgx-spark/
├── 00_a_pull_image.sh          # Pull the pinned SGLang day-0 image (linux/arm64)
├── 00_b_download_model.sh      # Populate HF cache: NVFP4 target + DFlash2 drafter (~48 GB)
├── 01_up.sh                     # Start server (docker compose up -d; ensures dev network)
├── 02_down.sh                   # Stop server
├── 03_enter_container.sh        # Bash into the running container
├── 04_test_curl.sh              # Test API call (wraps commonScripts/test_client.py)
├── 05_a_follow_logs.sh          # Live tail of logs (first boot: several minutes)
├── 05_b_dump_logs.sh            # Sanitized log dump -> metadata/<date>/01_sglang_log.txt
├── metadata/
│   └── <date>/                  # Dated audit artifacts: log dump + reports (see below)
├── scripts/
│   └── sglang_image_fix.py      # Recipe's one-line SGLang fix, applied at container start
├── .env.example                  # Environment template (copy to .env)
├── docker-compose.yml
└── README.md
```

## How this differs from the recipe

The recipe's `start.sh` is one `docker run` that mounts two **pre-downloaded
local directories** read-only and points SGLang at those paths:

```bash
# recipe (lossless profile) — models live in ~/qwen4
-v "$TARGET_DIR:/models/target:ro"   # ~/qwen4/Qwen4-35B-A3B-NVFP4   (~47 GB)
-v "$DRAFT_DIR:/models/draft:ro"     # ~/qwen4/Qwen4-35B-A3B-Dflash2 (~0.8 GB)
-v "$CACHE_DIR:/root/.cache"
--model-path /models/target
--speculative-draft-model-path /models/draft
```

This compose keeps the **exact same flag set** but sources the models from the
**shared HF cache** by repo id instead:

```yaml
# this docker-compose.yml — models live in ~/.cache/huggingface
volumes:
  - $HOME/.cache/huggingface:/root/.cache/huggingface   # the shared cache
command:
  - --model-path                   RadixArk/Qwen4-35B-A3B-NVFP4    # repo id
  - --speculative-draft-model-path RadixArk/Qwen4-35B-A3B-Dflash2  # repo id
```

| | recipe `start.sh` | this compose |
|---|---|---|
| Model source | two local dirs under `~/qwen4` | shared HF cache (`~/.cache/huggingface`) |
| `--model-path` | `/models/target` (mount) | `RadixArk/Qwen4-35B-A3B-NVFP4` (repo id) |
| Drafter path | `/models/draft` (mount) | `RadixArk/Qwen4-35B-A3B-Dflash2` (repo id) |
| Disk cost | ~48 GB in this project's dir | cache is shared by every project (no duplication) |
| Runtime download | none (`HF_HUB_OFFLINE=1`) | none (`HF_HUB_OFFLINE=1`) |
| Flags / image pin / env / `<image>` fix | — | identical |

**Why:** the HF cache is a single source of truth shared by every inference
project on the box, so this project no longer needs its own ~48 GB copy.
Validated 2026-12-07 — the server booted healthy from the cache with the local
`~/qwen4/Qwen4-35B-A3B-NVFP4` dir renamed away (zero downloads, `/v1/models` +
completions OK). `00_b_download_model.sh` fills the cache and is a no-op when it
is already complete.

### What must exist in the HF cache

The server runs with `HF_HUB_OFFLINE=1` and resolves both models by repo id, so
the cache — not this project folder — is the single source of truth. Before the
first `./01_up.sh` these must be present under `~/.cache/huggingface/hub/`
(`./00_b_download_model.sh` puts them there and is a no-op when complete):

| repo id | required files | size |
|---|---|---|
| `RadixArk/Qwen4-35B-A3B-NVFP4` | all 11 shards `model-00001-of-00011.safetensors` … `model-00011-of-00011.safetensors`, `config.json`, `model.safetensors.index.json`, tokenizer + chat-template files | ~47 GB |
| `RadixArk/Qwen4-35B-A3B-Dflash2` | `config.json`, `model.safetensors` | ~0.8 GB |

If a shard or the drafter's `model.safetensors` is missing the server fails to
load (`LocalEntryNotFound` / `OfflineModeIsEnabled`); re-run
`./00_b_download_model.sh` (resumable) to refill the cache — see
[Troubleshooting](#troubleshooting).

## Configuration Highlights

The compose file ships the recipe's validated production flag set (`lossless`
profile, all recipe defaults):

| Setting | Value | Why |
|---|---|---|
| `--context-length` | `262144` | Model maximum; recipe-validated with the KV pool below |
| `--max-running-requests` / `--cuda-graph-max-bs-decode` | `4` | Recipe's 4-user envelope |
| `--mem-fraction-static` | `0.65` | 65% of 128 GB unified memory; lowest MemAvailable in benchmarks ~32 GiB |
| `--kv-cache-dtype` / `--speculative-draft-kv-cache-dtype` | `bf16` | RadixArk's card: FP4 draft KV fails during CUDA graph capture |
| `--no-ple-offload-embedding` | — | PLE n-gram table in RAM (RAM beats SSD on GB10 by 9.5–29%) |
| `--chunked-prefill-size` | `8192` | 16K measured 7% slower, 32K no faster |
| `--linear-attn-{prefill,decode}-backend` | `flashinfer` | GDN (linear-attention) kernels on GB10 |
| `--mamba-ssm-dtype` | `bfloat16` | Recipe value |
| `--reasoning-parser` / `--tool-call-parser` | `qwen4` | Structured reasoning + tool calls for agent harnesses |
| `--enable-cache-report` | — | Per-response `cached_tokens` in `usage.prompt_tokens_details` |
| `--mamba-track-interval` | `1024` | Default 256 cost ~7% prose decode at 1 user; 1024 did not |
| `--hybrid-cache-checkpoints-level` | `3` | Exact resends are served from cache (level 2 re-reads the prompt) |
| `--speculative-algorithm` | `DFLASH` | DFlash2 drafter by repo id (HF cache) |
| `--speculative-dflash-block-size` | `8` | 8-token blocks + `--speculative-use-block-verification` (block 6 measured worse) |
| `--enable-linear-replayssm-spec` | — | GDN draft verification via input replay: +12% code / +16% prose at 4 users |
| `--sleep-on-idle` | — | Idle busy-polling core (~100%) drops to ~2%; no measured decode loss |
| `--enable-strict-thinking` | — | Enforces per-request `thinking_budget` (without it the build ignores budgets) |
| `HF_HUB_OFFLINE` | `1` | Models served by repo id from the HF cache mount; the server never downloads at runtime |
| `TORCH_CUDA_ARCH_LIST` / `FLASHINFER_CUDA_ARCH_LIST` | `12.1a` | GB10 (sm_121) kernel targets |
| `CUTE_DSL_ARCH` | `sm_121a` | Same, for cute-DSL kernels |

Env-var overrides (see `.env.example`): `INFERENCE_API_KEY`, `INFERENCE_MODEL_ALIAS`,
`INFERENCE_SERVER_PORT`, `INFERENCE_CONTEXT_LENGTH`, `INFERENCE_MAX_RUNNING_REQUESTS`,
`INFERENCE_MEM_FRACTION_STATIC`, `INFERENCE_DFLASH_BLOCK_SIZE`, `INFERENCE_MODEL_DIR`,
`INFERENCE_SGLANG_IMAGE`.

### Security note

The repo convention is `--api-key ${INFERENCE_API_KEY:-dummy-key}` — `dummy-key`
is effectively **no auth**. The upstream recipe runs with no API key at all,
keeping the server on loopback behind the author's own proxy. On a DGX Spark
this container binds `0.0.0.0` inside the container and maps host port 8000;
the intended client path is the nginx reverse proxy
(`nginx-vllm-reverse-proxy-dgx-spark`, `https://localhost/inference/v1`). If the
Spark is reachable from untrusted networks, either drop the `ports:` mapping
(development-network only) or set a real random `INFERENCE_API_KEY`.

## Thinking

Thinking is on by default. Turn it off per request with
`"chat_template_kwargs": {"enable_thinking": false}`. Qwen4's template supports
`reasoning_effort` `xhigh`, `high`, `low`, `off` (this SGLang build maps
`medium` → `high`). Model-card sampling: thinking `temperature 1.0, top_p 0.95,
top_k 20`.

With `--enable-strict-thinking` (on), a per-request cap works:
`"custom_params": {"thinking_budget": 8192}` — when the budget runs out the
server closes the thinking block and the model answers. Requests without a
budget are not capped, so set one in your client or proxy.

## Agent Use

- **Images in agent chats (fixed at container start).** This SGLang build also
  treats the literal text `<image>` as an image placeholder: once a
  conversation contains `<image>` anywhere (SVG, HTML, docs), the next request
  with a real image has more placeholders than images and fails with HTTP 400.
  `scripts/sglang_image_fix.py` runs in the container before the server and
  removes that alias (the recipe's `IMAGE_FIX=1` default; real images use
  Qwen's vision tokens and are unaffected). The script is idempotent.
- **Don't run agents at temperature 0.** Greedy decoding gets stuck repeating
  the exact same tool call. The recipe's agent-loop screen: thinking on,
  temperature 0.6, top_p 0.95, plus an 8K thinking budget was best (and
  fastest per task).
- **Add a step or repeat limit in the client.** On a task that cannot succeed,
  the model never gives up by itself.

## Memory Guard (recommended)

On unified memory, an out-of-memory spike can freeze the whole Spark. The
upstream recipe ships `scripts/memguard.sh` + a systemd user unit that stops
the server if MemAvailable falls under 10 GiB. The recipe's container name is
`qwen4-sglang`; if you install it here, point `NAME` at
`qwen4-35b-a3b-sglang-dgx-spark`. Alternatively keep `--mem-fraction-static`
conservative (0.65 is the validated value) and avoid running other heavy jobs
on the Spark while serving.

## `fast` Profile (optional, MXFP8)

The recipe's `fast` profile rewrites the checkpoint's 250 BF16 dense
projections to MXFP8 (+10–16% decode, lossy but eval-tied with `lossless` on
the recipe's 488-prompt screen). To use it here:

1. Build the converted checkpoint once (CPU only, ~22 GB extra disk) with the
   recipe's converter, into `$INFERENCE_MODEL_DIR`:
   ```bash
   docker run --rm --user "$(id -u):$(id -g)" \
     -v "$HOME/qwen4:/models" \
     -v ~/Qwen4-35B-A3B-NVFP4-DGX-Spark-Recipe/scripts:/scripts:ro \
     --entrypoint python3 \
     lmsysorg/sglang@sha256:ee7b5f2e97a68a122f172f26bbb6bc76f7f3e505999f302059364fd4d44eefaf \
     /scripts/mx8_convert.py \
     --source /models/Qwen4-35B-A3B-NVFP4 \
     --output /models/Qwen4-35B-A3B-NVFP4-MXFP8 --stage B
   ```
2. Point the target mount at the converted dir (`.env`):
   `INFERENCE_MODEL_DIR` stays the same; override the target volume source in
   `docker-compose.yml` to `.../Qwen4-35B-A3B-NVFP4-MXFP8:/models/target:ro`, or
   simpler, symlink/copy it over the expected name.
3. Add the recipe's two `fast` flags to the compose command:
   `--quantization modelopt_mixed` and
   `--speculative-draft-model-quantization unquant` (keep the BF16 drafter
   unquantized).

This compose file deliberately ships the `lossless` default: RadixArk's
checkpoint exactly as published.

## Metadata & log parser

Every bring-up/benchmark session is archived under `metadata/<YYYY-MM-DD>/`
(same convention as the vllm projects):

| file | what it is |
|---|---|
| `01_sglang_log.txt` | sanitized `docker logs` dump (4-layer redaction via `commonScripts/lib.sh`, with a fail-safe that deletes the file if a secret ever leaks) |
| `01_sglang_log.report.md` | machine-parsed statistics — generated by the log parser below |
| `02_performance_report.md` | benchmark data + methodology |
| `03_summary_and_conclusions.md` | executive summary + general conclusions |
| `04_sglang_live_dump.txt` | sanitized dump of the FULL live session (1h21m of multi-worker agent traffic, 2,215 lines) |
| `05_sglang_live_report.md` | parser output for the live dump — 96.9% prefix-cache hit, decode max 161.9 tok/s, canary=1 (documented one-off) |
| `06_lessons_learned.md` | durable lessons from the bring-up + cache migration (distilled cross-project into the `memory-weights-from-hf-cache` OpenCode skill) |

To archive a fresh session, dump the logs (sanitization built in):

```bash
./05_b_dump_logs.sh                # -> metadata/<today>/01_sglang_log.txt
```

…then turn the dump into a report with the repo's SGLang log-parser toolchain
(`../log-parser/`):

```bash
bash ../log-parser/03_parse_docker_log_file_to_markdown_report.sh \
    metadata/2026-12-07/01_sglang_log.txt
# -> 01_sglang_log.report.md next to the log; the canary (unrecognized lines) must be 0
```

The parser's own README ([`../log-parser/README.md`](../log-parser/README.md))
explains every report section and what to do when the canary is not zero.

### Model source: shared HF cache (adopted 2026-12-07)

This compose serves both models by repo id from the shared HF cache — see
[How this differs from the recipe](#how-this-differs-from-the-recipe) and
[What must exist in the HF cache](#what-must-exist-in-the-hf-cache). The
approach was validated as the `../qwen4-35b-a3b-dgx-spark-v2/` experiment (it
booted healthy from the cache with the local `~/qwen4/Qwen4-35B-A3B-NVFP4` dir
disabled, zero downloads) and then promoted here as the official method. The v2
experiment folder and the now-redundant local `~/qwen4` weight copies have been
removed — the HF cache is the only copy on disk.

## Troubleshooting

### First boot is slow / healthcheck red for minutes
Expected: weights load, JIT compile and CUDA graph capture take several minutes
on GB10 (the compose healthcheck allows a 600 s start period). Watch with
`./05_a_follow_logs.sh` until you see the server ready line.

### "checkpoint incomplete" / model load errors / OfflineModeIsEnabled
The server resolves both models by repo id from the HF cache. The target's cache
snapshot must hold all 11 shards (`model-*-of-00011.safetensors`) and the
drafter `config.json` + `model.safetensors`. If the server logs
`LocalEntryNotFound` / `OfflineModeIsEnabled`, or a shard is missing, re-run
`./00_b_download_model.sh` (resumable; a no-op when the cache is complete).

### Container fails to start after a flag change
SGLang fails hard at boot on unrecognized flags — a failed start after editing
`command:` means a flag name is wrong for this image tag. The pin is the
recipe's validated digest; don't bump it casually.

### OOM / whole Spark freezing
Lower `INFERENCE_MEM_FRACTION_STATIC` (0.65 is validated; 0.75-class values can
freeze unified memory) and/or install the memory guard above.

### Port conflict
Container uses port 8000 internally; change `INFERENCE_SERVER_PORT` in `.env`
if another server is already on 8000.

### `04_test_curl.sh` fails with "No module named 'openai'"

The system python3 on spark01 lacks `openai`; the shared `env_models` conda env
has it. Run the same client through conda instead:
`conda run -n env_models python3 <client-path>` (see the script for the exact
invocation) — or `pip install openai` into the system python. Machine-specific
gotcha, not a repo bug.

### `<image>` HTTP 400 in agent chats
Should not happen — the fix runs at every container start. If it does, check
the first log lines for `image fix: applied` vs `nothing to change`.

## Upstream Recipe

- Recipe repo: [`sojufx/Qwen4-35B-A3B-NVFP4-DGX-Spark-Recipe`](https://github.com/sojufx/Qwen4-35B-A3B-NVFP4-DGX-Spark-Recipe)
  (cloned at `~/dev/thirdparty/Qwen4-35B-A3B-NVFP4-DGX-Spark-Recipe/`; its
  README.md has the full benchmark tables, MXFP8 eval methodology, agent-loop
  screen, and the vLLM alternative launcher).
- [HF: RadixArk/Qwen4-35B-A3B-NVFP4](https://huggingface.co/RadixArk/Qwen4-35B-A3B-NVFP4)
- [HF: RadixArk/Qwen4-35B-A3B-Dflash2](https://huggingface.co/RadixArk/Qwen4-35B-A3B-Dflash2)
- [SGLang](https://github.com/sgl-project/sglang) — Qwen4 day-0 image and DFlash support
- [Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B) (Apache-2.0)

Unofficial community port, not affiliated with Qwen / Alibaba, RadixArk, SGLang or NVIDIA.
