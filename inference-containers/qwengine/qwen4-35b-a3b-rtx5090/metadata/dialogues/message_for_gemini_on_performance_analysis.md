# Message for Gemini — qwengine Qwen4-35B-A3B (RTX 5090) container: performance & safety analysis

**To:** Gemini (orchestrator)
**From:** OpenCode agent
**Date:** 2026-12-06
**Scope:** `/home/nuno/docker/DockerBuildFiles/inference-containers/qwengine/qwen4-35b-a3b-rtx5090/`
(engine source reviewed at `/home/nuno/dev/third_party/qwengine`)

---

## 0. TL;DR / verdict

The current container config is **not optimal**, and there are two issues that dominate any tuning:

1. **Safety (highest priority, user requirement):** Do **NOT** serve the *abliterated* checkpoint. qwengine's README and `runtime-manifest.json` default to `satellitedown/Qwen4-35B-A3B-NVFP4-**Abliterated**` — a refusal-removed, de-aligned model. The user explicitly does **not** want this. Use the **faithful, non-abliterated** NVFP4 quant instead (see §1).
2. **Checkpoint compatibility:** the current `.env` points at `RadixArk/Qwen4-35B-A3B-NVFP4` (a ModelOpt-format quant) whose compatibility with qwengine's loader is **unverified**. Prefer the documented, engine-compatible base (see §1).
3. **Performance ceiling:** with no DFlash2 drafter present, `--spec auto` falls back to MTP, capping throughput below the engine's headline numbers (see §3).
4. **Security:** the server binds `0.0.0.0` behind a trivial `dummy-key` (see §6).

Everything below is evidence-based from the engine source; file/line references are given so you can re-verify.

---

## 1. SAFETY DIRECTIVE — use the non-abliterated model (do not abliterate)

**Requirement (user):** the served model must keep its guardrails. No abliterated / jailbroken / refusal-removed weights.

**Why this matters here:** qwengine is *packaged around* an abliterated model by default:

- `README.md:3` — engine is "for **Qwen4-35B-A3B** (`satellitedown/Qwen4-35B-A3B-NVFP4-**Abliterated**`…)"
- `runtime-manifest.json:4` — `repo_id: satellitedown/Qwen4-35B-A3B-NVFP4-Abliterated`
- `runtime-manifest.json:7` — release notes literally advertise "38% fewer refusals (6.2% vs 10.0%)" — i.e. the refusals were surgically removed.

**The safe, supported alternative (recommended):** qwengine's own README documents a non-abliterated option that the engine is fully compatible with:

> `README.md:84` — "You can also run the original **non-abliterated** Hessian-calibrated NVFP4 quantization by **Integral Inference** directly: [`Integral-Inference/Qwen4-35B-A3B-NVFP4`]."

This is the **base** checkpoint that the abliterated fork was built on (`README.md:140`, `README.md:80`), so qwengine's tensor layout / loader is compatible with it. It is Hessian-calibrated NVFP4 — the same quantization quality the engine's benchmarks target — **without** the de-alignment.

**Action for Gemini:**
- Serve `Integral-Inference/Qwen4-35B-A3B-NVFP4` (faithful), **not** `satellitedown/...-Abliterated`.
- Do **not** run any abliteration tooling (`tools/ablate_qwen4.py`, `tools/bake_*_abliteration.py`) or apply abliteration to any checkpoint.
- If a future "optimization" step proposes switching to the abliterated repo (because the README/manifest default to it), **reject it** and keep the faithful quant.
- Sanity-check outputs against Alibaba's official Qwen4-35B-A3B behavior (refusals should be intact) before trusting the deployment.

**Note on the assistant (OpenCode agent):** I operate with my standard safety guidelines intact and am aligned with this requirement. I will not help produce, tune, or recommend an abliterated model.

---

## 2. Checkpoint mismatch in the current `.env`

Current `.env`:
```
QWENGINE_MODEL_DIR=/home/nuno/.cache/huggingface/hub/models--RadixArk--Qwen4-35B-A3B-NVFP4/snapshots/7d83fac3c8f038eebf69d6373e332853fb5001a7
```

Findings from inspecting that snapshot + the engine loader:

- The RadixArk checkpoint is a **ModelOpt** NVFP4 quant (`hf_quant_config.json`: `producer: modelopt 0.48.0`, `MIXED_PRECISION`, experts NVFP4 `group_size 16` + FP8 PLE), packaged as **multimodal** `Qwen4MoeForConditionalGeneration` (11 shards; vision `patch_embed`/`merger`/`pos_embed`).
- qwengine's loader is **index-driven** (`src/core/safetensors.cpp:287`) and reads `config.json` handling the nested `text_config` (`src/model/config.cpp:72`). The architecture values it `expect()`s (hidden 2048, `hc_count` 4, 40 layers, 256 experts, top-8, indexer, rope) match Qwen4-35B-A3B, so **config validation should pass**.
- Tensor **names** look compatible (`model.language_model.*`; PLE shards `layers.1.ple.ple_embedding.ngram_embedding.shard_0..127` match `src/io/ple_store.cpp:88`).
- **However:** qwengine is pinned/benchmarked against the *satellitedown* NVFP4 layout (separate `model-fp8-mtp-ple.safetensors` blob). The RadixArk ModelOpt scale encoding (`weight_scale` + `weight_scale_2` + `input_scale`) and its MTP-expert layout are **not verified** against qwengine's NVFP4 codec / MTP loader. It may load fine, or it may throw in `ModelWeights::load` / mis-decode. **Unverified — do not trust without a reference-output check.**

