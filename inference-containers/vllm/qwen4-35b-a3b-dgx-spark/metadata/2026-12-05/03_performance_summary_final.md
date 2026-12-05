# vLLM Decode Tuning — Introspection Report (2026-12-05)

Companion to `03_vllm_log_final.txt` (raw dump, secret-scrubbed — api_key is already `***` in logs).
Purpose: document what was tried on the vLLM decode path and what was settled, with measured numbers.
All measurements were taken live against the running `vllm/vllm-openai:qwen4` server
(RadixArk/Qwen4-35B-A3B-NVFP4, alias qwen4-35b-a3b), using a streaming curl+python benchmark
( essay prompt, 512-token generations, temperature 0.7, thinking off; single stream x3 + 4-stream aggregate).

## Starting point (per mission)
- CONTEXT profile: disk_offload:true, MTP=1, util 0.62, max_model_len 262144, fp8 KV, max_num_seqs 8,
  prefix caching on. Baseline log summary: ~46.6 tok/s busy avg, peak 54.5 tok/s.
- Measured warm baseline (18:45): single 49.3/50.23/51.05 (mean 50.2), x4 **146.4**.

## Candidates tested (all within the tested-safe range, all on the same box)

### A. SPEED profile — Engram table in RAM (no disk_offload), util 0.68
- Resolves to `cpu_offload=True, disk_offload=False`. KV pool 3,605,403 → 1,543,326 tokens (-57%).
- Benchmark (warm): single 45.5/49.6/48.3 then 50.7/48.1/49.9 (means 47.8 / 49.6); x4 144.5 / 142.2 / 142.9.
- Verdict (measured): decode ~47.5-49.6 vs baseline ~50.2 — within noise, never better; pays 5.3x KV loss.
  Not adopted (matches upstream guidance: CONTEXT is the Spark default).

### B. --max-num-batched-tokens 8192 (vLLM's own suggestion; default auto-cap 2048)
- Confirmed applied in logs (`Chunked prefill is enabled with max_num_batched_tokens=8192`).
- Benchmark (fresh CONTEXT server): single 43.9/44.7/43.5 (mean 44.0); x4 130.9; SPEED+8192: 48.2 / 142.8.
- Verdict: no win, worse on fresh CONTEXT; not adopted. Default remains 2048 (speculative-driven).

### C. CONTEXT + util 0.68 (kept engram on SSD)
- Same as baseline + util 0.62→0.68. KV pool grows 3,302,645 → 4,159,228 tokens (+26%).
- Benchmark (warm): single 47.2/48.35/46.86 then 46.92/48.75/48.54 (means 47.5 / 48.07); x4 141.6 / 143.9.
- Verdict: x4 slightly better than baseline (+~4%), KV +26%, single unchanged — but
  within the same noise band and only ~0.5-1 tok/s better.

## Final decision (per Gemini, 2026-12-05)
- **Settled: CONTEXT profile, util 0.62 (unchanged from baseline).** Per Gemini's STOP note, the
  tuning pass is done — everything was within noise of ~47-50 tok/s single. 0.68 was reverted:
  same ~50 tok/s at 0.62 with 3.3-3.6M KV tokens (vs 4.16M at 0.68, a gain that does not justify the
  extra unified-memory pressure on a box that froze once at 0.75).
- docker-compose.yml and .env are **back to the original CONTEXT profile** (disk_offload:true, util 0.62).
- The running server was stopped (`02_down.sh`) to free the GPU for the NInfer mission.

## What this means operationally
- vLLM decode on GB10 for this model is memory-bandwidth bound (~47-50 tok/s single, ~138-146 aggregate).
  No safe flag in the tuning space closed the gap: engram placement and the batching cap are all neutral.
- The bigger levers (TensorFold ~96.7 lossless / ~109.6 fast, SGLang + DFlash2 ~49.1 single) need a
  different engine — out of scope for this pass.
- Known trap: fresh servers read the SSD-offloaded n-gram table slowly on first pass (~43-44 tok/s),
  converging to ~47-48 warm. Benchmark on a warm server.
- ninfer/ folder in the working tree is untracked and was NOT created or modified by this pass.
