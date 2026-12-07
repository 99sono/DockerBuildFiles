# SGLang log-parser

Toolchain that turns a raw `docker logs` dump of an SGLang serve container into one
self-contained Markdown performance report. Pure-stdlib Python (no pip packages),
run inside a dedicated conda env.

## What is this? (noob corner)

An SGLang server writes a stream of log lines: startup facts, per-batch throughput,
speculative-decoding acceptance, HTTP requests. Reading thousands of lines by hand
is miserable — so this toolchain parses ONE dump into a single organized Markdown
report: startup timeline, memory numbers, prefill/decode throughput, DFlash2
acceptance, HTTP failures. Nothing else. Pure stdlib, single pass, no network.

**New here? Do these three steps in order** (each script is numbered for a reason):

1. `bash 01_create_conda_env_for_parse_script.sh` — creates the `testSGLangLogParse`
   conda env (once; safe to re-run, it asks before recreating).
2. `bash 02_install_python_tools.sh` — verifies the env (the parser needs no pip
   packages; this just proves it runs).
3. `bash 03_parse_docker_log_file_to_markdown_report.sh <your_log.txt>` — parses,
   prints a one-line count summary, writes `<your_log>.report.md` next to the input.

To get `<your_log.txt>` in the first place: the inference project's
`05_b_dump_logs.sh` produces a sanitized dump (secrets redacted) — use that, never
a raw `docker logs` redirect of a server that has an API key configured.

## Files

| file | purpose |
|---|---|
| `01_create_conda_env_for_parse_script.sh` | create the conda env `testSGLangLogParse` (python 3.12). Re-run safe: prompts before recreating. |
| `02_install_python_tools.sh` | verify the env's python + every stdlib import the parser uses. |
| `03_parse_docker_log_file_to_markdown_report.sh` | run the parser on a log file. |
| `parse_docker_log.py` | the parser itself (single pass, pure stdlib). |

## Usage

One-time setup (steps 1–2):

```bash
bash inference-containers/sglang/log-parser/01_create_conda_env_for_parse_script.sh
bash inference-containers/sglang/log-parser/02_install_python_tools.sh
```

Parse a log dump (step 3, works from any CWD):

```bash
bash inference-containers/sglang/log-parser/03_parse_docker_log_file_to_markdown_report.sh <log_file> [output.md]
```

- default output: `<log_file>.report.md` next to the input (`01_sglang_log.txt` -> `01_sglang_log.report.md`)

## Validation

Parse the committed reference log dump and check the one-line count summary:

```bash
bash inference-containers/sglang/log-parser/03_parse_docker_log_file_to_markdown_report.sh \
    inference-containers/sglang/qwen4-35b-a3b-dgx-spark/metadata/2026-12-07/01_sglang_log.txt
```

Expected: `lines=341` and `unrecognized=0` (the canary — every line must land in a
recognized bucket). If `unrecognized` grows, the log format changed and a pattern in
`parse_docker_log.py` needs updating.

## How to read the report

| section | what it tells you |
|---|---|
| S1 Startup timeline | every stage from container start to "fired up", with elapsed times — the place to look when boot is slow |
| S2 Memory | weight sizes + load times (target and draft), KV pool tokens, GPU memory left at ready |
| S3 Prefill | prompt-processing speed + prefix-cache hit rate (gotcha 4: per-batch numbers are noisy — judge by large cold prompts) |
| S4 Decode | token-generation throughput stats (mean/median/min/max) — the headline speed number |
| S5 DFlash2 | speculative-decoding acceptance: how many drafted tokens the big model accepts (block-8 ceiling ≈9; code workloads accept far more than prose) |
| S6 HTTP access | every request + non-2xx failures (401 = missing/wrong API key; 503 during boot = normal, not ready yet) |
| S7 Noise & canary | recognized-boilerplate counts per family + the canary count |

## What is the "canary"? (and what to do if it's > 0)

The parser routes every non-empty line into exactly one bucket. The **canary**
counts the lines that matched NOTHING — a tripwire that the log grammar changed
(new SGLang version, new flags, new warnings). Repo convention (same as the
vllm/ninfer parsers): a committed log must parse with `unrecognized=0`.

If the canary is > 0:

1. The report's last section lists sample unrecognized lines — read them.
2. Recurring new shape? Add a pattern in `parse_docker_log.py` (a noise-family
   entry for boilerplate, a fact/metric matcher for lines carrying data), re-run,
   repeat until 0.
3. One-off oddity? Fine to leave, but note it in the report.

## Troubleshooting

