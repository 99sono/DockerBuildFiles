# Qwen4-35B-A3B-NVFP4 + DFlash2 (SGLang, DGX Spark 01) — Performance Report

- **Container:** `qwen4-35b-a3b-sglang-dgx-spark` (hostname `inference-server`, port 8000)
- **Image:** `lmsysorg/sglang@sha256:ee7b5f2e97a68a122f172f26bbb6bc76f7f3e505999f302059364fd4d44eefaf` (day-0 Qwen4 build, SGLang 0.5.24.dev1+gcd1dc28, linux/arm64; image id `sha256:562da78087e2…`, created 2026-12-04)
- **Model:** `RadixArk/Qwen4-35B-A3B-NVFP4` (~47 GB: NVFP4 W4A4 routed experts, FP8 PLE n-gram table, BF16 dense) + `RadixArk/Qwen4-35B-A3B-Dflash2` drafter (5-layer, BF16, 0.8 GB)
- **Branch:** `feature/gemini/sglang-qwen4-dgx-spark` • **Date:** 2026-12-07 • **Log window:** 17:58:47–18:10:29 UTC
- **Full sanitized log dump:** `metadata/2026-12-07/01_sglang_log.txt` (341 lines; 4-layer redaction, password fail-safe passed)
- **Bench scripts (audit artifacts):** `test/sglang_bench.py`, `test/sglang_longprompt_test.py` (pure stdlib; key read from env, never printed)
- **Executive summary:** `metadata/2026-12-07/03_summary_and_conclusions.md`

## Startup

| Stage | Time (UTC) | Notes |
|---|---|---|
| Container start | 17:58:47 | `01_up.sh` |
| server_args logged | 17:59:10 | +23 s (image fix applied first: `<image>` alias dropped from `qwen_vl.py`, as designed) |
| Target weights loaded | 17:59–18:01 | **130.80 s**, 44.02 GB, `modelopt_mixed` / MIXED_PRECISION |
| DFlash2 drafter loaded | 18:01:33 | **4.87 s**, 2.10 GB |
| KV cache allocated | 18:01:38–39 | 596,672 tokens; target K 5.69 GB + V 5.69 GB (bf16); draft K 1.42 + V 1.42 GB |
| CUDA graphs / DFLASH folding | ~18:07:00 | decode graph bs [1,2,3,4]; prefill breakable graphs |
| Uvicorn up / ready | 18:07:14 / 18:07:23 | `max_total_num_tokens=596672`, available GPU mem **30.93 GB** |
| **Total (container → ready)** | **8 m 36 s** | health green at **530 s** (watcher; healthcheck interval 30 s, start_period 600 s) |

## Memory (128 GB unified, `--mem-fraction-static 0.65`)

- Target weights 44.02 GB + drafter 2.10 GB + KV pool 14.22 GB (596,672 tokens bf16) + PLE n-gram table in RAM (`--no-ple-offload-embedding`) + GDN/mamba state.
- KV pool = 596,672 tokens ≈ **2.27×** the 262,144-token context (compose comment claims "4 × 262K"; measured 2.27×).
- 30.93 GB available at ready; no swap pressure observed; `--sleep-on-idle` active.

## DFlash2 speculative decoding (benchmark window 18:07:52–18:08:52, n=24 decode-batch samples)

Block size 8 + block verification + ReplaySSM spec (`--enable-linear-replayssm-spec`); accept-len ceiling ≈ 9.

| Cluster | n | accept len (mean [min–max]) | accept rate (mean [min–max]) | server gen tok/s (mean [max]) |
|---|---|---|---|---|
| Code (+ cache test) | 9 | **5.33 [3.90–6.12]** | **0.62 [0.41–0.73]** | 111.7 [146.3] |
| Prose | 15 | 1.98 [1.73–2.27] | 0.14 [0.10–0.18] | 49.4 [57.4] |

Confirms the recipe's claim: code drafts very well (~5.3/8 accepted), prose is the hard case (~2/8). First sample of the run (gen 5.8 tok/s) is a prefill→decode transition artifact, excluded from interpretation.

## Throughput (single stream; 400 output tokens, temperature 0, thinking OFF — verified: 0 reasoning chunks with `enable_thinking:false`; model thinks BY DEFAULT otherwise)

Client-measured (streamed, `usage.completion_tokens` / decode wall-time), 3 iterations per prompt:

| prompt | TTFT s mean/med/min/max | decode tok/s mean/med/min/max |
|---|---|---|
| code | 0.131 / 0.117 / 0.090 / 0.185 | **133.3 / 130.8 / 128.4 / 140.5** |
| prose | 0.096 / 0.087 / 0.087 / 0.114 | **49.6 / 49.7 / 48.2 / 51.0** |

