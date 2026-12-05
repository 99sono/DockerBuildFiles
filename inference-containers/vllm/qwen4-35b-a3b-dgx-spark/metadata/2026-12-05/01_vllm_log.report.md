# vLLM Docker Log Report — `/home/sono99/dev/DockerBuildFiles/inference-containers/vllm/qwen4-35b-a3b-dgx-spark/metadata/2026-12-05/01_vllm_log.txt`

- generated: 2026-12-05 18:31:16
- input lines: 269 | log range: 2026-12-05 17:09:51 → 2026-12-05 17:11:24 (container clock)
- engine samples: 0 | spec samples: 0 | http access: 0 | warnings: 7 | noise families: 113

## 1. Startup

| field | value |
|---|---|
| vLLM version | `0.1.dev26393+gf247de72b` |
| model | `RadixArk/Qwen4-35B-A3B-NVFP4` |
| architecture(s) | `Qwen4MoeForConditionalGeneration`, `Qwen4ExpMTP` |
| non-default args |
  - `model` = RadixArk/Qwen4-35B-A3B-NVFP4
  - `served_model_name` = qwen4-35b-a3b
  - `max_model_len` = 262144
  - `gpu_memory_utilization` = 0.62
  - `kv_cache_dtype` = fp8
  - `max_num_seqs` = 8
  - `spec_method` = mtp
  - `spec_tokens` = 1
  - `reasoning_parser` = qwen4
  - `tool_call_parser` = qwen4
| prefix caching | `True` |
| chunked prefill | `True` |
| dtype | `torch` |
| max model len | 1,048,576 |
| available KV memory | 46.6 GiB |
| GPU KV cache size | 3,605,403 tokens (max concurrency 13.75× for 1,048,576 tok/req) |
| weight-load time | 6.6 s, 1.1 s |
| model load | 24.81 GiB, 11.7 s |
| init engine (profile+KV+warmup) | 65.02 s |
| CUDA-graph capture | 2 s, 0.04 GiB |
| torch threads | 20 → 1 |
| attention block size | 2112 tokens |
| encoder cache budget | 16,384 tokens |

## 2. Requests

_vLLM INFO logs carry no per-request token counts; a request is only visible via its HTTP access line and the engine's `Running` gauge._

### 2.1 Active-serving windows

Consecutive engine samples with `Running > 0` (samples are ~10 s apart).

_no active-serving samples_

### 2.2 HTTP access summary

_no access lines_

## 3. Engine & speculative-decode timeline

One row per 10 s engine sample; the companion SpecDecoding line is joined on the same timestamp (`—` when that interval had no speculation).

| time | prompt t/s | gen t/s | run | wait | KV% | prefix% | acc-len | acc t/s | draft t/s | acc tok | draft tok | pos1 | pos2 | pos3 | draft acc% |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|

## 4. Aggregate statistics

### 4.1 Session & throughput

_not enough data_

### 4.2 Speculative decoding

_no SpecDecoding samples (speculative decoding off)_

### 4.3 KV cache & concurrency

_no engine samples_

## 5. Warnings & errors

### 5.1 JIT compilation during inference

_none_

### 5.2 HTTP failures

_none_

### 5.3 Other warnings (deduped)

| level | count | first seen | message |
|---|---|---|---|
| WARNING | 2 | 17:10:21 | Raising encoder_cache_size from 2048 to 16384 tokens so one image item fits. |
| WARNING | 2 | 17:09:57 | Using a slow tokenizer. This might cause a significant slowdown. Consider using a fast tokenizer instead. |
| WARNING | 2 | 17:10:03 | max_num_scheduled_tokens is set to 2048 based on the speculative decoding settings. This may lead to suboptimal performance. Consider increasing max_num_batched_tokens to accommodate the additional draft token slots, or decrease num_speculative_tokens. |
| WARNING | 1 | 17:10:19 | Draft model Qwen4ExpMTP does not support external multimodal embeddings. Embeddings from the target model will not be passed to the drafter; using text-only draft inputs instead. |

## 6. Recognized noise (counted, not shown)

Repetitive warmup boilerplate, recognized so it doesn't pollute the S7 canary.

| family | count |
|---|---|
| banner-art | 15 |
| cudagraph-capture | 14 |
| load-progress-bar | 11 |
| autotuner | 6 |

Benign one-line `INFO` facts without an individual matcher (67 total), grouped by source file:

| source file | count |
|---|---|
| `utils.py` | 19 |
| `kernel_warmup.py` | 4 |
| `vllm.py` | 4 |
| `kernel.py` | 3 |
| `weight_utils.py` | 3 |
| `base_loader.py` | 2 |
| `compilation.py` | 2 |
| `extensible_kv_cache.py` | 2 |
| `kv_cache_utils.py` | 2 |
| `parallel_state.py` | 2 |
| `qwen4_exp_qsa_warmup.py` | 2 |
| `qwen_gdn_linear_attn.py` | 2 |
| `qwen_vl_triton_warmup.py` | 2 |
| `startup.py` | 2 |
| `base.py` | 1 |
| `breakable_cudagraph.py` | 1 |
| `cache.py` | 1 |
| `cuda.py` | 1 |
| `cutedsl_warmup.py` | 1 |
| `encoder_runner.py` | 1 |
| `gpu_worker.py` | 1 |
| `jit_monitor.py` | 1 |
| `model.py` | 1 |
| `model_runner.py` | 1 |
| `ngram_embedding.py` | 1 |
| `numa_utils.py` | 1 |
| `qwen_triton_warmup.py` | 1 |
| `speculative.py` | 1 |
| `speculator.py` | 1 |
| `topk_topp_sampler.py` | 1 |

## 7. Unrecognized lines (canary)

133 lines did not match any known pattern — inspect these if they look like a real (new) log format:

```
L23: [0;36m(RustFrontend pid=207)[0m [33mWARNING[0m [90m12-05 17:10:03[0m [90m[unsupported.rs:64][0m argument 'enable_auto_tool_choice' currently has no effect in Rust frontend, ignoring
L24: [0;36m(RustFrontend pid=207)[0m [32mINFO[0m [90m12-05 17:10:03[0m [90m[tiktoken.rs:284][0m loading tokenizer with riptoken (BPE file) [3mpath[0m[2m=[0m/root/.cache/huggingface/hub/models--RadixArk--Qwen4-35B-A3B-NVFP4/snapshots/7d83fac3c8f038eebf69d6373e332853fb5001a7/tiktoken.model
L25: [0;36m(RustFrontend pid=207)[0m [32mINFO[0m [90m12-05 17:10:03[0m [90m[hf/mod.rs:84][0m loaded text backend with Hugging Face model files [3mmodel_id[0m[2m=[0m"RadixArk/Qwen4-35B-A3B-NVFP4"
L26: [0;36m(RustFrontend pid=207)[0m [32mINFO[0m [90m12-05 17:10:03[0m [90m[parsers.rs:155][0m using tool parser [3mparser_name[0m[2m=[0m"qwen4"
L27: [0;36m(RustFrontend pid=207)[0m [32mINFO[0m [90m12-05 17:10:03[0m [90m[parsers.rs:177][0m using reasoning parser [3mparser_name[0m[2m=[0m"qwen4"
L28: [0;36m(RustFrontend pid=207)[0m [32mINFO[0m [90m12-05 17:10:03[0m [90m[hf.rs:152][0m loaded chat backend with Hugging Face model files [3mmodel_id[0m[2m=[0m"RadixArk/Qwen4-35B-A3B-NVFP4" [3mmodel_type[0m[2m=[0m"qwen4_moe" [3mrenderer[0m[2m=[0mqwen4
L29: [0;36m(RustFrontend pid=207)[0m [32mINFO[0m [90m12-05 17:10:03[0m [90m[server/src/lib.rs:239][0m resolved coordinator mode [3mengine_count[0m[2m=[0m1 [3mmodel_is_moe[0m[2m=[0mtrue [3mcoordinator_mode[0m[2m=[0mNone
L99: Fetching 24 files:   0%|          | 0/24 [00:00<?, ?it/s]
L101: [transformers] You are using a model of type `qwen4_moe` to instantiate a model of type ``. This may be expected if you are loading a checkpoint that shares a subset of the architecture (e.g., loading a `sam2_video` checkpoint into `Sam2Model`), but is otherwise not supported and can yield errors. Please verify that the checkpoint is compatible with the model you are instantiating.
L102: [transformers] You are using a model of type `qwen4_moe` to instantiate a model of type ``. This may be expected if you are loading a checkpoint that shares a subset of the architecture (e.g., loading a `sam2_video` checkpoint into `Sam2Model`), but is otherwise not supported and can yield errors. Please verify that the checkpoint is compatible with the model you are instantiating.
L119: JIT kernel warmup (2 compile keys):   0%|          | 0/2 [00:00<?, ?kernel/s]
L128: Compiling CuTeDSL kernels:   0%|          | 0/8 [00:00<?, ?it/s]
L169: [0;36m(RustFrontend pid=207)[0m [32mINFO[0m [90m12-05 17:11:24[0m [90m[transport.rs:461][0m bootstrapped engines connected [3mengine_count[0m[2m=[0m1
L170: [0;36m(RustFrontend pid=207)[0m [32mINFO[0m [90m12-05 17:11:24[0m [90m[routes.rs:197][0m Scale-out endpoints are disabled. Restart vllm serve with --enable-scale-out to enable them.
L171: [0;36m(RustFrontend pid=207)[0m [32mINFO[0m [90m12-05 17:11:24[0m [90m[server/src/lib.rs:362][0m starting vLLM server [3mmodel[0m[2m=[0m"qwen4-35b-a3b"
... and 118 more
```
