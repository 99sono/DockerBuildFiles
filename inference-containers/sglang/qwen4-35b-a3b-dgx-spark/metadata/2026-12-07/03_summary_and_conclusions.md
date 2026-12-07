# Qwen4-35B-A3B-NVFP4 + DFlash2 on DGX Spark 01 — Summary & General Conclusions

**Date:** 2026-12-07 • **Branch:** `feature/gemini/sglang-qwen4-dgx-spark` • **Detailed data:** `02_performance_report.md` • **Raw log:** `01_sglang_log.txt`

## TL;DR

The sojufx SGLang recipe (NVFP4 target + DFlash2 drafter, `lossless` profile) boots on spark01
with **zero flag changes** and delivers **133.3 tok/s code / 49.6 tok/s prose** single-stream —
roughly 2.7× the ~50 tok/s floor of the vLLM path this box ran before, at 72%/62% of the
recipe's published sparkDash numbers. Speculative decoding and prefix caching both behave exactly
as the recipe claims, with two new findings worth remembering (below).

## Key data at a glance

| Dimension | Measured on spark01 |
|---|---|
| Startup | 8 m 36 s container→ready; health green at 530 s; target weights 130.8 s (44.02 GB); drafter 4.9 s (2.10 GB) |
| Memory | KV pool 596,672 tokens (2.27× the 262K context); 30.93 GB headroom at ready; `mem-fraction-static 0.65` |
| Decode (400 tok, temp 0, thinking off) | **code 133.3 tok/s** (128.4–140.5) • **prose 49.6 tok/s** (48.2–51.0) |
| Prefill (~11.4K-token prompt, cold) | TTFT 3.63 s → ~3,150 tok/s |
| DFlash2 acceptance (block 8, ceiling ~9) | code: accept-len 5.33, rate 0.62 • prose: accept-len 1.98, rate 0.14 |
| Prefix cache (exact resend, 11.4K) | TTFT 0.11 s = **33× faster** than cold; 99.8% `cached_tokens` |
| vs recipe published (lossless @1) | code 72% (133.3 vs 184.9) • prose 62% (49.6 vs 79.5) |
| Agent path | `opencode run -m dgx-spark01/qwen4-35b-a3b` via nginx: OK; trio (sglang + open-webui + nginx) verified |

## General conclusions

1. **The recipe is production-ready as shipped.** Every lossless-profile flag ran unmodified; the
   day-0 image is validated for this checkpoint on GB10. The only bring-up friction was environmental
   (stale nginx container name; system python lacking `openai`), not engine- or flag-related.
2. **DFlash2 acceptance is workload-shaped, confirming the recipe.** Code gets ~5.3 of 8 draft tokens
   accepted (rate 0.62); prose only ~2.0 (0.14). Agent/coding workloads reap most of the speculation
   benefit; chatty prose generation benefits least.
3. **Prefix caching is the agent superpower — but with two granularity caveats we measured:**
   (a) prompts shorter than the 1024-token `--mamba-track-interval` get **no state checkpoint**
   (identical tiny resends show `cached_tokens: 0`); (b) a request sharing a long prefix but ending
   in a *different* suffix reports a 99.8% cache hit yet still recomputes (end-of-prompt GDN/mamba
   state not at a checkpoint — hypothesis). Exact resends of long prompts are where the 33× win lives.
4. **The published-recipe gap (72%/62%) is honest and probably benign.** Candidate causes: unknown
   sparkDash prompt sets, harness differences (their on-box client vs our HTTP-streamed OpenAI call),
   machine variance. Server-side gen throughput peaked at 146.3 tok/s (code) — still under their 184.9.
   Not alarming for interactive use; worth a sparkDash-identical-prompt follow-up if exact parity matters.
5. **Thinking is ON by default** for this checkpoint (verified: 10 reasoning chunks without kwargs,
   0 with `enable_thinking:false`). Benchmarks and latency-sensitive paths should disable it
   explicitly; the server's `--enable-strict-thinking` makes per-request budgets enforceable.
6. **vLLM-vs-SGLang on this box:** the old vLLM+MTP path (~50 tok/s community floor; README says ~3×
   slower than this recipe) is now clearly obsolete for daily use. The two cannot coexist (same host
   port 8000 + `inference-server` hostname) — swapping engines means down/up, not side-by-side.

## Recommendations / follow-ups

- Run sparkDash-identical prompts (or sparkDash itself) to chase the 184.9/79.5 parity numbers.
- A 4-concurrent test (recipe: 523.3/194.6) would complete the comparison table.
- The optional `fast` profile (MXFP8 dense, 213.4/89.8) needs a one-time weight conversion +
  `--quantization modelopt_mixed`; quality tied lossless on the recipe's 488-prompt screen.
- Fix `04_test_curl.sh` invocation on spark01 (use `conda run -n env_models python3`) or add the
  `openai` package to the system python, so the repo-standard smoke test works bare.
- An SGLang log parser (mirroring `vllm/log-parser/` and `ninfer/log-parser/`) is being prototyped
  by a delegated worker on this very server — its outcome doubles as a stability test.
