# vLLM Performance Summary — qwen4-35b-a3b-dgx-spark (2026-12-05)

Companion to the generated parser report `01_vllm_log.report.md` (same folder). The parser is built for the older Python-frontend log format and did **not** recognize this Rust-frontend log (S7 canary: 133 unrecognized lines; 0 engine / 0 spec / 0 access samples). Startup facts below are from the parser report and the raw log; **all serving-side numbers were recomputed directly from the raw log** and are labelled as such.

- Input log (read-only): `metadata/2026-12-05/01_vllm_log.txt` (250 physical lines per `wc -l`; 289 logical lines with mixed CRLF/CR/LF terminators; secret-scrubbed)
- Generated report (startup only; do not use for serving figures): `01_vllm_log.report.md`
- Parser count summary printed by the repo script: `lines=269 engines=0 specs=0 access=0 jit=0 warnings=7 noise=113 unrecognized=133`

## Headline

- vLLM **0.1.dev26393+gf247de72b** serving `RadixArk/Qwen4-35B-A3B-NVFP4` (Qwen4MoeForConditionalGeneration + Qwen4ExpMTP draft) as `qwen4-35b-a3b`
- Single-stream traffic, ~13 min window (server ready 17:11:24 → log ends 17:24:34); gateway/spec samples 17:13:14 → 17:24:34 (~11.3 min); 49 gateway samples and 43 spec samples (spacing ~10–90 s, avg ~16 s)
- Avg generation throughput ~37 tok/s over all samples (~46.6 tok/s over busy samples; peak 54.5 tok/s)
- Avg prompt throughput ~92 tok/s over all samples (~102 tok/s busy; peak 827 tok/s)
- MTP: mean acceptance length **1.82** (1.61–2.00); per-position acceptance rate **81.8%** (61.0–100.0%); accepted **8,106** vs drafted **9,912** tokens (81.8% overall); accepted throughput ~18.9 tok/s (peak 25.8), drafted ~23.1 tok/s
- KV cache: ≤1.6% used (mean 0.83%; 1.12% busy) — massive headroom at max_num_seqs=8
- Prefix-cache hit rate: **88.3%** mean over the 12 nonzero samples (max 98.0%); 21.6% over all samples (dominated by 0% intervals)
- Requests: 25 access lines (22× POST 200, 2× GET 200, **1× POST 400**); 1 failure, no server-side errors

## Startup

| fact | value |
|---|---|
| model | RadixArk/Qwen4-35B-A3B-NVFP4 (served as `qwen4-35b-a3b`) |
| architectures | Qwen4MoeForConditionalGeneration (target) + Qwen4ExpMTP (draft) |
| config | max_model_len **262,144** (draft overridden from 1,048,576 → 262,144); max_num_seqs 8; gpu_memory_utilization 0.62; kv_cache_dtype fp8; prefix caching **on**; chunked prefill **on**; MTP speculative (`num_speculative_tokens=1`, `index_share_for_mtp_iteration=True`); Engram **cpu_offload + disk_offload** |
| attention block size | 2,112 tokens (KV lcm block 2,112); layout BLNHC |
| weights | target: 43.66 GiB checkpoint, load 6.58 s; draft: 24.81 GiB, load 1.09 s (both in 11.67 s total) |
| init | engine profile+KV+warmup **65.02 s**; graph capture 2 s (0.04 GiB); JIT kernel warmup 8.54 s; Triton/Qwen4 QSA/GDN warmups |
| KV cache | 46.6 GiB available (45.97 GiB committed, 1,953 blocks); **3,605,403 tokens**; max concurrency 13.75× for a 262,144-token request |
| startup window | first log 17:09:51 → ready 17:11:24 (~93 s) |

Note: the generated report's S1 row `max model len 1,048,576` reflects the *draft* model's pre-override length; the effective serving max is 262,144.

## Session & serving

- Window: ready 17:11:24 → last sample 17:24:34 (~13.2 min); gateway samples 17:13:14 → 17:24:34 (~11.3 min).
- 49 gateway samples: **36 busy (Running=1) / 13 idle (Running=0)** — single-stream, mostly idle gaps.
- Spec samples (43): same range; intervals avg ~16.2 s (min 10 s, max 90 s).
- `Finished` gauge per sample: 0–3; final sample 0.

## Throughput (gateway, log_stats.rs:321)

