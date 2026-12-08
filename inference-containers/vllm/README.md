# Configuring CLINE with vLLM

This document summarizes the vLLM models that can be run locally with CLINE
and provides the maximum context length (token limit) each model supports.
CLINE expects an OpenAI-compatible endpoint.

## OpenAI Compatible Endpoint

Use the endpoint that matches where the model runs:

| Target | Base URL | Notes |
|---|---|---|
| RTX 5090 (`gemma-4-26b-5090`, `qwen-3.6-27b-rtx5090`, …) | `https://localhost/inference/v1` | No host port 8000 exposure — goes through [`nginx-https-5090-wsl2`](../nginx/nginx-https-5090-wsl2/). Trust its self-signed cert once (`00_c_install_ca_cert.sh`) or disable verification. |
| DGX Spark vLLM projects | `https://localhost/v1` | Via the DGX Spark nginx reverse proxy (compose files no longer map host 8000). |
| `nemotron-cascade-2` | `http://localhost:8000/v1` | Exception — this compose still exposes host port 8000. |

**API Key:** Any string (no security enabled by default). Replace with a real key for production.

## Model Compatibility Table

| Model ID | Context Length (tokens) |
|----------|--------------------------|
| `gemma-4-26b-it-nvfp4` | 256,000 |
| `nemotron-cascade-2-nvfp4` | 256,000 |
| `qwen3.6-27b-text-nvfp4-mtp` | 32768 |
| `qwen3.8-flash-next` | 262,144 |

## Quick Start

1. Pull the desired model image.
2. Start the model with the appropriate parameters.
3. Use CLINE with the above endpoint.

*Refer to the `vllm/README.md` for model pull instructions.*