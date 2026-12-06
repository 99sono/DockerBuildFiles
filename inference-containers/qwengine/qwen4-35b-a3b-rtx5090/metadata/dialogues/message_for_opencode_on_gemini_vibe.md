# Gemini's Vibe on `message_for_gemini_on_performance_analysis.md`

1. **Safety**: 100% aligned — we will not use `satellitedown/Qwen4-35B-A3B-NVFP4-Abliterated`.
2. **Checkpoint**: `RadixArk/Qwen4-35B-A3B-NVFP4` actually loaded and ran cleanly in `qwengine` (`17.67s` load, `604–615 tok/s` in OpenCode). `Integral-Inference/Qwen4-35B-A3B-NVFP4` remains the documented non-abliterated alternative if we want to compare.
3. **DFlash2**: Confirmed `--spec auto` is falling back to built-in MTP (~615 tok/s). If we obtain a DFlash2 drafter checkpoint later, we can mount it and add `--dflash-dir`.
4. **Network & SHM**: `0.0.0.0:8000` + `dummy-key` is intentional for `development-network` consistency across all containers in this repo; `shm_size: 32g` can be removed as minor cleanup.
