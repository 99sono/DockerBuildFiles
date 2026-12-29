# spark.cu — Mistral 5 NemoChonk Nano 95B-A7B on DGX Spark (bare-metal)

Serves `mistralai/NemoChonk-Nano-95B-A7B-Preview` (95B-A7B MoE) as
`nemochonk-nano` on a DGX Spark (GB10) with **spark.cu + EAGLE-3**.

## What spark.cu is

`spark.cu` (andginja/spark.cu) is a **bare-metal C++/CUDA 13 engine, NOT Docker**:
no `docker-compose.yml`, no container, no image. The host binary
`${SPARKCU_HOME}/src/build/spark-cu` runs directly on the host and binds
`0.0.0.0:8000` with an OpenAI-compatible API (`/v1/chat/completions`,
`/v1/completions`, `/v1/messages`, `/v1/models`, `/health`, `/metrics`).
Speculative decoding uses an EAGLE-3 drafter (`eagle3_v10_crown.safetensors`,
~210 MB) fetched by `install.sh`, preset `v10-crown`, `--mtp 4 --batch-mtp 8`.

This folder contains only thin wrapper scripts, `.env.example`, this README,
and `metadata/` — no C++ source and no model weights. The engine source
lives in `${SPARKCU_HOME}/src` (installed by `00_a_install_sparkcu.sh`) and
the weights live in the shared HF cache (`~/.cache/huggingface`), never here.

## Host prerequisites

- DGX Spark (GB10, unified memory), **one model at a time** — stop any other
  inference engine (e.g. the vLLM container) before starting spark.cu.
- CUDA 13 toolchain: `nvcc` (13.0 at `/usr/local/cuda-13.0/bin/nvcc`), `g++`, `make`
- `git`, `hf` CLI (in the shared `env_models` conda env, for `00_b`)
- `curl`, `choom` (used by the recipe's `start.sh`)
- **>= 85 GiB `MemAvailable`** — `start.sh` refuses to start below this
  (it checks `/proc/meminfo` and exits). Building/starting while another
  model serves will fail this check.
- `.env` copied from `.env.example` with **absolute paths** —
  `lib.sh load_env` does not expand `~/`, so `SPARKCU_HOME=~/sparkcu`
  would be taken literally.

## Steps

```bash
cd inference-containers/sparkcu/mistral5-nemochonk-nano-dgx-spark
cp .env.example .env          # edit paths if needed (defaults target spark01)
./00_a_install_sparkcu.sh     # clone + build spark.cu (~7 min, single nvcc
                              # target) + download EAGLE-3 drafter, sha256-verified
./00_b_download_model.sh      # pre-download model into ~/.cache/huggingface
./01_up.sh                    # resolve HF cache snapshot, verify params.json,
                              # start spark.cu on :8000 (waits until /v1/models answers)
./04_test_curl.sh             # /health + /v1/models on 127.0.0.1:8000
./05_a_follow_logs.sh         # tail latest log under ${SPARKCU_HOME}/logs/
./02_down.sh                  # stop spark.cu only (nginx/open-webui untouched)
```

Notes:

- `00_a` is safe to re-run (existing clone is reused). Do not re-run it
  while another model is serving: the build is low-parallelism by design.
- `01_up.sh` resolves the newest HF cache snapshot containing `params.json`
  for `INFERENCE_MODEL_REPO` and passes it as `MODEL_DIR`; you never need
  to set `MODEL_DIR` by hand. No re-download if the model is already cached.
- `01_up.sh` prints `ready on :8000 after N s` once `/v1/models` answers
  (measured: 61 s; model load 48.25 s — see `metadata/`).

## Security

**spark.cu has no built-in API-key authentication** ("There is no login on
the port" — `scripts/sparkcu/start.sh`). It binds `0.0.0.0:8000`, and the
nginx proxy route `https://spark01/inference/v1/models` also reaches it
without a key. Keep the Spark on a trusted LAN only; **do not expose
:8000 or the nginx inference route to untrusted networks** without adding
auth in front of it. Do not set `INFERENCE_API_KEY` for this project — it
is ignored.

## Measured speed (2026-12-29, Task 03)

Direct `http://127.0.0.1:8000`, streaming, `temperature: 0`,
`reasoning_effort: low`, `max_tokens: 256`; 1 warmup + 2 measured.
Pure decode = `(completion_tokens − 1) / (last − first token time)`;
effective = `completion_tokens / wall time`. Full detail in
`metadata/2026-12-29/01_performance_summary.md`.

| setup | TTFT (s) | pure decode (tok/s) | effective (tok/s) |
|---|---:|---:|---:|
| **spark.cu + EAGLE-3 (this folder)** | **0.164** | **139.62** (129.16 / 150.07) | **124.64** (115.09 / 134.18) |
| vLLM E32 + MTP 3 (comparison) | 0.316 | 67.6 | 58.6 |

Startup: load 48.25 s, ready 61 s, GPU 54.50 GiB, KV pool 6,291,456 tokens
(max_seq 1,048,576). spark.cu is ~2.07× the vLLM E32 pure-decode rate on
this 2-prompt check.
