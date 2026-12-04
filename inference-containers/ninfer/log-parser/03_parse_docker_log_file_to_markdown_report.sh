#!/bin/bash
# =====================================================================
# STEP 3/3 — run the parser: NInfer docker-log dump -> Markdown report.
#
# Usage (works from any CWD):
#   bash <path-to>/ninfer/log-parser/03_parse_docker_log_file_to_markdown_report.sh \
#       <log_file> [output.md] [parser]
#
# Defaults:
#   output.md: <log_file>.report.md next to the input (01_docker_logs.txt -> ...)
#   parser:    parse_docker_log_qwen.py (qwen-3.8 logs). For an inkling-2-mini
#              dump pass parse_docker_log_inkling.py as the 3rd argument.
#
# The script prints a one-line count summary (lines/done/submitted/
# intervals/errors/unrecognized); sanity-check it against the raw log, e.g.
#   qwen:     `grep -c "done finish=" <log_file>`  / `grep -c "throughput interval" <log_file>`
#   inkling:  `grep -c "req#.* done" <log_file>`    / `grep -c "throughput | " <log_file>`
# =====================================================================
# Shared helpers + logging (see commonScripts/lib.sh)
# Absolute path of THIS script's dir, so lib.sh and the parser are found no
# matter where the caller invokes this script from.
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/../../../commonScripts/lib.sh"
# $1: log file — required; the :? suffix makes bash exit with a usage hint
#     if the argument is missing (fail fast, no empty parse).
input="${1:?Usage: 03_parse_docker_log_file_to_markdown_report.sh <log_file> [output.md] [parser]}"
# $2: optional output path; default derives from the input name (strip .txt).
# $3: optional parser script (default parse_docker_log_qwen.py).
# Bare parser as the 2nd arg is also accepted (then output uses the default).
if [[ "${2:-}" == *.py ]]; then
    parser="$2"
    output="${input%.txt}.report.md"
else
    parser="${3:-parse_docker_log_qwen.py}"
    output="${2:-${input%.txt}.report.md}"
fi
if [[ ! -f "$SCRIPT_DIR/$parser" ]]; then
    echo "error: parser not found: $SCRIPT_DIR/$parser" >&2
    echo "expected one of: parse_docker_log_qwen.py, parse_docker_log_inkling.py" >&2
    exit 1
fi
# Run the parser inside the conda env created by step 1; --no-capture-output
# keeps the parser's own stdout (the count summary) visible on the terminal.
conda run --no-capture-output -n testNInferLogParse python "$SCRIPT_DIR/$parser" "$input" -o "$output"
# Human-facing pointer to the result (the parser also prints its own line).
echo "Report: $output"