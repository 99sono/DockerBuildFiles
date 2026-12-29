# vLLM Performance Summary — mistral5-nemochonk-nano-dgx-spark (2026-12-29)

Companion to the redacted boot log `01_vllm_boot_log.txt` (same folder). This dump is the **second** boot of the day (container started 2026-12-29T10:01:52Z; first log line 10:01:59 UTC, routes up 10:04:22 UTC). Boot facts below are taken directly from that log; serving numbers are from a fresh streaming benchmark run against the live server (see "How these numbers were produced"). No container was stopped or restarted for this report.

- Input log (secret-scrubbed): `metadata/2026-12-29/01_vllm_boot_log.txt` (255 lines; fail-safe verified 0 occurrences of the raw `INFERENCE_API_KEY` value)
- Benchmark raw results: `/tmp/opencode/bench_task02_results.json` (scratch, not committed)

## Headline

- vLLM **0.1.dev1+g16916ca8d.d20261229** (fork commit `16916ca`) serving `mistralai/NemoChonk-Nano-95B-A7B-Preview` (95B-A7B MoE) as `nemochonk-nano`, variant **E32**, MTP **3**, **1,048,576-token** context, behind `nginx-proxy-hostmode` at `https://spark01/inference/`
- Model load: **55.63 GiB in 79.10 s**; engine init (profile, KV cache, warmup) **51.30 s**
- KV cache: **32.57 GiB** available, **5,433,405 tokens**, max concurrency **5.18×** for a 1,048,576-token request
- Streaming benchmark (1 warmup + 2 measured, `temperature: 0`, `reasoning_effort: low`, `max_tokens: 256`): TTFT **0.316 s** (both measured prompts), pure decode **55.93–79.26 tok/s** (mean **67.6 tok/s**), effective **50.10–67.00 tok/s** (mean **58.6 tok/s**)
- vs tonyd2wild's README: in line with their vLLM **E32 ~68–71.5 tok/s** decode; well below **spark.cu + EAGLE-3 ~126.7 tok/s** (see Comparison)

## Runtime config

| setting | value |
|---|---|
| image | `vllm/vllm-omni:nightly-85bf73ba1c9cd428ebe640201781e17fb92f39c1` (pinned) |
| fork | Mistral vLLM fork at commit `16916ca` (`0.1.dev1+g16916ca8d.d20261229`), `patches/all_patches.diff` applied |
| model / alias | `mistralai/NemoChonk-Nano-95B-A7B-Preview` → `nemochonk-nano` |
| architectures | `MistralLarge5ForConditionalGeneration` (target) + `MistralLarge5MTP` (draft) |
| variant | **E32**: online INT4 (g32, MSE-clipped) on GDP/FFN/shared/MTP/`lm_head`; SparseMQA/latent kept MXFP8; `VLLM_DISABLED_KERNELS` routes to Humming kernels |
| speculative | MTP, `num_speculative_tokens=3` |
| context / batching | `max_model_len` **1,048,576**; `max_num_seqs` **16**; `max_num_batched_tokens` **8,192** |
| memory | `gpu_memory_utilization` **0.75** (91.22 GiB cap); `kv_cache_dtype` `fp8_ds_mla`; chunked prefill + prefix caching on |
| entry | `serve_wrapper.sh` → `/work/venv/bin/vllm serve … --host 0.0.0.0 --port 8000`; host port published as `${INFERENCE_SERVER_PORT:-8000}:8000` |
| access | via `nginx-proxy-hostmode` (`https://spark01/inference/v1/chat/completions`); direct container health also verified in Task 01 |

## Startup

| fact | value |
|---|---|
| first log → routes up | 10:01:59 → 10:04:22 UTC (~2 min 23 s) |
| checkpoint | 58.94 GiB on EXT4 (available RAM 59.96 GiB → auto-prefetch disabled, checkpoint > 90% of RAM) |
| weights | target load 64.61 s + MTP load 8.43 s; **model loading total 55.63 GiB in 79.10 s** |
| init engine | profile + KV cache + warmup **51.30 s** (CUDA graphs captured: FULL/PIECEWISE, prefill + decode) |
| KV cache | **32.57 GiB** available; 3,964 blocks (30.88 GiB extended); **5,433,405 tokens**; max concurrency **5.18×** at 1,048,576 tokens/request; KV group size 1,408 |
| device memory | free on startup 114.45 / 121.63 GiB; consumed 57.17 GiB (weights + non-torch) |

Note: the first boot of the day (Task 01) gave 4,933,104 KV tokens / 30.55 GiB available and a 59.63 s load; this second boot (the dumped log) gave 5,433,405 tokens / 32.57 GiB and 79.10 s. KV pool varies slightly between boots at `gpu_memory_utilization=0.75`; both are in the recipe's ~5.1M–5.4M expectation.

## Streaming benchmark (measured)

Method: Python `urllib` streaming client, `stream: true`, `stream_options.include_usage: true`, `temperature: 0`, `reasoning_effort: low`, `max_tokens: 256`, model `nemochonk-nano`, via `https://spark01/inference/v1/chat/completions` (API key read inside the script from `.env`, never printed). Definitions match tonyd2wild's README: TTFT = time to first streamed token (reasoning or content); pure decode tok/s = `(completion_tokens − 1) / (last token time − first token time)`; effective tok/s = `completion_tokens / wall time`. `completion_tokens` from the server `usage` block includes reasoning tokens (see below).