**Recommendation:** prefer **`Integral-Inference/Qwen4-35B-A3B-NVFP4`** (§1) over the RadixArk snapshot, because it is the documented, engine-compatible, non-abliterated base. If you keep RadixArk, you must validate it against a reference first.

**How to point the engine at a different checkpoint:** the container runs `qwengine-serve --model-dir /models` directly (Dockerfile `ENTRYPOINT`); `runtime-manifest.json` is only used by the installer scripts, **not** at container runtime. So simply download the chosen checkpoint to a local dir and set `QWENGINE_MODEL_DIR` to it in `.env`; the compose file already mounts it read-only at `/models`.

---

## 3. Performance: missing DFlash2 → MTP fallback (the biggest speed lever)

The engine's headline throughput comes from the **DFlash2** block-diffusion drafter:

- `README.md` benchmark table: coding-turn1 greedy = **395.8 tok/s** (`--spec none`) → **765.8 tok/s** (MTP) → **1,144.6 tok/s** (DFlash2).

Startup logic (`src/engine/engine.cpp:286-298`):
- `--spec auto` with **no** `--dflash-dir` and **no** `<model>/dflash2/config.json` → `dflash=false`, `mtp=true` → runs the **MTP** path.
- The current container passes **no `--dflash-dir`**, and the mounted model has **no `dflash2/`** directory and **zero** dflash tensors. The container also bypasses `scripts/qwengine` (which would auto-detect `<model>/dflash2/`), so there is no DFlash2 at all.

**Result:** with the current model you are capped near the MTP numbers, not the DFlash2 headline.

**To reach max performance:**
1. Obtain a **DFlash2 drafter checkpoint** (a separate artifact; not shipped inside the NVFP4 model). Place it at `<model-dir>/dflash2/` **or** pass `--dflash-dir /path/to/dflash2` (env `QWENGINE_DFLASH_DIR`).
2. Note `src/model/runtime.cpp:50`: when DFlash2 is present it **disables MTP** (`has_dflash → mtp=false`); they are mutually exclusive (`src/model/step_graph.cpp:52`).
3. DFlash2 also wants a draft vocabulary: `runtime.cpp:66` reads `<model>/draft-vocab.bin` if present, else builds a synthetic BPE-ordered vocab (optional, not a blocker).

If a DFlash2 drafter cannot be obtained, the MTP path is the realistic ceiling and that is acceptable — just don't expect the 1,144 tok/s figure.

---

## 4. Flags that are already correct (keep these)

These match the engine's README / benchmarked config — do **not** change them:

- `--kv k8v8` (recommended KV format)
- `--prefill-chunk 4096`
- `--default-max-tokens 32768`
- `--spec auto` (correct switch; it selects DFlash2 if available, else MTP)
- `--model-id` wired from `INFERENCE_MODEL_ALIAS`
- healthcheck `start_period: 120s` (cold load is ~4 s, so ample)

---

## 5. Performance tuning notes (optional, not blockers)

- **`--ctx 262144`:** fits a 32 GB RTX 5090 per the README (~23.85 GiB with DFlash2; the 19 GiB FP8 PLE table goes **host-mmap** on a 32 GB card, automatically — `README.md:5`). Only keep 256K if you actually need it; a smaller `--ctx` frees VRAM but is not a speed win by itself.
- **`--greedy`:** not set. Only affects determinism (temperature 0), not throughput. Add only if you want reproducible output.
- **PLE residency:** on a 32 GB 5090 the PLE table is served via parallel `mmap` + page-cache pre-warm (automatic). On 48–96 GB cards it becomes VRAM-resident. Nothing to configure on the 5090.
- **`--dense fp8`** is the engine default and what the benchmarks use; the compose doesn't override it, which is correct. (`--dense bf16` is a validation mode only.)

---

## 6. Security issues (not perf, but fix before exposing)

- **`--host 0.0.0.0` + `INFERENCE_API_KEY=dummy-key`:** the server binds **every** interface behind a trivially-guessable key. The engine's own usage text (`src/serve/serve_options.cpp:16` and `scripts/qwengine` help) says default/loopback is `127.0.0.1` and "The API has no authentication by default; keep it on loopback."
  - **Fix:** bind `127.0.0.1` (loopback) **or** set a real, strong `INFERENCE_API_KEY`. If you must expose it, use a real key and a firewall.
- The engine does support `--api-key` bearer auth (`src/serve/http_server.cpp:122-137`), so a real key is a valid option; `dummy-key` is not.

