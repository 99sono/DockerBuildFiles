# SGLang log-parser

Toolchain that turns a raw `docker logs` dump of an SGLang serve container into one
self-contained Markdown performance report. Pure-stdlib Python (no pip packages),
run inside a dedicated conda env.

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

## Supported log grammar (to be filled in by the parser worker)

TODO (master): document the SGLang log line grammar once `parse_docker_log.py` lands —
timestamp styles, request/decode/sample line shapes, noise families, and how each
line is routed to its report bucket.