| prompt | prompt tok | completion tok (reasoning) | wall (s) | TTFT (s) | pure decode (tok/s) | effective (tok/s) | finish |
|---|---:|---:|---:|---:|---:|---:|---|
| Explain in two sentences why the sky is blue. | 25 | 163 (113) | 3.253 | 0.316 | 55.93 | 50.10 | stop |
| Give a one-sentence summary of photosynthesis. | 25 | 150 (114) | 2.239 | 0.316 | 79.26 | 67.00 | stop |
| **mean (measured, n=2)** | 25 | 156.5 | 2.746 | **0.316** | **67.6** | **58.6** | — |

Warmup (excluded from the means): "What is 2 + 2? Answer briefly." — 33 completion tokens (29 reasoning), TTFT 0.318 s, pure 57.64 tok/s, effective 37.69 tok/s, wall 0.876 s.

Caveats: only **2 measured prompts**, both short; both are reasoning-dominated (113–114 of 150–163 completion tokens are reasoning; only 36–50 are visible content), so pure/effective rates mostly reflect reasoning decode. TTFT is stable across both prompts (0.3159–0.3164 s). Reasoning streams under the delta key `reasoning` (not `reasoning_content`) — an early benchmark attempt that only looked for `reasoning_content` mis-measured TTFT/decode and was discarded and re-run.

## Comparison vs tonyd2wild's README

Source: `~/dev/thirdparty/Mistral5-NemoChonk-Nano-DGX-Spark/README.md` (status updated 2026-12-17; faster-path section 2026-12-28).

| setup | decode, 1 user (tok/s) | TTFT | this report |
|---|---:|---:|---|
| vLLM + MTP, E32 (tonyd2wild, 24 prompts, 600-token cap) | **71.5** (E, g16: 68.1) | 0.36 s | measured mean **67.6** (55.93–79.26), TTFT **0.316 s** |
| vLLM + MTP, E32, 4 users (tonyd2wild) | 43.2 / user, 90.8 aggregate | 1.09 s (4 users) | not measured (single-stream only) |
| spark.cu + EAGLE-3 (tonyd2wild, same Spark/model/prompts) | **126.7** | — | not measured (vLLM only in this repo) |

Assessment: the measured mean pure decode (67.6 tok/s) is **~5% below** tonyd2wild's E32 headline (71.5 tok/s) and within their E/E32 band (68.1–71.5) given n=2, different prompts, and a 256-token cap; TTFT (0.316 s) is comparable to theirs (0.36 s). This is consistent with the same vLLM E32 + MTP-3 configuration being live. The spark.cu + EAGLE-3 engine is ~**1.9×** faster on decode (126.7 vs 67.6 tok/s measured) — a separate engine, not a vLLM flag; do not read this vLLM number as the ceiling for the model.

## Warnings of note

- `num_speculative_tokens > 1` warning: multiple forwards on the same MTP layer may lower acceptance rate (expected with MTP 3).
- KV-cache scaling: checkpoint provides no `q` scaling factor (set to `k_scale`); FP8 scaling factor 1.0 for `fp8_e4m3` — benign per the log, worth watching if FP8 attention backends change.
- `gpu_memory_utilization=0.75` leaves 21.52 GiB of free device memory out of the KV cache (vLLM warning at 10:04:14) — deliberate headroom; unsetting it would enlarge the KV pool at the cost of shared-GPU safety.
- Triton JIT compilation during inference (2×): `BuildPrefillChunkMetadataKernel` (10:05:34) and `_sparse_mqa_bf16_split_kernel` (10:07:32) — latency spikes on first use of those shapes; consider extending warmup.
- Unknown-env-var warnings for the `VLLM_ML5_*` recipe variables (fork-only knobs, expected on the unpatched base image front-end) and a trace-context warning when tracing is disabled.

## Key setup gotchas (from Task 01)

1. **`.env` tilde expansion**: `NEMO_HOME=~/…` / `RECIPE_DIR=~/…` in `.env` are exported **literally** by `commonScripts/lib.sh` `load_env()` (no tilde/parameter expansion), so `00_c_setup_fork_and_venv.sh` cloned into a literal `./~/nemochonk/` and failed on the patch path. Fix: use absolute paths in `.env` (or expand `~` in the script). `docker compose` tolerates `~` in its own interpolation, which masked the bug during the image pull.
2. **`nginx-proxy-hostmode` needs a published host port**: the proxy sets `extra_hosts: inference-server:${DGX_IP}` and dials `http://inference-server:8000` with no resolver, shadowing Docker DNS. A compose without a `ports:` mapping returns **502** through `https://spark01/inference/*` while the container itself is healthy (200 on `127.0.0.1:8000`). Fix: publish `"${INFERENCE_SERVER_PORT:-8000}:8000"` on the inference compose (added in Task 01; config validated with `docker compose config`). Never edit nginx/open-webui for this.

## How these numbers were produced

- Runtime config: `docker-compose.yml`, `.env.example`, `serve_wrapper.sh` (values from `${VAR:-default}` defaults / Task 01 bring-up).
- Boot metrics: `grep` on the redacted `01_vllm_boot_log.txt` (weight_utils / default_loader / gpu_worker / kv_cache_utils / core.py lines cited by timestamp above).
- Benchmark: scratch Python script in `/tmp/opencode/bench_task02.py` (key + system CA bundle read inside the script only); results in `/tmp/opencode/bench_task02_results.json`; means recomputed from that JSON. Redaction: `docker logs` dumped via a Python redactor that replaced the exact `INFERENCE_API_KEY` value and `api_key=`/`Bearer`/`HF_TOKEN` patterns, then fail-safe-verified 0 occurrences of the raw key before keeping the file.