- Prompt tput: mean **92.2 tok/s** all-samples; **101.9 tok/s** over busy samples; max **826.8 tok/s**.
- Generation tput: mean **36.8 tok/s** all-samples; **46.6 tok/s** over busy samples; max 54.5 tok/s.
- Window totals from spec lines: accepted 8,106 tok / drafted 9,912 tok / verified 9,912 tok over ~11.3 min (~11.9 tok/s mean including idle stretches; instantaneous accepted tput mean 18.9 tok/s).

## MTP speculative decoding (log_stats.rs:352)

- Mean acceptance length **1.818** (min 1.61, max 2.00). With 1 draft token, ≈81.8% of draft tokens accepted.
- Per-position acceptance rate: mean **0.818** (61.0%–100.0%).
- Accepted throughput: mean 18.85 tok/s (max 25.80); drafted throughput: mean 23.05 tok/s (max 29.00).
- Overall acceptance (summed tokens): 8,106 / 9,912 = **81.8%**; verified equals drafted (9,912) as expected for 1 draft token.

## KV cache & prefix cache

- GPU KV cache used (per sample): mean 0.83% (all), 1.12% (busy), max **1.60%**. 1,953 blocks / 45.97 GiB available — far from saturated.
- Prefix-cache hit rate: 88.3% mean over the 12 nonzero samples; max 98.0%; 21.6% over all samples (many intervals report 0.0%).

## Requests & latency (access_log.rs:47)

- 25 access lines, 2 clients: `172.18.0.3` (first 8 lines) and `172.18.0.4` (rest).
- 22× `POST /v1/chat/completions` 200 (latencies 0.8–10,790.8 ms); 2× `GET /v1/models` 200 (0.03–0.07 ms); 1× 400.
- Failure: **1× POST 400** at 17:14:14 (`172.18.0.4:38074`, 0.916 ms) — client-side rejection, no server-side error.
- Latencies: min 0.031 ms, p50 3.8 ms, max 10.79 s (mean 859 ms, skewed by the 3 slow requests).
- The three clearly-slow access lines are the only real generations in the window: **2.22 s** (17:13:07), **7.73 s** (17:13:16) and **10.79 s** (17:13:37); the rest are sub-10 ms probes/streaming first-chunks plus one 624 ms line.

## Warnings of note

- `max_num_scheduled_tokens` set to 2048 (speculative-driven) — may underutilize; consider raising `max_num_batched_tokens` or reducing `num_speculative_tokens`.
- Slow tokenizer (both processes) — consider a fast tokenizer.
- `Qwen4ExpMTP` draft does not support external multimodal embeddings — text-only draft inputs.
- Encoder cache raised 2048 → 16,384 tokens (2×) — benign.
- Rust frontend: `enable_auto_tool_choice` is not supported and is **ignored** (1×).
- Draft max model len overridden 1,048,576 → 262,144 (benign); breakable CUDA graph auto-enabled; Triton JIT during inference: none.
- No JIT-compiles-during-inference, no HTTP 5xx, no Triton/JIT errors.

## Anomalies & headroom

- **Single-stream, massively underutilized**: single request in flight at all times (Running=1), KV ≤1.6%, prefix-cache hit ~88% when nonzero. This is a single-client smoke/benchmark, not a load test — do not read the throughput numbers as production capacity.
- Generation tput (~47 t/s busy) is low in *rate* but the window includes long idle gaps; ~36% of the samples are Running=0.
- Acceptance length 1.8 with a 1.0-token MTP draft is modest; the 61.0% per-position rate on one sample (17:15:44) coincides with a 98.0% prefix-hit interval — worth watching under real multi-request load.
- Prompt tput spike (826.8 tok/s, 17:15:04 / 17:21:54) comes from short prompt bursts, not sustained ingest.
- Access-log latencies split sharply into ~3 real generations (seconds) and many <10 ms probes — treat latency stats as probe-dominated.
- The parser cannot digest this Rust-frontend log format (S7 canary grew to 133 lines: 128 RustFrontend + 2 transformers + fetch/JIT/CuTeDSL progress bars). If the report is regenerated after a parser fix, treat its serving sections as authoritative.

## How these numbers were produced

- Startup facts: from `01_vllm_log.report.md` (S1) verified against the raw log.
- Serving numbers: computed directly from raw lines via `grep`/Python on a scratch script (not committed) — access lines (`access_log.rs:47`), gateway samples (`log_stats.rs:321`), spec samples (`log_stats.rs:352`), with ANSI codes stripped. Counts verified with `grep -c`: 25 access / 49 gateway / 43 spec / 0 JIT.