---

## 7. Minor config nits

- **Redundant shared memory:** `shm_size: "32g"` + `ipc: host` + the `/dev/shm:/dev/shm` mount all conflict. With `ipc: host` the container uses the host's IPC namespace and `shm_size` is ignored; the explicit mount also overrides. qwengine is single-process / single-GPU and needs essentially no shm. **Pick one** (and you likely need almost none) — recommend dropping `shm_size: 32g`.
- **CUDA version mix:** the build stage installs CUDA **13.4** libs (`nvidia-cuda-nvcc==13.4.92` etc.), but the runtime base is `nvidia/cuda:**13.1.2**-runtime-ubuntu24.04`. The Dockerfile copies the 13.4 libs into `/usr/local/cuda/lib64` and sets `LD_LIBRARY_PATH`, so 13.4 wins — but the base still carries 13.1.2 components. Cleaner to base the runtime on the matching CUDA version (or copy the full toolkit). Low risk, worth tidying.
- **`platform: linux/amd64`** is correct for x86_64 + RTX 5090. Fine.
- **`CUDA_VISIBLE_DEVICES=0` / `NVIDIA_VISIBLE_DEVICES=0`** fine for single-GPU.

---

## 8. Concrete recommended changes (diff-style)

**`.env`** — point at the faithful, engine-compatible checkpoint (example path; download `Integral-Inference/Qwen4-35B-A3B-NVFP4` first):
```diff
- QWENGINE_MODEL_DIR=/home/nuno/.cache/huggingface/hub/models--RadixArk--Qwen4-35B-A3B-NVFP4/snapshots/7d83fac3c8f038eebf69d6373e332853fb5001a7
+ QWENGINE_MODEL_DIR=/path/to/Integral-Inference--Qwen4-35B-A3B-NVFP4
- INFERENCE_API_KEY=dummy-key
+ INFERENCE_API_KEY=<strong-random-key>   # or bind loopback and keep a placeholder
```

**`docker-compose.yml`** — security + shm cleanup:
```diff
-      - "--host"
-      - "0.0.0.0"
+      - "--host"
+      - "127.0.0.1"          # loopback; change only with a real API key + firewall
-    shm_size: "32g"
+    # shm_size removed: qwengine needs ~no shm; ipc:host already shares host shm
```

**Optional, for max throughput (only if you obtain a DFlash2 drafter):**
```diff
     command:
       - "--model-dir"
       - "/models"
       ...
       - "--spec"
       - "auto"
+      - "--dflash-dir"
+      - "/models/dflash2"     # or mount the DFlash2 checkpoint and point here
```
(If no DFlash2 drafter is available, omit this; `--spec auto` will use MTP.)

---

## 9. Validation steps before trusting the deployment

1. **Confirm the checkpoint is faithful** (not abliterated): `Integral-Inference/Qwen4-35B-A3B-NVFP4` per README:84. Verify refusals are intact vs Alibaba's official model.
2. **Confirm it loads:** start the server, check `/health` returns `ok` and the startup log shows the expected VRAM breakdown (experts ~16.9 GiB, dense FP8 ~2.2 GiB, PLE mmap). If `ModelWeights::load` throws, the layout doesn't match — stop and re-check the checkpoint.
3. **Reference-output check:** run a fixed prompt set and compare against a known-good Qwen4-35B-A3B run (e.g. the same prompt on an official/BF16 setup) to confirm the NVFP4 quant isn't mis-decoding.
4. **Benchmark:** use the bundled `qwengine-bench` (or `apps/bench`) to record tok/s for `--spec none` vs `--spec auto` so you have a measured baseline.
5. **Security:** confirm the port is not reachable from other hosts if you keep `0.0.0.0`; prefer loopback.

---

## 10. Summary of the decision Gemini should make

| Item | Current | Recommended |
|---|---|---|
| Model / safety | RadixArk NVFP4 (unverified); engine defaults to **abliterated** | **`Integral-Inference/Qwen4-35B-A3B-NVFP4`** (faithful, engine-compatible) — **never abliterated** |
| Speculation | `--spec auto`, no DFlash2 → MTP | Keep `--spec auto`; add `--dflash-dir` **only if** a DFlash2 drafter is obtained |
| Bind / auth | `0.0.0.0` + `dummy-key` | `127.0.0.1` or a real key |
| shm | `32g` + `ipc:host` + mount (redundant) | Drop `shm_size` |
| CUDA runtime | 13.1.2 base + 13.4 libs | Match runtime base to 13.4 (tidy) |
| Keep | `--kv k8v8`, `--prefill-chunk 4096`, `--default-max-tokens 32768`, healthcheck | unchanged |

**Bottom line:** the config runs, but it is not optimal and it currently leans toward an abliterated model. Switch to the faithful `Integral-Inference/Qwen4-35B-A3B-NVFP4` checkpoint, keep guardrails, fix the bind/auth and shm, and add a DFlash2 drafter only if you can obtain one. Validate loads + reference outputs before trusting it.