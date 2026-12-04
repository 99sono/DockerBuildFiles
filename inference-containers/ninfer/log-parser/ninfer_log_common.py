#!/usr/bin/env python3
"""Shared helpers for the NInfer log parsers.

Format-agnostic building blocks reused by the per-model parsers
(parse_docker_log_qwen.py, parse_docker_log_inkling.py):

- percentile/statistics helpers (pctl, stat_row)
- number parsing (parse_rate, int_comma)
- table rendering (md_table)
- report boilerplate (header_lines, errors_lines, canary_lines)
- CLI skeleton (run_cli)

NOTHING in this file knows the qwen-3.8 or inkling-2-mini log grammar.
Each parser keeps its own LINE/payload patterns, parse() and build_report().
"""
import argparse    # CLI skeleton (run_cli)
import math        # pctl() nearest-rank percentile (no numpy dependency)
import re          # parse_rate() number parsing
import statistics  # median for the distributions table
from datetime import datetime  # header timestamp


# =====================================================================
# STATISTICS
# =====================================================================

def pctl(vals, p):
    """Nearest-rank percentile (p in 0..100), numpy-free.

    Ranks sorted values and picks index ceil(p/100 * n) - 1, clamped to
    [0, n-1] so p=0 -> min and p=100 -> max. Returns None for empty
    input so callers can render a dash instead of crashing.
    """
    if not vals:
        return None
    v = sorted(vals)
    return v[max(0, min(len(v) - 1, math.ceil(p / 100 * len(v)) - 1))]


def stat_row(label, vals, unit, nd=1):
    """Render one distributions table row: n / mean / median / min / max / p95.

    nd  = decimals to show (0 for ms/tokens, 1 for tok/s and %, 2 for s)
    unit = free-text unit label; empty vals -> dash-filled row.
    """
    if not vals:
        return f"| {label} | 0 | — | — | — | — | — | {unit} |"
    return (f"| {label} | {len(vals)} | {sum(vals)/len(vals):.{nd}f} | {statistics.median(vals):.{nd}f} | "
            f"{min(vals):.{nd}f} | {max(vals):.{nd}f} | {pctl(vals, 95):.{nd}f} | {unit} |")


# =====================================================================
# NUMBER PARSING
# =====================================================================

def parse_rate(text):
    """Parse a rate token: '7.41k' -> 7410.0, '23.8' -> 23.8, '5.0 k' -> 5000.0.

    'k'/'K' suffix multiplies by 1000; anything else is returned as-is.
    Returns None for empty/unparseable input so callers can render a dash.
    """
    m = re.match(r"\s*([\d.]+)\s*([kK])?\s*(?:tok/s|tok\s*/\s*s)?\s*$", text or "")
    if not m:
        m = re.match(r"\s*([\d.]+)\s*([kK])?", text or "")
        if not m:
            return None
    val = float(m.group(1))
    if m.group(2):
        val *= 1000.0
    return val


def int_comma(text):
    """Parse a comma-separated token: '14,688' -> 14688. Returns None if unparseable."""
    m = re.search(r"(\d[\d,]*)", text or "")
    if not m:
        return None
    try:
        return int(m.group(1).replace(",", ""))
    except ValueError:
        return None


# =====================================================================
# MARKDOWN RENDERING
# =====================================================================

def md_table(headers, rows):
    """Render a Markdown table: header row + separator + data rows.

    rows are lists of cell values (already formatted strings).
    """
    lines = ["| " + " | ".join(str(h) for h in headers) + " |",
             "| " + " | ".join(["---"] * len(headers)) + " |"]
    for r in rows:
        lines.append("| " + " | ".join(str(c) for c in r) + " |")
    return lines


def header_lines(src, total, first, last, requests_summary):
    """The report's top matter: title, generated stamp, counts.

    first/last are the min/max timestamps of the parsed log (or None).
    requests_summary is a pre-built one-liner (both parsers share the shape).
    """
    return [f"# NInfer Docker Log Report — `{src}`\n",
            f"- generated: {datetime.now():%Y-%m-%d %H:%M:%S}",
            f"- input lines: {total} | log range: {first} → {last} (container clock)",
            f"- {requests_summary}\n"]


def errors_lines(errs):
    """Section S5: one bullet per failure, or a 'none' placeholder."""
    lines = ["## 5. Errors\n"]
    if errs:
        for e in errs:
            lines.append(f"- req {e['req']}: {e['what']} at {e['ts']}")
    else:
        lines.append("_none_")
    lines.append("")
    return lines


def canary_lines(unrecognized, max_show=15):
    """Section S6: the canary. Truncates the dump to max_show lines, always shows the count."""
    lines = ["## 6. Unrecognized lines\n"]
    if unrecognized:
        lines.append(f"{len(unrecognized)} lines did not match any known pattern (typically container boilerplate/banner):\n")
        lines.append("```")
        for n, raw in unrecognized[:max_show]:
            lines.append(f"L{n}: {raw}")
        if len(unrecognized) > max_show:
            lines.append(f"... and {len(unrecognized) - max_show} more")
        lines.append("```")
    else:
        lines.append("_none — every line matched a known pattern_")
    return lines


# =====================================================================
# CLI
# =====================================================================

def default_out(log_file):
    """The default report path: <input>.report.md next to the input."""
    return (log_file[:-4] + ".report.md" if log_file.endswith(".txt")
            else log_file + ".report.md")


def summarize(d):
    """One-line classification summary printed after a parse.

    Doubles as the quick sanity check of the canary: compare against
    `grep -c <req done line> <log_file>` / `grep -c throughput <log_file>`.
    """
    return (f"lines={d['total']} done={len(d['dones'])} submitted={len(d['subs'])} "
            f"intervals={len(d['thrs'])} errors={len(d['errs'])} unrecognized={len(d['unrecognized'])}")


def run_cli(*, description, parse_fn, build_fn):
    """Shared CLI skeleton for both parsers.

    parse_fn(log_file) -> dict of parsed structures
    build_fn(d, src)   -> markdown string
    """
    ap = argparse.ArgumentParser(description=description)
    ap.add_argument("log_file")
    ap.add_argument("-o", "--output", default=None,
                    help="output markdown (default: <input>.report.md)")
    a = ap.parse_args()
    out = a.output or default_out(a.log_file)
    d = parse_fn(a.log_file)
    with open(out, "w") as f:
        f.write(build_fn(d, a.log_file))
    print(f"wrote {out}  ({summarize(d)})")
