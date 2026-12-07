# Lessons learned — getting SGLang Qwen4-35B-A3B-NVFP4 + DFlash2 running on DGX Spark

**Date:** 2026-12-07 • **Scope:** bring-up, cache-as-source-of-truth migration, cleanup.
This is an index of durable lessons, not a transcript — raw data lives in `01`–`05` of
this folder, the operational contract in `../../README.md`. The cross-project distillation
of §1 lives in the OpenCode skill `memory-weights-from-hf-cache`.

## 1. Model source: the shared HF cache beats project-local weight folders

- The upstream recipe's `start.sh` mounts two pre-downloaded local dirs (~48 GB) and
  points SGLang at `/models/target` + `/models/draft`. That is a launcher convention,
  not an SGLang requirement — on a box with a shared `~/.cache/huggingface` it is pure
  duplication.
- Adopted pattern: mount the shared cache (`$HOME/.cache/huggingface:/root/.cache/huggingface`),
  pass **repo ids** (`RadixArk/Qwen4-35B-A3B-NVFP4`, `RadixArk/Qwen4-35B-A3B-Dflash2`) to
  `--model-path` / `--speculative-draft-model-path`, and set `HF_HUB_OFFLINE=1`.
  The env var — not the mount style — is the real runtime-download guard.
- Validated airtight: booted healthy from the cache with the local `~/qwen4` weight dir
  renamed away (zero downloads). The 44 GB local duplicate and 39 orphan cache blobs
  (~15 GB) were then deleted → **~59 GB reclaimed**, df 34%→32%. The cache is the only copy.
- `00_b_download_model.sh` populates the cache up front (resumable; no-op when complete).
  Rule: **never re-download what is already on disk** — HF rate-limits.

### Cache failure modes actually hit

| failure | symptom | remedy |
|---|---|---|
| Corrupt `refs/main` | offline repo-id resolve fails loudly (`LocalEntryNotFoundError`) — ref pointed at an incomplete snapshot from a rate-limited Dec-4 download | point `refs/main` at the complete snapshot (keep a backup) |
| Hollow cache entry | `refs/main` present but zero snapshot files | materialize the snapshot with hardlinks from existing local weights (zero disk, zero network) |
| Orphan blobs | ~15 GB unreferenced blobs from failed downloads | prune — but detect references with a **full recursive find**; a shallow maxdepth-1 scan undercounted (30 vs 35) and risked deleting live blobs |
| Root-owned junk | `models--…rootowned-bak/` (1.6 GB, root:root), unreadable `trees/*.json` | needs user sudo — plan for it |
| Hardlink confusion | local weight dirs were hardlinks into the cache | deleting a local hardlink drops only the link — cache blobs survive (verified). Check inode/link counts **before** deleting anything |

### Mount-nesting gotcha

- The JIT/compile cache mounts at `/root/.cache`, the HF cache at
  `/root/.cache/huggingface`. Docker mounts deeper paths last, so the HF mount wins for
  the nested path — keep the HF cache strictly deeper than any sibling cache mount.

## 2. Engine bring-up

- The recipe's `lossless` flag set ran **unmodified** — zero flag changes; the day-0 image
  (pinned by digest) is validated for this checkpoint on GB10.
- SGLang fails hard on unrecognized flags: a failed start after editing `command:` means a
  flag name is wrong for that image tag. Do not bump the pinned digest casually.
- First boot is ~8.5 min container→ready (weights 130.8 s / 44.02 GB, drafter 4.9 s, JIT,
  CUDA-graph capture). The healthcheck `start_period: 600s` is not slack — it is required.
- **Draft KV cache must stay bf16**: FP4 draft KV fails during CUDA-graph capture
  (RadixArk's card). Do not "optimize" this.
- `--mem-fraction-static 0.65` is the validated ceiling on 128 GB unified memory (no swap
  headroom); 0.75-class values can freeze the whole Spark. Measured KV pool: 596,672
  tokens = 2.27× the 262K context (the compose comment's "4 × 262K" is optimistic).

## 3. Behavior worth knowing

- **DFlash2 acceptance is workload-shaped**: code ~5.3/8 accepted (rate 0.62), prose ~2/8
  (0.14). Agent/coding workloads reap most of the speculation benefit.
- **Prefix-cache granularity**: prompts shorter than `--mamba-track-interval` (1024) get
  no state checkpoint (identical tiny resends show `cached_tokens: 0`); exact resends of
  long prompts are ~33× faster, but partial-prefix resends (shared prefix, different
  suffix) recompute despite reporting 99.8% cached.
- **Thinking is ON by default** for this checkpoint. Disable per request with
  `chat_template_kwargs: {"enable_thinking": false}`; `--enable-strict-thinking` makes
  per-request `thinking_budget` enforceable.
- **Do not run agents at temperature 0** — greedy decoding gets stuck repeating the same
  tool call. Recipe's agent screen: temp 0.6, top_p 0.95, 8K thinking budget. Add a
  client-side step/repeat limit; the model never gives up on an impossible task by itself.
- The `<image>` literal-text alias breaks image turns in agent chats →
  `scripts/sglang_image_fix.py` runs at every container start (idempotent).

## 4. Environment / ops gotchas (spark01)

- System `python3` lacks `openai` → run clients via `conda run -n env_models python3`
  (or raw curl). Machine-specific, not a repo bug.
- A stale exited container with a mismatched service label (previous nginx revision)
  blocked `01_up.sh` → `docker rm` + recreate via the project's own script.
- The vLLM and SGLang paths cannot coexist on this box (same host port 8000 +
  `hostname: inference-server`) — swapping engines is down/up, not side-by-side.
- An unidentified monitor polls `GET /v1/models` unauthenticated ~1/35 s (142×401 in a
  1h21m window) — harmless noise; do not mistake it for an attack.

## 5. Security hygiene (carried forward)

- **Never `set -x` around secret-bearing commands.** A traced background shell once
  echoed `INFERENCE_API_KEY` into a transcript. Keys are passed via command substitution
  without tracing; `.env` is never committed; log dumps use the 4-layer redaction in
  `commonScripts/lib.sh` with a fail-safe that deletes the dump on any leak.
- `dummy-key` is effectively no auth; the intended client path is the nginx proxy. See
  the README security note before exposing the box. Owner decision 2026-12-07: keep the
  current key (low exposure surface; machines are off at night).

## Where this knowledge lives now

- This file + `../../README.md` — in-repo, project-scoped.
- OpenCode skill `memory-weights-from-hf-cache` (`~/.config/opencode/skills/`) —
  cross-project, machine-scoped: the §1 lesson distilled for future sessions.