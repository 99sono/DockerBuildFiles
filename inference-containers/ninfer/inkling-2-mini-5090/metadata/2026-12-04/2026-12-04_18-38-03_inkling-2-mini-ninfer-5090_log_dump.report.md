# NInfer Docker Log Report — `inference-containers/ninfer/inkling-2-mini-5090/metadata/2026-12-04/2026-12-04_18-38-03_inkling-2-mini-ninfer-5090_log_dump.txt`

- generated: 2026-12-04 18:50:55
- input lines: 133 | log range: 2026-12-04 17:25:28.228000 → 2026-12-04 17:38:03.763000 (container clock)
- requests: 20 submitted / 20 completed / 0 errored | throughput samples: 17

## 1. Startup

| field | value |
|---|---|
| endpoint | http://0.0.0.0:8000 (model: inkling-2-mini, auth: bearer) |
| engine ready | model inkling-2-mini | total boot 29.4 s | weights 18.3 GiB |
| weights loaded | 18.3 GiB in 4.8 s (3.84 GiB/s) |
| CUDA graph calibration | 21.2 s |
| runtime initialized | 370 ms |
| speculative calibration | 1.2 s |
| capacity | kv fp8 | linear state fp32 | 1 ranks | 2 active lanes |
| KV arena | ~485,737 tokens (~10.4 GiB across 1 rank) |
| contexts | ~1.9 x 262,144-token contexts |
| speculative | dspark | adaptive | draft window 7 | widths 1, 2, 4, 8 | calibrated 28 anchors across 2 contexts (1.2 s) |
| rank 0 (node 0 device 0) | budget 30.2 GiB | runtime 11.3 GiB | startup free 0 B |
| context history | on | checkpoint interval 8,192 tokens |

## 2. Per-request table

| req | status | finish | msgs | prompt | output | cache | cache % | TTFT ms | total s | prefill t/s | decode t/s | spec % | bypass |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | done | stop token | 9 | 14,688 | 26 | 0 | 0.0 | 2100 | 2.30 | 7410.0 | 106.8 | 11.9 | 9 |
| 2 | done | tool calls 1 | 11 | 14,754 | 124 | 14,713 | 99.7 | 214 | 1.00 | 199.1 | 149.1 | 42.1 | 6 |
| 3 | done | tool calls 1 | 13 | 14,930 | 103 | 14,754 | 98.8 | 68 | 0.74 | 2890.0 | 151.8 | 46.6 | 5 |
| 4 | done | stop token | 15 | 17,086 | 282 | 15,032 | 88.0 | 238 | 2.10 | 8890.0 | 154.8 | 33.5 | 20 |
| 5 | done | stop token | 17 | 17,374 | 43 | 17,367 | 100.0 | 306 | 0.74 | 23.8 | 95.8 | 24.4 | 3 |
| 6 | done | tool calls 2 | 19 | 17,536 | 151 | 17,416 | 99.3 | 197 | 1.90 | 642.4 | 88.1 | 52.1 | 20 |
| 7 | done | tool calls 1 | 22 | 22,573 | 141 | 17,686 | 78.4 | 1800 | 3.10 | 2750.0 | 109.2 | 56.4 | — |
| 8 | done | tool calls 1 | 24 | 23,089 | 212 | 22,573 | 97.8 | 204 | 2.00 | 2660.0 | 117.1 | 55.2 | 1 |
| 9 | done | tool calls 2 | 26 | 24,509 | 825 | 23,300 | 95.1 | 286 | 7.50 | 4390.0 | 113.7 | 45.9 | 22 |
| 10 | done | tool calls 1 | 29 | 26,045 | 220 | 25,333 | 97.3 | 175 | 2.30 | 4420.0 | 105.3 | 40.1 | 7 |
| 11 | done | tool calls 1 | 31 | 27,155 | 458 | 26,264 | 96.7 | 312 | 5.10 | 3100.0 | 95.0 | 41.9 | 11 |
| 12 | done | tool calls 1 | 33 | 28,970 | 1,346 | 27,612 | 95.3 | 283 | 12.50 | 5000.0 | 109.7 | 36.3 | 65 |
| 13 | done | tool calls 1 | 35 | 30,419 | 1,287 | 30,315 | 99.7 | 261 | 8.50 | 420.1 | 156.0 | 31.1 | — |
| 14 | done | tool calls 1 | 37 | 32,306 | 75 | 31,705 | 98.1 | 107 | 0.38 | 6340.0 | 276.0 | 52.7 | — |
| 15 | done | tool calls 1 | 39 | 33,390 | 339 | 32,380 | 97.0 | 167 | 1.90 | 6780.0 | 190.8 | 39.9 | 3 |
| 16 | done | tool calls 1 | 41 | 33,755 | 135 | 33,728 | 99.9 | 74 | 0.75 | 447.4 | 197.8 | 37.8 | — |
| 17 | done | tool calls 1 | 43 | 34,009 | 829 | 33,889 | 99.6 | 80 | 2.30 | 1800.0 | 366.2 | 88.7 | — |
| 18 | done | tool calls 1 | 45 | 34,846 | 262 | 34,837 | 100.0 | 44 | 1.80 | 306.5 | 148.7 | 37.9 | 4 |
| 19 | done | tool calls 1 | 47 | 35,862 | 128 | 35,107 | 97.9 | 146 | 0.72 | 5760.0 | 219.3 | 43.8 | 2 |
| 20 | done | tool calls 1 | 49 | 36,771 | 102 | 35,989 | 97.9 | 142 | 0.61 | 6130.0 | 213.7 | 44.6 | 3 |