- **"conda: command not found"** — activate conda first (`conda --version` should
  work in your shell); the scripts call `conda run` internally.
- **Env missing** — `conda env list | grep testSGLangLogParse` shows nothing? Run
  step 01.
- **Huge log, slow parse?** — single pass, pure stdlib; expect seconds for a
  bring-up dump, a minute or two for a multi-hour session log. If it's really
  slow, check the file isn't a live-tail (`05_a` output) that keeps growing.

## Supported log grammar

The regexes in `parse_docker_log.py` ARE the spec (each carries an example comment).
Verified against the 2026-12-07 bring-up dump (`lines=341`, canary=0).

### Routing order — every non-empty line lands in exactly one bucket

1. **Timestamp strip**: `^\[(YYYY-MM-DD HH:MM:SS)( PIDnnn)?\] payload` — the ` PIDnnn`
   part is optional (http/tokenizer lines carry none).
2. **PREFILL** batch samples → S3 (count, input throughput, prefix-cache hit rate).
3. **DECODE** batch samples → S4 (gen throughput) + S5 (accept len / accept rate).
4. **~20 startup facts** (`handle_facts`) → S1 (timeline) + S2 (memory).
5. **uvicorn ACCESS** lines → S6 (requests + non-2xx).
6. **26 named NOISE families** (ordered table, first match wins) → S7 counts.
7. Everything else → **CANARY** — must be 0 on a good log.

### Line shapes

- **Prefill**: `Prefill batch, #new-seq: N, #new-token: N, #cached-token: C, full
  token usage: U, mamba usage: M, #running-req: R, #queue-req: Q, #pending-token: P,
  cuda graph: True/False, input throughput (token/s): T`
- **Decode**: `Decode batch, #running-req: R, #full token: N, full token usage: U,
  mamba num: N, mamba usage: M, accept len: A, accept rate: R, cuda graph: True/False,
  gen throughput (token/s): G, #queue-req: Q`
- **Access**: `INFO:     <peer> - "METHOD <path> HTTP/x.x" <status> ...`
- **Startup facts** (examples): `image fix: applied to ...` (no timestamp — the
  "container start" anchor is the first timestamped line); `server_args={...}` (ONE
  huge single-line dict — only ~7 keys extracted by targeted regex, never parsed);
  `Load weight begin/end. elapsed=X s, type=..., mem usage=Y GB` (×2: target, then
  draft); `KV Cache is allocated. ... #tokens: N, K size: ...` (×2 — role attributed
  by allocation order: target first, draft second); `Initialized DFLASH draft
  runner...block_size=N` / `DFLASH draft runner ready`; `max_total_num_tokens=N, ...`;
  `Engine startup timings ...`; the `INFO: Uvicorn/Started/Waiting/complete` lines;
  `The server is fired up and ready to roll!`

### Noise families (counted in S7)

warning-detail, transformers-rope, tilelang, progress-bar, warning-hint,
warning-continuation, muse-vr-plugin, python-warning, attention-backend,
checkpoint-detect, gdn-kernels, dflash-detail, flashinfer-autotune, qsa,
multimodal-info, model-loader, data-race-warning, torchcodec, chat-template,
memory-baseline, radix-cache, qwen4-vl-processor, replayssm, kv-budget-reserve,
kernel-warm, torch-inductor. (The ordered table in the code is authoritative.)

### Gotchas for future edits

1. **Open the log with `newline=""` and split on `\n` ONLY** — tqdm writes
   `\r`-separated updates on one physical line; default newline handling reports 517
   "lines" on the reference dump where `wc -l` says 341.
2. **Noise-table order matters**: progress-bar before data-race-warning (the TileLang
   data-race warnings are embedded INSIDE tqdm lines); gdn-kernels before
   attention-backend; qsa after transformers-rope.
3. **KV-pool role = allocation order** (target first, draft second) — the line itself
   does not say which model it belongs to.
4. **Prefill-throughput stats are noise-dominated per batch**: 1-token probe batches
   measure ~0.04 tok/s, and huge values (e.g. 77,867) are chunked-prefill
   continuations (the 2nd chunk of an 8192-token prefill measures only its tail).
   Judge prefill by large cold prompts; judge decode by gen throughput.
5. **The "fired up" string comes AFTER real traffic**: the first prefill batch
   preceded it by ~1 s, and it is ~9 s after "Application startup complete" —
   anything gating on that string serves late. Health-gate on `/health`.
6. **TileLang "Data race detected" warnings are self-declared false positives**
   (92 detail + 7 hint lines on the reference dump) — noise, not signal.
