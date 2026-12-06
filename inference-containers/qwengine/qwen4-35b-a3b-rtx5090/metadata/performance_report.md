# Qwen4-35B-A3B (qwengine) — Performance Report

- **Container:** `qwen4-35b-a3b-qwengine-5090` (RTX 5090, healthy)
- **Log window:** 2026-12-06 11:47 – 12:04 (~17 min, 42 requests)
- **Full logs:** `qwengine_logs.txt` (same folder)

## Startup timings

| Stage | Time |
|---|---|
| Model load (dense 2.26 GiB, experts 16.88 GiB, mtp 0.42 GiB, embed 0.95 GiB) | **17.67 s** |
| Runtime ready (incl. draft head 32,768 rows / 64 MiB) | 18.5 s |
| Engine ready | **18.9 s** |
| Warmup | 0.70 s |
| **Total to serving** | **~19.6 s** |

## VRAM / PLE usage

| Component | Size |
|---|---|
| Dense weights (fp8) | 2.32 GiB |
| Experts (NVFP4) | 17.30 GiB |
| KV/state | 3.02 GiB |
| Workspace | 1.41 GiB |
| **VRAM total** | **19.61 GiB weights + 4.42 GiB state/ws ≈ 24.0 GiB** |
| PLE | **19.07 GiB, mmap** (not resident VRAM) |

Config: ctx 262,144 · chunk 4,096 · kv k8v8 · dense fp8 · MTP on. Fits comfortably on a 32 GiB 5090.

## Throughput

**Prefill** (cold, fresh prompts):
- 46,251-tok prompt: 3.59 s → **~12,900 tok/s**
- 7,180-tok prompt: 0.49 s → ~14,600 tok/s
- Rolling stats windows peaked at **9,250 tok/s**
- Prompt reuse is very effective: most later requests reused 95–100% of the prompt (ttft 0.04–0.55 s)

**Decode** (per-request, MTP speculative):
- Mean **626 tok/s**, median ~599, range **425–956 tok/s**
- Stats windows: mean ~351, max 594 tok/s (windows mix prefill stalls in)
- Speculative acceptance: **28,273 / 49,677 = 56.9%** draft tokens accepted
- Longest observed: 5,714 tok in 10.3 s (req 28, ~562 tok/s)

**Other:** ~3.63 M PLE lookups over the window; `waiting` stayed 0–1 (no queueing).

## Takeaways

- Startup ~19 s is fast; ~24 GiB VRAM footprint leaves headroom on the 5090.
- Decode sustains ~550–600 tok/s on long agentic turns; short turns hit 800–950 tok/s.
- Cold prefill ~13–15k tok/s; prefix caching makes repeat turns near-instant (ttft < 0.3 s).