## 3. Throughput interval timeline

_Rows appear in log-file order (throughput lines race; timestamps are not strictly monotonic)._

| time | window | prefill t/s (tok) | decode t/s (tok) | running | batch | chunk ms | step ms | spec % | host % |
|---|---|---|---|---|---|---|---|---|---|
| 17:26:00 | 5.0 s | 2930.0 (14,688) | 5.0 (25) | 0 | 1.00 | 283.0 | 13.0 | 11.9 | 12.4% (623 ms) |
| 17:26:27 | 5.0 s | 43.4 (217) | 45.0 (225) | 0 | 1.00 | 53.4 | 19.6 | 44.0 | 10.1% (503 ms) |
| 17:26:43 | 5.0 s | 410.7 (2,054) | 56.2 (281) | 0 | 1.00 | 115.0 | 17.1 | 33.5 | 11.6% (578 ms) |
| 17:26:41 | 5.0 s | 1.4 (7) | 4.2 (21) | 1 (decode-ready 1) | 1.00 | 98.1 | 20.0 | 27.3 | 2.8% (141 ms) |
| 17:26:46 | 5.0 s | — | 4.2 (21) | 0 | 1.00 | — | 21.4 | 21.7 | 1.4% (71.1 ms) |
| 17:36:18 | 5.0 s | 842.9 (4,216) | 30.0 (150) | 1 (prefill 1) | 1.00 | 409.0 | 32.7 | 52.1 | 18.3% (915 ms) |
| 17:36:23 | 5.0 s | 503.3 (2,516) | 93.8 (469) | 1 (decode-ready 1) | 1.00 | 133.0 | 33.8 | 53.5 | 26.4% (1.3 s) |
| 17:36:28 | 5.0 s | — | 113.2 (566) | 1 (decode-ready 1) | 1.00 | — | 33.5 | 44.3 | 27.3% (1.4 s) |
| 17:36:33 | 5.0 s | 320.6 (1,603) | 86.0 (430) | 1 (decode-ready 1) | 1.00 | 112.0 | 34.2 | 45.3 | 24.3% (1.2 s) |
| 17:36:37 | 5.0 s | 271.6 (1,358) | 81.4 (407) | 1 (decode-ready 1) | 1.00 | 136.0 | 34.5 | 40.4 | 25.7% (1.3 s) |
| 17:36:42 | 5.0 s | — | 94.0 (470) | 1 (decode-ready 1) | 1.00 | — | 29.2 | 34.8 | 27.0% (1.3 s) |
| 17:36:46 | 5.0 s | — | 120.0 (600) | 1 (decode-ready 1) | 1.00 | — | 27.8 | 37.6 | 27.9% (1.4 s) |
| 17:36:51 | 5.0 s | — | 50.8 (254) | 0 | 1.00 | — | 28.3 | 35.4 | 11.5% (575 ms) |
| 17:37:46 | 5.0 s | 20.9 (104) | 1.6 (8) | 1 (decode-ready 1) | 1.00 | 124.0 | 20.9 | 23.8 | 1.8% (90.7 ms) |
| 17:37:51 | 5.0 s | — | 163.2 (816) | 1 (decode-ready 1) | 1.00 | — | 20.6 | 34.9 | 28.0% (1.4 s) |
| 17:37:55 | 5.0 s | 322.2 (1,611) | 138.6 (693) | 1 (decode-ready 1) | 1.00 | 60.9 | 18.7 | 31.0 | 25.5% (1.3 s) |
| 17:38:00 | 5.0 s | 31.2 (156) | 229.6 (1,148) | 1 (decode-ready 1) | 1.00 | 26.0 | 19.1 | 65.5 | 23.5% (1.2 s) |