Long-prompt prefill test (~11,430-token prompt, unique salt = no cache reuse):

- Cold TTFT **3.629 s** → prefill ≈ **3,150 tok/s** (recipe reference: 8K TTFT 1.90 s ≈ 4.3K tok/s implied).
- Exact resends (identical content): TTFT **0.109 / 0.111 s** with `cached_tokens` 11,392/11,420 (99.8%) → **~33× faster** than cold. Level-3 hybrid checkpoints work as designed.
- Anomaly: a request sharing a 99.8% prefix but with a *different suffix* still took 3.721 s despite `cached_tokens` 99.8% — the end-of-prompt GDN/mamba state was not at a cacheable checkpoint, so the prompt was re-run (hypothesis; `--mamba-track-interval 1024` granularity). Exact resends are fast; partial-prefix resends are not.
- Decode at ~11K context: 48.6–57.2 tok/s (EOS-terminated 68–80 token outputs).

Short-prompt (40–64 token) `cached_tokens` was 0 even for identical resends — below the 1024-token mamba checkpoint interval, so no state is checkpointed for tiny prompts. Agent workloads with long histories are the beneficiaries.

## Prefix cache / agent path

- `--enable-cache-report` on: every response carries `usage.prompt_tokens_details.cached_tokens`.
- End-to-end via the usual trio (sglang + open-webui + nginx-proxy-hostmode): `https://localhost/inference/v1/models` → 200 (`qwen4-35b-a3b`, max_model_len 262144); root → open-webui 200.
- `opencode run -m dgx-spark01/qwen4-35b-a3b` → replied `sglang-qwen4-via-nginx route OK`. Existing `~/.config/opencode/opencode.json` entry (262144 ctx / 32768 out, `@ai-sdk/openai-compatible`) needed **no changes**.

## Comparison vs recipe published numbers (sparkDash DecodeBench, prefix cache on, lossless @ 1 user)

| | code | prose |
|---|---|---|
| Recipe published (sojufx, 5 Dec 2026) | 184.9 | 79.5 |
| **This box (client-measured)** | **133.3** | **49.6** |
| Ratio | 72% | 62% |

- Honest gap: our single-stream numbers are below the recipe's published ones. Likely contributors: different prompts (sparkDash's code/prose sets are not published in detail), harness differences (their on-box sparkDash client vs our HTTP-streamed OpenAI call), and machine variance. Server-side gen throughput during our runs peaked at 146.3 tok/s (code) — still under 184.9.
- `fast` profile (MXFP8 dense, 213.4/89.8) was NOT tested — this compose ships lossless only; fast needs a one-time `mx8_convert.py` weight conversion + `--quantization modelopt_mixed`.
- 4-concurrent numbers (recipe: 523.3/194.6) NOT tested — single-stream mission scope.
- Context vs the old path: the repo README notes the same checkpoint on vLLM+MTP is ~3× slower on this hardware; community floor numbers for stock vLLM sit around ~50 tok/s. Our SGLang code decode (133.3 tok/s) is ~2.7× that floor. (vLLM was not re-run for this report — starting it would exceed the unified-memory envelope alongside sglang.)

## Config deltas vs compose defaults

**None.** Every flag ran as shipped (recipe `lossless` profile). The only repo change made during bring-up: added the missing `05_b_dump_logs.sh` (repo-standard sanitized dump script). One operational fix outside the repo: the stale exited `nginx-proxy-hostmode` container (service-label mismatch from a previous compose revision) blocked `01_up.sh`; removed with `docker rm` and recreated via the project's own `01_up.sh`.

## Takeaways

1. The recipe boots clean on spark01 with zero flag changes: healthy in ~9 min, 30.9 GB headroom, KV pool 2.27× context.
2. DFlash2 acceptance is real and workload-shaped: ~5.3/8 (rate 0.62) on code, ~2/8 (0.14) on prose.
3. Prefix caching is the agent superpower — but only for prompts above the 1024-token mamba checkpoint interval, and only for exact resends (partial-prefix resends recompute).
4. Single-stream code decode 133.3 tok/s is a large step up from the vLLM path this box ran before; the published-recipe gap (72%) is worth a follow-up with sparkDash-identical prompts if exact parity matters.
5. Environment note: system `python3` lacks the `openai` package — `04_test_curl.sh` needs `conda run -n env_models python3` on this box (or an equivalent interpreter fix), otherwise it fails at import.
