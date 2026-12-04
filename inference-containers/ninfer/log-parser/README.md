# NInfer log-parser

Toolchain that turns a raw `docker logs` dump of an NInfer serve container into one
self-contained Markdown performance report. Pure-stdlib Python (no pip packages),
run inside a dedicated conda env.

## Files

| file | purpose |
|---|---|
| `01_create_conda_env_for_parse_script.sh` | create the conda env `testNInferLogParse` (python 3.12). Re-run safe: prompts before recreating. |
| `02_install_python_tools.sh` | verify the env's python + every stdlib import the parser uses. |
| `03_parse_docker_log_file_to_markdown_report.sh` | run the parser on a log file. |
| `parse_docker_log_qwen.py` | the parser itself for qwen-3.8 logs (single pass, pure stdlib). |
| `parse_docker_log_inkling.py` | the parser itself for inkling-2-mini logs (same contract). |
| `ninfer_log_common.py` | shared helpers (pctl/stat_row/parse_rate/md_table/header_lines/errors_lines/canary_lines/summarize/run_cli). |

## Usage

One-time setup (steps 1–2):

```bash
bash inference-containers/ninfer/log-parser/01_create_conda_env_for_parse_script.sh
bash inference-containers/ninfer/log-parser/02_install_python_tools.sh
```

Parse a log dump (step 3, works from any CWD):

```bash
# qwen-3.8 logs (default parser)
bash inference-containers/ninfer/log-parser/03_parse_docker_log_file_to_markdown_report.sh <log_file> [output.md]
# inkling-2-mini logs — 3rd argument selects the parser (or pass it bare as $2)
bash inference-containers/ninfer/log-parser/03_parse_docker_log_file_to_markdown_report.sh <log_file> [output.md] parse_docker_log_inkling.py
```

- default output: `<log_file>.report.md` next to the input (`01_docker_logs.txt` -> `01_docker_logs.report.md`)
- the script prints a one-line count summary (lines/done/submitted/intervals/errors/unrecognized);
  sanity-check it against the raw log:
  - qwen: `grep -c "done finish=" <log_file>` / `grep -c "throughput interval" <log_file>`
  - inkling: `grep -c "req#.* done" <log_file>` / `grep -c "throughput | " <log_file>`

## Report layout

| section | content |
|---|---|
| S1 Startup | model load time, endpoint, KV arena sizing |
| S2 Per-request | one row per request (submitted + done, paired by req id) |
| S3 Timeline | the 5-second throughput-interval samples, verbatim |
| S4 Aggregates | single-session performance, per-request distributions, KV-reuse mode breakdown, speculative-decode vs prompt size |
| S5 Errors | every `[req N] error ...` line |
| S6 Unrecognized | every line no pattern matched — **the canary**: if S6 grows, the log format changed and a pattern in the parser (`parse_docker_log_qwen.py` / `parse_docker_log_inkling.py`) needs updating |

## Example

```
$ bash inference-containers/ninfer/log-parser/03_parse_docker_log_file_to_markdown_report.sh \
    inference-containers/ninfer/qwen-3.8-27b-5090/metadata/2026_08_25/01_docker_logs.txt
wrote .../2026_08_25/01_docker_logs.report.md  (lines=249 done=46 submitted=46 intervals=134 errors=1 unrecognized=13)

$ bash inference-containers/ninfer/log-parser/03_parse_docker_log_file_to_markdown_report.sh \
    inference-containers/ninfer/inkling-2-mini-5090/metadata/2026-12-04/2026-12-04_18-38-03_inkling-2-mini-ninfer-5090_log_dump.txt \
    parse_docker_log_inkling.py
wrote .../2026-12-04_18-38-03_inkling-2-mini-ninfer-5090_log_dump.report.md  (lines=133 done=20 submitted=20 intervals=17 errors=0 unrecognized=9)
```

Both parsers emit the same report contract (S1 startup, S2 per-request, S3 throughput
timeline, S4 aggregates, S5 errors, S6 canary), rendered from each log's own timestamps.