## 4. Aggregate statistics

### 4.1 Single-session performance

| metric | value |
|---|---|
| active span (first submitted → last done) | 728.1 s |
| total prompt tokens | 520,067 |
| total generated tokens | 7,088 |
| tokens actually re-prefilled (prompt − cache) | 30,067 |
| session cache-hit rate | 94.2% |
| busy time (Σ total) | 58.3 s (8.0% of span) |
| effective prefill rate | 4399.7 tok/s |
| busy-time generation rate (Σoutput / Σtotal) | 121.7 tok/s |
| wall-clock generation rate (Σoutput / span) | 9.7 tok/s |

### 4.2 Per-request distributions

| metric | n | mean | median | min | max | p95 | unit |
|---|---|---|---|---|---|---|---|
| ttft | 20 | 360 | 200 | 44 | 2100 | 1800 | ms |
| prefill | 20 | 3518 | 2995 | 24 | 8890 | 7410 | tok/s |
| decode | 20 | 158.2 | 148.9 | 88.1 | 366.2 | 276.0 | tok/s |
| total | 20 | 2.91 | 1.95 | 0.38 | 12.50 | 8.50 | s |
| prompt size | 20 | 26003 | 26600 | 14688 | 36771 | 35862 | tok |
| output size | 20 | 354 | 182 | 26 | 1346 | 1287 | tok |
| speculative acceptance | 20 | 43.1 | 42.0 | 11.9 | 88.7 | 56.4 | % |

### 4.3 Cache-mode breakdown

| cache mode | n | prompt tok | output tok | cache tok | cache hit % | mean TTFT ms |
|---|---|---|---|---|---|---|
| checkpoint | 19 | 505,379 | 7,062 | 490,000 | 97.0% | 269 |
| — | 1 | 14,688 | 26 | 0 | 0.0% | 2100 |

### 4.4 Speculative acceptance vs prompt size

| prompt bucket | n | mean prompt | mean spec % | mean decode t/s | mean bypass |
|---|---|---|---|---|---|
| 10-30k | 12 | 20726 | 40.5 | 116.4 | 14.1 |
| 30-60k | 8 | 33920 | 47.1 | 221.1 | 1.5 |

## 5. Errors

_none_

## 6. Unrecognized lines

9 lines did not match any known pattern (typically container boilerplate/banner):

```
L2: ==========
L3: == CUDA ==
L4: ==========
L6: CUDA Version 13.1.2
L8: Container image Copyright (c) 2016-2023, NVIDIA CORPORATION & AFFILIATES. All rights reserved.
L10: This container image and its contents are governed by the NVIDIA Deep Learning Container License.
L11: By pulling and using the container, you accept the terms and conditions of this license:
L12: https://developer.nvidia.com/ngc/nvidia-deep-learning-container-license
L14: A copy of this license is made available in this container at /NGC-DL-CONTAINER-LICENSE for your convenience.
```
