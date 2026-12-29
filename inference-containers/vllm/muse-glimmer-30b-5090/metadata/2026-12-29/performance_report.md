# Muse Glimmer 1.5 30B (NVFP4 + DFlash2) — RTX 5090 Performance Report

- **Date:** 2026-12-29
- **Hardware:** NVIDIA RTX 5090 (32 GB GDDR7, Blackwell SM120, WSL2)
- **Image:** `vllm/vllm-openai:muse-glimmer-15`
- **Network / Proxy:** Behind `nginx-https-5090-wsl2` (`https://ryzen9-5090-nuno/inference/v1` -> `http://inference-server:8000`, no host port `8000` exposed)
- **Logs:** [vllm_logs.txt](vllm_logs.txt)

## Key Configuration

- `--linear-backend cutlass` (avoids `HummingNvFp4LinearKernel` `aten::empty` dispatcher crash on SM120; uses `FlashInferCuteDslNvFp4W4A16LinearKernel` / `CutlassNvFp4LinearKernel` / `FlashInferCutlassMxfp8LinearKernel` and keeps full vision enabled)
- `--kv-cache-dtype fp8` (`torch.float8_e4m3fn`, `FLASHINFER`, `decode_backend=xqa`)
- `--gpu-memory-utilization 0.88`
- `--max-model-len 262144`
- `--max-num-seqs 4`
- `--max-num-batched-tokens 8192`
- `--limit-mm-per-prompt '{"image":1,"video":0}'`
- **Removed** `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True` (caused `CUDA_ERROR_OUT_OF_MEMORY` from `cuMemSetAccess` on WSL2 despite ~31.3 GiB free VRAM)
- **DFlash-2 speculative decoding:** `meta-models/Muse-Glimmer-1.5-30B-NVFP4-assistant`, `num_speculative_tokens: 15`, adaptive schedule `[[1,7,15],[8,31,7],[32,128,3]]`

## Startup & Memory

- **Model load:** `18.46 GiB` (`25.0s`)
- **Vision encoder cache profiling:** passed (`8192` tokens, `0.1 GiB`)
- **Available KV cache memory:** `7.39 GiB`
- **JIT kernel warmup:** `13.70s` + FlashInfer `bf16_fp4_cute_dsl_gemm` autotuning + one-time `spec_q_seq_len_*` XQA JIT builds
- **CUDA graphs:** `19/19` `PIECEWISE` (breakable CUDA graph enabled)
- **Total cold start to healthy:** ~8 minutes (subsequent starts faster with cached JIT/autotune artifacts)

## Smoke Test Throughput (over HTTPS via nginx)

- **Endpoint:** `POST https://ryzen9-5090-nuno/inference/v1/chat/completions`
- **Prompt / Output:** `170` prompt tokens, `256` completion tokens (`253` reasoning tokens)
- **Elapsed:** `1.01s`
- **Effective throughput (incl. TTFT):** **253.7 tok/s**
- **Reasoning parser (`muse_glimmer`):** verified — reasoning routed cleanly to `message.reasoning`
- **OpenCode test note:** Returned `401 Unauthorized` from vLLM because `inference-containers/vllm/muse-glimmer-30b-5090/.env` does not exist yet, so vLLM used the 9-char default `--api-key` instead of the 43-char key configured in `~/.config/opencode/opencode.json`.
