# SGLang log report — `inference-containers/sglang/qwen4-35b-a3b-dgx-spark/metadata/2026-12-07/01_sglang_log.txt`

_Parsed 2026-12-07 20:19 by parse_docker_log.py — single pass, pure stdlib; 341 non-empty of 341 lines routed to exactly one bucket._

## S1 · Startup timeline

| time (UTC) | stage | detail |
|---|---|---|
| — | image fix applied | /sgl-workspace/sglang/python/sglang/srt/multimodal/processors/qwen_vl.py |
| 17:59:06 | GPU memory probe | total 124546 MiB |
| 17:59:10 | server_args logged | selected keys extracted (S1) |
| 17:59:15 | init parallel begin |  |
| 17:59:15 | init parallel ends | elapsed 0.26 s |
| 17:59:16 | weight load begin | avail mem 113.54 GB |
| 18:01:27 | weight load end (target) | 44.02 GB in 130.80 s, avail 69.52 GB |
| 18:01:28 | weight load begin | avail mem 69.35 GB |
| 18:01:33 | weight load end (draft) | 2.10 GB in 4.87 s, avail 67.25 GB |
| 18:01:33 | DFLASH draft runner initialized | block_size=8 |
| 18:01:33 | DFLASH draft runner ready |  |
| 18:01:34 | mamba cache allocated | 419 slots, conv 0.58 GB + ssm 12.30 GB |
| 18:01:38 | KV cache allocated (target) | 596,672 tokens, K 5.69 GB / V 5.69 GB |
| 18:01:38 | memory pool end | avail mem 43.96 GB |
| 18:01:39 | KV cache allocated (draft) | 596,672 tokens, K 1.42 GB / V 1.42 GB |
| 18:01:39 | memory pool end | avail mem 40.20 GB |
| 18:06:01 | capture target prefill CUDA graph begin | backend=breakable, num_tokens=[4, 8, 12, 16, 20, 24, 28, 32, 48, 64, 80, 96, 11… |
| 18:06:57 | capture target prefill CUDA graph end | elapsed 55.13 s |
| 18:06:57 | capture target verify CUDA graph begin | backend=full, num_tokens_per_req=8, avail mem=34.00 GB |
| 18:07:00 | capture target verify CUDA graph end | elapsed 3.85 s |
| 18:07:00 | capture draft verify CUDA graph begin | backend=full, num_tokens_per_req=8, avail mem=33.65 GB |
| 18:07:06 | capture draft verify CUDA graph end | elapsed 5.62 s |
| 18:07:14 | sizing summary | max_total_num_tokens=596672, context_len=262144, avail 30.93 GB |
| 18:07:14 | engine startup timings | load_weight=135.68, kv_cache_allocation=5.92, scheduler_e2e=479.57, cuda_graph=… |
| 18:07:14 | uvicorn running | http://0.0.0.0:8000 |
| 18:07:14 | server process started | pid 1 |
| 18:07:14 | waiting for application startup |  |
| 18:07:14 | chat sampling defaults | {'temperature': 1.0, 'top_k': 20, 'top_p': 0.95} |
| 18:07:15 | application startup complete |  |
| 18:07:23 | READY — server fired up | The server is fired up and ready to roll! |

**Container start → ready: 8m 29s (509 s)** — first timestamped line 17:58:54 → fired-up 18:07:23. (The opening `image fix:` line carries no timestamp; the first TS line is the practical container start.)

**Engine-reported timings (s):** `load_weight=135.68, kv_cache_allocation=5.92, scheduler_e2e=479.57, cuda_graph={prefill=55.13, decode=0.00, target_verify=3.85, draft_prefill=0.00, draft_decode=5.62, draft_extend=0.00}, tokenizer_e2e=484.82`

**server_args (selected keys):**

| key | value |
|---|---|
| model_path | /models/target |
| served_model_name | qwen4-35b-a3b |
| context_length | 262144 |
| speculative_algorithm | DFLASH |
| speculative_dflash_block_size | 8 |
| mem_fraction_static | 0.65 |
| max_running_requests | 4 |

## S2 · Memory

| item | value |
|---|---|
| weight load — target (Qwen4ExpForConditionalGeneration) | 44.02 GB in 130.80 s |
| weight load — draft (DFlash2DraftModel) | 2.10 GB in 4.87 s |
| KV pool — target | 596,672 tokens, K 5.69 GB / V 5.69 GB (torch.bfloat16) |
| KV pool — draft | 596,672 tokens, K 1.42 GB / V 1.42 GB (torch.bfloat16) |
| mamba cache | 419 slots, conv 0.58 GB + ssm 12.30 GB |
| GPU memory total | 124,546 MiB |
| sizing at ready | max_total_num_tokens 596,672, chunked_prefill 8,192, max_prefill_tokens 16,384, max_running_requests 4, context_len 262,144 |
| available GPU mem at ready | 30.93 GB |

## S3 · Prefill

**26 prefill batches.**

| metric | n | mean | median | min | max | unit |
|---|---|---|---|---|---|---|
| input throughput | 26 | 3730.15 | 11.79 | 0.04 | 77867.26 | token/s |

**Prefix-cache hit rate:** 34,176 cached vs 21,300 new tokens → 61.6% of all prefill tokens served from cache (largest batch: 8,192 new tokens).

## S4 · Decode

**43 decode batches.**

| metric | n | mean | median | min | max | unit |
|---|---|---|---|---|---|---|
| gen throughput | 43 | 66.98 | 57.41 | 4.14 | 146.35 | token/s |

## S5 · DFlash2 acceptance

| metric | n | mean | median | min | max | unit |
|---|---|---|---|---|---|---|
| accept len | 43 | 3.17 | 2.80 | 1.73 | 6.12 | tokens/step |
| accept rate | 43 | 0.31 | 0.26 | 0.10 | 0.73 | ratio |

> DFlash2 block size 8 → ceiling ≈ 9 accepted tokens per verify window (block + 1 bonus). Observed max accept len: 6.12.

## S6 · HTTP access

42 requests logged; 7 non-2xx.

| time | peer | method | path | status |
|---|---|---|---|---|
| 18:07:18 | 127.0.0.1:38286 | GET | /health | 503 Service Unavailable |
| 18:07:24 | 172.18.0.1:40052 | GET | /v1/models | 401 Unauthorized |
| 18:07:55 | 172.18.0.1:42678 | GET | /v1/models | 401 Unauthorized |
| 18:08:26 | 172.18.0.1:58598 | GET | /v1/models | 401 Unauthorized |
| 18:08:57 | 172.18.0.1:49082 | GET | /v1/models | 401 Unauthorized |
| 18:09:28 | 172.18.0.1:48300 | GET | /v1/models | 401 Unauthorized |
| 18:09:59 | 172.18.0.1:47268 | GET | /v1/models | 401 Unauthorized |

## S7 · Recognized noise & canary

| family | count |
|---|---|
| warning-detail | 92 |
| transformers-rope | 16 |
| tilelang | 10 |
| progress-bar | 9 |
| warning-hint | 7 |
| warning-continuation | 6 |
| muse-vr-plugin | 6 |
| python-warning | 5 |
| attention-backend | 5 |
| checkpoint-detect | 5 |
| gdn-kernels | 5 |
| dflash-detail | 4 |
| flashinfer-autotune | 4 |
| qsa | 3 |
| multimodal-info | 3 |
| model-loader | 3 |
| data-race-warning | 3 |
| torchcodec | 2 |
| chat-template | 2 |
| memory-baseline | 2 |
| radix-cache | 2 |
| qwen4-vl-processor | 2 |
| replayssm | 1 |
| kv-budget-reserve | 1 |
| kernel-warm | 1 |
| torch-inductor | 1 |

**Unrecognized lines (canary): 0** — every non-empty line matched the grammar. ✓
