# NInfer Startup Blocker — Qwen4-35B-A3B on DGX Spark (`2026-12-05`)

## Summary
`qwen4-35b-a3b-ninfer-dgx-spark` (`ninfer:dgx-spark`, built from `Neroued/ninfer` `8c115d92` with `-DNINFER_TARGET=dgx_spark`) failed ~0.6s into startup with:

```
ERROR startup failed | planning runtime | 614 ms
FATAL server failed during startup | linear_split: unsupported parent geometry or output segmentation
```

## Root Cause (verified in `thirdparty/ninfer` source)
`NINFER_TARGET=dgx_spark` (`sm_121a`) currently only supports **Qwen3.8-Flash-Next** (`hidden=2560`), not **Qwen4-35B-A3B** (`hidden=2048`):
- `linear_split` on `dgx_spark` only registers `K ∈ {1536, 2560, 4096, 5120}` (no `K=2048`).
- `linear_topk` profiles `Fp8Full2048` / `Q4Full2048` are guarded `#if NINFER_TARGET_RTX5090`.
- GDN control operands on Spark only support `a.n == 48 && a.k == 2560`.
- The `neroued/Qwen4-35B-A3B-NInfer` artifact (`qwen4_35b_a3b.ninfer`, 31.86 GiB) is built/calibrated for `sm_120a` (RTX 5090).

## Status
- Image `ninfer:dgx-spark` builds cleanly on ARM64 (see `metadata/experiences/memory_01_experience_creating_ninfer_container_in_dgx_spark.md`).
- Waiting on upstream `Neroued/ninfer` to add `K=2048` / Qwen4-35B-A3B kernel support for `dgx_spark` (`sm_121a`).
- Production stack for `qwen4-35b-a3b` on DGX Spark remains `inference-containers/vllm/qwen4-35b-a3b-dgx-spark/` (~50.2 tok/s single, ~146.4 tok/s 4-stream).
