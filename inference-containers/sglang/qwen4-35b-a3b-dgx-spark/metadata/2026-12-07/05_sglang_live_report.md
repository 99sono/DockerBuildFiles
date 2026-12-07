# SGLang log report — `/tmp/opencode/sglang_live_dump.txt`

_Parsed 2026-12-07 20:20 by parse_docker_log.py — single pass, pure stdlib; 2215 non-empty of 2215 lines routed to exactly one bucket._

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

**199 prefill batches.**

| metric | n | mean | median | min | max | unit |
|---|---|---|---|---|---|---|
| input throughput | 199 | 1571.43 | 0.53 | 0.01 | 80500.38 | token/s |

**Prefix-cache hit rate:** 4,061,312 cached vs 131,156 new tokens → 96.9% of all prefill tokens served from cache (largest batch: 8,192 new tokens).

## S4 · Decode

**1256 decode batches.**

| metric | n | mean | median | min | max | unit |
|---|---|---|---|---|---|---|
| gen throughput | 1256 | 70.37 | 64.32 | 0.07 | 161.87 | token/s |

## S5 · DFlash2 acceptance

| metric | n | mean | median | min | max | unit |
|---|---|---|---|---|---|---|
| accept len | 1256 | 3.07 | 2.88 | 1.18 | 7.15 | tokens/step |
| accept rate | 1256 | 0.30 | 0.27 | 0.03 | 0.88 | ratio |

> DFlash2 block size 8 → ceiling ≈ 9 accepted tokens per verify window (block + 1 bonus). Observed max accept len: 7.15.

## S6 · HTTP access

499 requests logged; 143 non-2xx.

