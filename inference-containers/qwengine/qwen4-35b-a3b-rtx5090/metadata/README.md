# Metadata & Performance Summary — Qwen4-35B-A3B NVFP4 (`qwengine`, RTX 5090)

- **Checkpoint**: `RadixArk/Qwen4-35B-A3B-NVFP4` (non-abliterated, faithful ModelOpt NVFP4 quant)
- **Image**: `qwengine:latest` (built from `/home/nuno/dev/third_party/qwengine` with CUDA `13.4.92`, `sm_120a`)
- **Startup**:
  - Weight load: `17.67s` (`dense 2.26 GiB`, `experts 16.88 GiB`, `mtp 0.42 GiB`, `embed 0.95 GiB`)
  - Runtime ready: `18.5s` (`19.61 GiB` weights + `4.42 GiB` state/ws, `PLE mmap 19.07 GiB`)
  - Warmup: `0.70s`
- **Configuration**: `--ctx 262144`, `--kv k8v8`, `--prefill-chunk 4096`, `--spec auto` (MTP), `--default-max-tokens 32768`
- **Observed Throughput**:
  - `04_test_curl.sh`: `4,377` completion tokens in `10s` (~437 tok/s end-to-end)
  - OpenCode sessions: `604.0–615.5 tok/s`
- **Conclusions**:
  - `RadixArk/Qwen4-35B-A3B-NVFP4` loads and runs cleanly on `qwengine`.
  - Staying on non-abliterated weights (`RadixArk` or `Integral-Inference`) preserves safety guardrails.
  - `--spec auto` currently uses built-in MTP; adding a DFlash2 drafter (`--dflash-dir`) is the main remaining lever for ~1,100+ tok/s.
