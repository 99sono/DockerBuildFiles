# Qwen4-35B-A3B NVFP4 — qwengine (RTX 5090)

Dockerized [qwengine](https://github.com/satellitedown/qwengine) C++20/CUDA 13.4 inference server targeting **RTX 5090 (`sm_120a`, 32 GB VRAM)**.

## References
- **Engine**: https://github.com/satellitedown/qwengine (local checkout: `/home/nuno/dev/third_party/qwengine`)
- **Model**: `RadixArk/Qwen4-35B-A3B-NVFP4` (mounted read-only via `QWENGINE_MODEL_DIR` in `.env`)

## How the Docker Image Is Built
`scripts/install.sh` in `qwengine` requires `nvidia-smi` and a Blackwell GPU at build time, so [Dockerfile](Dockerfile) uses a GPU-less multi-stage build:
1. **Build stage (`ubuntu:24.04`)**: Installs `uv`, `cmake==4.4.4`, `ninja==1.13.2`, and the CUDA `13.4.92` toolkit (`nvidia-cuda-nvcc`, `nvidia-cublas==13.8.0.4`, etc.), then builds `cmake --preset release` (`sm_120a`).
2. **Runtime stage (`nvidia/cuda:13.1.2-runtime-ubuntu24.04`)**: Copies `qwengine-serve`, `qwengine-bench`, and the CUDA 13.4 runtime libraries.

## Runtime Configuration
- **Port**: `8000` — **container-internal only** on `development-network`. The compose file no longer maps a host port; clients reach the server through the HTTPS reverse proxy [`nginx-https-5090-wsl2`](../../nginx/nginx-https-5090-wsl2/) at `https://localhost/inference/v1` (host `:443` → `/inference/...` → `inference-server:8000`).
- **Context**: `262144` (256K) with `--kv k8v8`, `--prefill-chunk 4096`, `--spec auto` (MTP), `--default-max-tokens 32768`

## Scripts
- `00_a_build_image.sh`: Build `qwengine:latest`
- `01_up.sh`: Start `qwen4-35b-a3b-qwengine-5090`
- `02_down.sh`: Stop container
- `04_test_curl.sh`: Run `commonScripts/test_client.py` (uses `testSGLangQwen` conda env). Base URL comes from `INFERENCE_SERVER_URL` in `.env` — set it to `https://localhost/inference/v1`; trust the self-signed cert once via the nginx project's `00_c_install_ca_cert.sh`.
- `05_a_follow_logs.sh`: Follow container logs