| time | peer | method | path | status |
|---|---|---|---|---|
| 18:07:18 | 127.0.0.1:38286 | GET | /health | 503 Service Unavailable |
| 18:07:24 | 172.18.0.1:40052 | GET | /v1/models | 401 Unauthorized |
| 18:07:55 | 172.18.0.1:42678 | GET | /v1/models | 401 Unauthorized |
| 18:08:26 | 172.18.0.1:58598 | GET | /v1/models | 401 Unauthorized |
| 18:08:57 | 172.18.0.1:49082 | GET | /v1/models | 401 Unauthorized |
| 18:09:28 | 172.18.0.1:48300 | GET | /v1/models | 401 Unauthorized |
| 18:09:59 | 172.18.0.1:47268 | GET | /v1/models | 401 Unauthorized |
| 18:10:30 | 172.18.0.1:49280 | GET | /v1/models | 401 Unauthorized |
| 18:11:01 | 172.18.0.1:60802 | GET | /v1/models | 401 Unauthorized |
| 18:11:32 | 172.18.0.1:43376 | GET | /v1/models | 401 Unauthorized |
| 18:12:03 | 172.18.0.1:41308 | GET | /v1/models | 401 Unauthorized |
| 18:12:34 | 172.18.0.1:54622 | GET | /v1/models | 401 Unauthorized |
| 18:13:05 | 172.18.0.1:54446 | GET | /v1/models | 401 Unauthorized |
| 18:13:36 | 172.18.0.1:57934 | GET | /v1/models | 401 Unauthorized |
| 18:14:07 | 172.18.0.1:41258 | GET | /v1/models | 401 Unauthorized |
| 18:14:38 | 172.18.0.1:37986 | GET | /v1/models | 401 Unauthorized |
| 18:15:09 | 172.18.0.1:33240 | GET | /v1/models | 401 Unauthorized |
| 18:15:40 | 172.18.0.1:44276 | GET | /v1/models | 401 Unauthorized |
| 18:16:11 | 172.18.0.1:44438 | GET | /v1/models | 401 Unauthorized |
| 18:16:42 | 172.18.0.1:52696 | GET | /v1/models | 401 Unauthorized |
| 18:17:13 | 172.18.0.1:33178 | GET | /v1/models | 401 Unauthorized |
| 18:17:44 | 172.18.0.1:36770 | GET | /v1/models | 401 Unauthorized |
| 18:18:15 | 172.18.0.1:41194 | GET | /v1/models | 401 Unauthorized |
| 18:18:46 | 172.18.0.1:40434 | GET | /v1/models | 401 Unauthorized |
| 18:19:17 | 172.18.0.1:41638 | GET | /v1/models | 401 Unauthorized |
| 18:19:49 | 172.18.0.1:33792 | GET | /v1/models | 401 Unauthorized |
| 18:20:20 | 172.18.0.1:54020 | GET | /v1/models | 401 Unauthorized |
| 18:20:51 | 172.18.0.1:39656 | GET | /v1/models | 401 Unauthorized |
| 18:21:22 | 172.18.0.1:40446 | GET | /v1/models | 401 Unauthorized |
| 18:21:53 | 172.18.0.1:55800 | GET | /v1/models | 401 Unauthorized |
| 18:22:24 | 172.18.0.1:58388 | GET | /v1/models | 401 Unauthorized |
| 18:22:55 | 172.18.0.1:51762 | GET | /v1/models | 401 Unauthorized |
| 18:23:26 | 172.18.0.1:48838 | GET | /v1/models | 401 Unauthorized |
| 18:23:57 | 172.18.0.1:49322 | GET | /v1/models | 401 Unauthorized |
| 18:24:28 | 172.18.0.1:49038 | GET | /v1/models | 401 Unauthorized |
| 18:24:59 | 172.18.0.1:35886 | GET | /v1/models | 401 Unauthorized |
| 18:25:30 | 172.18.0.1:57638 | GET | /v1/models | 401 Unauthorized |
| 18:26:01 | 172.18.0.1:36594 | GET | /v1/models | 401 Unauthorized |
| 18:26:32 | 172.18.0.1:60502 | GET | /v1/models | 401 Unauthorized |
| 18:27:03 | 172.18.0.1:60170 | GET | /v1/models | 401 Unauthorized |
| 18:27:34 | 172.18.0.1:33906 | GET | /v1/models | 401 Unauthorized |
| 18:28:05 | 172.18.0.1:36938 | GET | /v1/models | 401 Unauthorized |
| 18:28:36 | 172.18.0.1:52358 | GET | /v1/models | 401 Unauthorized |
| 18:29:07 | 172.18.0.1:60434 | GET | /v1/models | 401 Unauthorized |
| 18:29:38 | 172.18.0.1:39096 | GET | /v1/models | 401 Unauthorized |
| 18:30:09 | 172.18.0.1:55266 | GET | /v1/models | 401 Unauthorized |
| 18:30:40 | 172.18.0.1:43450 | GET | /v1/models | 401 Unauthorized |
| 18:31:11 | 172.18.0.1:45110 | GET | /v1/models | 401 Unauthorized |
| 18:31:42 | 172.18.0.1:59910 | GET | /v1/models | 401 Unauthorized |
| 18:32:13 | 172.18.0.1:43674 | GET | /v1/models | 401 Unauthorized |
| 18:32:44 | 172.18.0.1:59196 | GET | /v1/models | 401 Unauthorized |
| 18:33:15 | 172.18.0.1:57352 | GET | /v1/models | 401 Unauthorized |
| 18:33:46 | 172.18.0.1:41842 | GET | /v1/models | 401 Unauthorized |
| 18:34:17 | 172.18.0.1:56156 | GET | /v1/models | 401 Unauthorized |
| 18:34:48 | 172.18.0.1:57914 | GET | /v1/models | 401 Unauthorized |
| 18:35:19 | 172.18.0.1:41414 | GET | /v1/models | 401 Unauthorized |
| 18:35:50 | 172.18.0.1:33714 | GET | /v1/models | 401 Unauthorized |
| 18:36:21 | 172.18.0.1:41218 | GET | /v1/models | 401 Unauthorized |
| 18:36:52 | 172.18.0.1:55140 | GET | /v1/models | 401 Unauthorized |
| 18:37:23 | 172.18.0.1:40546 | GET | /v1/models | 401 Unauthorized |
| 18:37:54 | 172.18.0.1:44916 | GET | /v1/models | 401 Unauthorized |
| 18:38:25 | 172.18.0.1:40134 | GET | /v1/models | 401 Unauthorized |
| 18:38:56 | 172.18.0.1:54882 | GET | /v1/models | 401 Unauthorized |
| 18:39:27 | 172.18.0.1:57656 | GET | /v1/models | 401 Unauthorized |
| 18:39:58 | 172.18.0.1:45660 | GET | /v1/models | 401 Unauthorized |
| 18:40:29 | 172.18.0.1:49072 | GET | /v1/models | 401 Unauthorized |
| 18:41:00 | 172.18.0.1:45242 | GET | /v1/models | 401 Unauthorized |
| 18:41:31 | 172.18.0.1:53334 | GET | /v1/models | 401 Unauthorized |
| 18:42:02 | 172.18.0.1:40646 | GET | /v1/models | 401 Unauthorized |
| 18:42:33 | 172.18.0.1:33596 | GET | /v1/models | 401 Unauthorized |
| 18:43:04 | 172.18.0.1:40028 | GET | /v1/models | 401 Unauthorized |
| 18:43:35 | 172.18.0.1:56884 | GET | /v1/models | 401 Unauthorized |
| 18:44:06 | 172.18.0.1:38156 | GET | /v1/models | 401 Unauthorized |
| 18:44:37 | 172.18.0.1:32942 | GET | /v1/models | 401 Unauthorized |
| 18:45:08 | 172.18.0.1:46498 | GET | /v1/models | 401 Unauthorized |
| 18:45:39 | 172.18.0.1:52012 | GET | /v1/models | 401 Unauthorized |
| 18:46:10 | 172.18.0.1:53924 | GET | /v1/models | 401 Unauthorized |
| 18:46:41 | 172.18.0.1:42100 | GET | /v1/models | 401 Unauthorized |
| 18:47:12 | 172.18.0.1:33710 | GET | /v1/models | 401 Unauthorized |
| 18:47:43 | 172.18.0.1:51546 | GET | /v1/models | 401 Unauthorized |
| 18:48:14 | 172.18.0.1:34214 | GET | /v1/models | 401 Unauthorized |
| 18:48:45 | 172.18.0.1:38736 | GET | /v1/models | 401 Unauthorized |
| 18:49:16 | 172.18.0.1:42702 | GET | /v1/models | 401 Unauthorized |
| 18:49:47 | 172.18.0.1:47660 | GET | /v1/models | 401 Unauthorized |
| 18:50:18 | 172.18.0.1:51232 | GET | /v1/models | 401 Unauthorized |
| 18:50:49 | 172.18.0.1:40058 | GET | /v1/models | 401 Unauthorized |
| 18:51:20 | 172.18.0.1:54312 | GET | /v1/models | 401 Unauthorized |
| 18:51:51 | 172.18.0.1:46638 | GET | /v1/models | 401 Unauthorized |
| 18:52:22 | 172.18.0.1:45022 | GET | /v1/models | 401 Unauthorized |
| 18:52:53 | 172.18.0.1:34652 | GET | /v1/models | 401 Unauthorized |
| 18:53:24 | 172.18.0.1:49214 | GET | /v1/models | 401 Unauthorized |
| 18:53:55 | 172.18.0.1:41782 | GET | /v1/models | 401 Unauthorized |
| 18:54:26 | 172.18.0.1:47468 | GET | /v1/models | 401 Unauthorized |
| 18:54:57 | 172.18.0.1:49264 | GET | /v1/models | 401 Unauthorized |
| 18:55:28 | 172.18.0.1:54524 | GET | /v1/models | 401 Unauthorized |
| 18:55:59 | 172.18.0.1:39060 | GET | /v1/models | 401 Unauthorized |
| 18:56:30 | 172.18.0.1:53424 | GET | /v1/models | 401 Unauthorized |
| 18:57:01 | 172.18.0.1:48806 | GET | /v1/models | 401 Unauthorized |
| 18:57:32 | 172.18.0.1:52014 | GET | /v1/models | 401 Unauthorized |
| 18:58:03 | 172.18.0.1:54718 | GET | /v1/models | 401 Unauthorized |
| 18:58:34 | 172.18.0.1:38018 | GET | /v1/models | 401 Unauthorized |
| 18:59:05 | 172.18.0.1:41980 | GET | /v1/models | 401 Unauthorized |
| 18:59:36 | 172.18.0.1:36708 | GET | /v1/models | 401 Unauthorized |
| 19:00:07 | 172.18.0.1:36608 | GET | /v1/models | 401 Unauthorized |
| 19:00:38 | 172.18.0.1:35950 | GET | /v1/models | 401 Unauthorized |
| 19:01:09 | 172.18.0.1:39392 | GET | /v1/models | 401 Unauthorized |
| 19:01:40 | 172.18.0.1:49946 | GET | /v1/models | 401 Unauthorized |
| 19:02:11 | 172.18.0.1:51346 | GET | /v1/models | 401 Unauthorized |
| 19:02:42 | 172.18.0.1:45860 | GET | /v1/models | 401 Unauthorized |
| 19:03:13 | 172.18.0.1:46576 | GET | /v1/models | 401 Unauthorized |
| 19:03:44 | 172.18.0.1:48810 | GET | /v1/models | 401 Unauthorized |
| 19:04:15 | 172.18.0.1:56594 | GET | /v1/models | 401 Unauthorized |
| 19:04:46 | 172.18.0.1:50914 | GET | /v1/models | 401 Unauthorized |
| 19:05:17 | 172.18.0.1:51414 | GET | /v1/models | 401 Unauthorized |
| 19:05:48 | 172.18.0.1:60506 | GET | /v1/models | 401 Unauthorized |
| 19:06:19 | 172.18.0.1:54304 | GET | /v1/models | 401 Unauthorized |
| 19:06:50 | 172.18.0.1:60854 | GET | /v1/models | 401 Unauthorized |
| 19:07:21 | 172.18.0.1:52508 | GET | /v1/models | 401 Unauthorized |
| 19:07:52 | 172.18.0.1:39452 | GET | /v1/models | 401 Unauthorized |
| 19:08:23 | 172.18.0.1:45352 | GET | /v1/models | 401 Unauthorized |
| 19:08:54 | 172.18.0.1:42752 | GET | /v1/models | 401 Unauthorized |
| 19:09:25 | 172.18.0.1:54474 | GET | /v1/models | 401 Unauthorized |
| 19:09:56 | 172.18.0.1:41784 | GET | /v1/models | 401 Unauthorized |
| 19:10:27 | 172.18.0.1:52522 | GET | /v1/models | 401 Unauthorized |
| 19:10:58 | 172.18.0.1:38156 | GET | /v1/models | 401 Unauthorized |
| 19:11:29 | 172.18.0.1:58886 | GET | /v1/models | 401 Unauthorized |
| 19:12:00 | 172.18.0.1:47920 | GET | /v1/models | 401 Unauthorized |
| 19:12:31 | 172.18.0.1:34122 | GET | /v1/models | 401 Unauthorized |
| 19:13:02 | 172.18.0.1:46666 | GET | /v1/models | 401 Unauthorized |
| 19:13:33 | 172.18.0.1:46330 | GET | /v1/models | 401 Unauthorized |
| 19:14:04 | 172.18.0.1:44300 | GET | /v1/models | 401 Unauthorized |
| 19:14:35 | 172.18.0.1:59058 | GET | /v1/models | 401 Unauthorized |
| 19:15:06 | 172.18.0.1:50024 | GET | /v1/models | 401 Unauthorized |
| 19:15:37 | 172.18.0.1:48262 | GET | /v1/models | 401 Unauthorized |
| 19:16:08 | 172.18.0.1:45262 | GET | /v1/models | 401 Unauthorized |
| 19:16:39 | 172.18.0.1:37610 | GET | /v1/models | 401 Unauthorized |
| 19:17:10 | 172.18.0.1:53956 | GET | /v1/models | 401 Unauthorized |
| 19:17:42 | 172.18.0.1:48788 | GET | /v1/models | 401 Unauthorized |
| 19:18:13 | 172.18.0.1:58582 | GET | /v1/models | 401 Unauthorized |
| 19:18:44 | 172.18.0.1:54106 | GET | /v1/models | 401 Unauthorized |
| 19:19:15 | 172.18.0.1:43906 | GET | /v1/models | 401 Unauthorized |
| 19:19:46 | 172.18.0.1:54628 | GET | /v1/models | 401 Unauthorized |
| 19:20:17 | 172.18.0.1:44686 | GET | /v1/models | 401 Unauthorized |

## S7 · Recognized noise & canary

| family | count |
|---|---|
| warning-detail | 118 |
| transformers-rope | 16 |
| tilelang | 10 |
| progress-bar | 9 |
| warning-hint | 9 |
| warning-continuation | 6 |
| muse-vr-plugin | 6 |
| python-warning | 5 |
| attention-backend | 5 |
| checkpoint-detect | 5 |
| gdn-kernels | 5 |
| data-race-warning | 5 |
| dflash-detail | 4 |
| flashinfer-autotune | 4 |
| qsa | 3 |
| multimodal-info | 3 |
| model-loader | 3 |
| torchcodec | 2 |
| chat-template | 2 |
| memory-baseline | 2 |
| radix-cache | 2 |
| qwen4-vl-processor | 2 |
| replayssm | 1 |
| kv-budget-reserve | 1 |
| kernel-warm | 1 |
| torch-inductor | 1 |

**Unrecognized lines (canary): 1** — the log format changed; extend the grammar in `parse_docker_log.py` (samples below):

| line | content |
|---|---|
| 1128 | `[2026-12-07 18:53:02] Request e348796f5e87406890a0b5126ee577a3: Incomplete Qwen4 tool call: the output ended inside a <…` |
