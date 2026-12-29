# spark.cu Performance Summary — mistral5-nemochonk-nano-dgx-spark (2026-12-29)

Captured from Task 03 (see `AGENT_HEARTBEAT_task03.md` in
`~/dev/deleteMe/sub-agent-tasks/`). No container was stopped or restarted
for this file; the running spark.cu server was left untouched.

- Engine: **spark.cu** (andginja/spark.cu @ `81b3420`, bare-metal C++/CUDA 13,
  built into `~/sparkcu`) + **EAGLE-3** drafter
  `andginja/Mistral-5-Nano-95B-A7B-EAGLE3-3Tap/eagle3_v10_crown.safetensors`
  (~210 MB, revision `e325da65`, sha256 verified)
- Model: `mistralai/NemoChonk-Nano-95B-A7B-Preview` → alias `nemochonk-nano`,
  served from the existing HF cache snapshot `001e8a39…` (params.json +
  symlinked blobs, 63.33 GB resolved) — **no base-model re-download**
- Entry: `MODEL_DIR=<HF snapshot> scripts/sparkcu/start.sh` (preset
  `v10-crown`, `--mtp 4 --batch-mtp 8`, `--w1-bitplane-inplace`,
  `--no-global-sam`, memguard 10 GiB floor); binds `0.0.0.0:8000`

## Headline

- Model load: **48.25 s**; `ready on :8000 after 61 s`
- GPU: **54.50 GiB** (unified memory; host RSS only ~1.1 GiB)
- KV pool: **6,291,456 tokens** (98,304 pages × 64, 34.80 GiB), `max_seq`
  1,048,576, `prefix_slots` 32 — server warns at most 6 full-length
  sequences fit (6,291,456 < 8 × 1,048,576)
- Streaming benchmark (1 warmup + 2 measured, `temperature: 0`,
  `reasoning_effort: low`, `max_tokens: 256`): TTFT **0.164 s**,
  pure decode **139.62 tok/s** (129.16 / 150.07), effective **124.64 tok/s**
  (115.09 / 134.18)
- vs vLLM E32 (Task 02): pure decode **67.6 tok/s**, TTFT **0.316 s**,
  effective 58.6 tok/s — spark.cu is ~2.07× pure decode, ~1.93× TTFT

## Startup

| fact | value |
|---|---|
| install (clone @ `81b3420` + build + drafter) | 11:44:26 → 11:51, no errors/warnings; single `nvcc` target, `sm_121a`, `-O3` → `~/sparkcu/src/build/spark-cu` (18 MB) |
| start → ready | 11:52:56 → `ready on :8000 after 61 s` |
| load line | `[NemoChonkEngine] Loaded in 48.25 s \| GPU=54.50 GiB \| KV Pool=6291456 tok (98304 pages x 64, 34.80 GiB) \| max_seq=1048576 \| prefix_slots=32` |
| weights | 58.938 GiB / 60,861 tensors, 44/44 blocks; EAGLE-3 3-tap overlay (26 tensors) + MTP-3 drafter |
| MemAvailable | 117 GiB after vLLM stop → 57 GiB after ready (memguard floor 59,043 MB, no KILL) |
| host prereqs verified | CUDA 13.0.88, g++ 13.3.0, git 2.43.0, `hf` 1.21.0, make, `choom` |

## Streaming benchmark (measured)

Method: direct `http://127.0.0.1:8000/v1/chat/completions`, `stream: true`,
`temperature: 0`, `reasoning_effort: low`, `max_tokens: 256`, model
`nemochonk-nano`, no auth header (spark.cu has none). Definitions match
the recipe's `bench_sweep.py`: TTFT = first `reasoning`/`content` delta;
pure decode = `(completion_tokens − 1) / (t_end − t_first)`;
effective = `completion_tokens / wall`. Raw results:
`/tmp/opencode/bench_task03_results.json` (scratch, not committed).

| run | TTFT (s) | pure decode (tok/s) | effective (tok/s) | completion tokens |
|---|---:|---:|---:|---:|
| warmup | 0.117 | 121.03 | 113.60 | 201 |
| measured-1 (reasoning) | 0.170 | 129.16 | 115.09 | 171 |
| measured-2 (coding) | 0.158 | 150.07 | 134.18 | 192 |
| **mean (measured, n=2)** | **0.164** | **139.62** | **124.64** | — |

Caveats: only **2 measured prompts**, both short and reasoning-dominated.
Reasoning streams under **both** `delta.reasoning` and
`delta.reasoning_content` with identical values in the same chunk — count
each chunk once and take TTFT from the first chunk bearing either key
(or TTFT/decode is miscounted). Usage has no
`completion_tokens_details.reasoning_tokens` (null).

## Comparison vs vLLM E32 (Task 02)

| setup | TTFT (s) | pure decode (tok/s) | effective (tok/s) |
|---|---:|---:|---:|
| **spark.cu + EAGLE-3 (Task 03)** | **0.164** | **139.62** (129.16 / 150.07) | **124.64** (115.09 / 134.18) |
| vLLM E32 + MTP 3 (Task 02) | 0.316 | 67.6 (55.93–79.26) | 58.6 (50.10–67.00) |

Assessment: spark.cu + EAGLE-3 is ~2.07× the measured vLLM E32 pure-decode
rate and ~1.93× faster TTFT on this 2-prompt quick check; this is
consistent with tonyd2wild's published 30-prompt sweep (126.7 tok/s decode
median, 0.20 s TTFT median at 1 user). Read the vLLM number as the vLLM
ceiling, not the model's.

## Warnings of note

- No API-key auth: `start.sh` binds `0.0.0.0:8000` unauthenticated, and
  `https://spark01/inference/v1/models` returned HTTP 200 with no key
  (host process, so nginx's host-IP:8000 route reaches it directly).
  Trusted LAN only.
- KV pool 6,291,456 < 8 × 1,048,576: at most 6 full-length sequences.
- `start.sh` requires >= 85 GiB MemAvailable and refuses to start otherwise
  — stop the vLLM container (one model at a time on GB10) before `01_up.sh`.
