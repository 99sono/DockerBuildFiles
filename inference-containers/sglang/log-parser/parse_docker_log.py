#!/usr/bin/env python3
"""SGLang docker-log -> Markdown performance report.

Raw `docker logs` dump of an SGLang serve container (target + optional DFlash2
draft, e.g. Qwen4-35B-A3B-NVFP4 on the DGX Spark) -> one Markdown report:

    S1 Startup      stage timeline (first log line -> "fired up"), selected
                    server_args keys, engine-reported timings
    S2 Memory       weight loads (target/draft), KV pools, mamba cache, GPU
                    mem at ready
    S3 Prefill      batch count, input throughput, prefix-cache hit rate
    S4 Decode       batch count, gen throughput
    S5 DFlash2      accept-len / accept-rate vs the block-8 ceiling (~9)
    S6 HTTP access  uvicorn summary + non-2xx failures
    S7 Noise+Canary recognized boilerplate families (counted) + every line
                    that matched NOTHING (the canary; must be 0 on a good log)

LINE GRAMMAR (verified against the 2026-12-07 bring-up dump): timestamped lines
look like  [2026-12-07 18:08:28 PID134] <payload>  (" PIDnnn" optional). The
regexes below ARE the spec: PREFILL/DECODE batch metrics; ~20 startup facts
(server_args={...} is ONE huge single-line dict — only a few keys are
extracted, never parsed; Load weight begin/end x2; KV Cache is allocated x2;
Mamba Cache; DFLASH draft runner; max_total_num_tokens=...; Engine startup
timings; the INFO: Uvicorn/Started/Waiting/complete lines; "The server is
fired up and ready to roll!"); and uvicorn access lines. Everything else
(tqdm bars, TileLang/torch.compile/data-race warnings, transformers/muse_vr_
plugin chatter, ...) lands in named NOISE families, counted in S7, so the
canary holds only truly unexpected lines.

DESIGN: pure stdlib (argparse/re/statistics/datetime), single pass; every non-empty
line routes to exactly one bucket. Lines split on "\n" ONLY (tqdm writes
\r-separated updates on one physical line). "Container start" = first timestamped
line (the opening `image fix:` line carries none).

USAGE:  python3 parse_docker_log.py <log_file> [-o output.md]   (default: <input>.report.md)
"""
import argparse
import re
import statistics
from datetime import datetime


# ===== LINE-GRAMMAR PATTERNS =====
# TS splits "[YYYY-MM-DD HH:MM:SS PIDnnn] payload"; the " PIDnnn" part is
# optional (http/tokenizer lines carry none). Everything below matches the
# payload with the timestamp already stripped.
TS = re.compile(r"^\[(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})(?: (PID\d+))?\]\s*(.*)$")

# Prefill batch sample (one per prefill step):
PREFILL = re.compile(
    r"Prefill batch, #new-seq: (\d+), #new-token: (\d+), #cached-token: (\d+), "
    r"full token usage: ([\d.]+), mamba usage: ([\d.]+), #running-req: (\d+), "
    r"#queue-req: (\d+), #pending-token: (\d+), cuda graph: (\w+), "
    r"input throughput \(token/s\): ([\d.]+)")

# Decode batch sample (one per decode interval):
DECODE = re.compile(
    r"Decode batch, #running-req: (\d+), #full token: (\d+), full token usage: ([\d.]+), "
    r"mamba num: (\d+), mamba usage: ([\d.]+), accept len: ([\d.]+), accept rate: ([\d.]+), "
    r"cuda graph: (\w+), gen throughput \(token/s\): ([\d.]+), #queue-req: (\d+)")

# uvicorn access line:
ACCESS = re.compile(r'INFO:\s+(\S+):(\d+)\s+-\s+"(\w+)\s+(\S+)\s+HTTP/[\d.]+"\s+(\d{3})\s*(.*)')

# Startup one-shot facts (checked in order inside handle_facts):
F_IMAGE_FIX = re.compile(r"^image fix: applied to (.+)$")
F_GPU_PROBE = re.compile(r"Reported total GPU memory per device \(MiB\): \[(\d+)\]")
F_ARGS = re.compile(r"^server_args=(\{.*\})$")
F_W_BEGIN = re.compile(r"^Load weight begin\. avail mem=([\d.]+) GB")
F_W_END = re.compile(
    r"^Load weight end\. elapsed=([\d.]+) s, type=([^,]+),.*?avail mem=([\d.]+) GB, mem usage=([\d.]+) GB")
F_INIT_PAR = re.compile(r"^Init parallel (begin|ends)\.?(?: elapsed=([\d.]+) s)?$")
F_DFLASH_INI = re.compile(r"^Initialized DFLASH draft runner\..*?block_size=(\d+)")
F_DFLASH_RDY = re.compile(r"^DFLASH draft runner ready")
F_MAMBA = re.compile(
    r"^Mamba Cache is allocated\. max_mamba_cache_size: (\d+), conv_state size: ([\d.]+)GB, ssm_state size: ([\d.]+)GB")
F_KV = re.compile(r"^KV Cache is allocated\. dtype: (\S+), #tokens: (\d+), K size: ([\d.]+) GB, V size: ([\d.]+) GB")
F_POOL_END = re.compile(r"^Memory pool end\. avail mem=([\d.]+) GB")
F_GRAPH = re.compile(r"^Capture (\w+) (\w+) CUDA graph (begin|end)\.(.*)$")
F_SIZING = re.compile(
    r"^max_total_num_tokens=(\d+), chunked_prefill_size=(\d+), max_prefill_tokens=(\d+), "
    r"max_running_requests=(\d+), context_len=(\d+), available_gpu_mem=([\d.]+) GB")
F_ENG_TIME = re.compile(r"^Engine startup timings \(s\): (.+)$")
F_UVICORN = re.compile(r"^INFO:\s+Uvicorn running on (\S+)")
F_PROC = re.compile(r"^INFO:\s+Started server process \[(\d+)\]")
F_WAIT = re.compile(r"^INFO:\s+Waiting for application startup\.")
F_APP_OK = re.compile(r"^INFO:\s+Application startup complete\.")
F_FIRED = re.compile(r"^The server is fired up and ready to roll!")
F_SAMPLING = re.compile(r"^Using default chat sampling params from model generation config: (.+)$")

# Only these keys are pulled from the giant single-line server_args dict (never parse the whole dict).
SERVER_ARG_KEYS = (
    "model_path", "served_model_name", "context_length",
    "speculative_algorithm", "speculative_dflash_block_size",
    "mem_fraction_static", "max_running_requests",
)

# Known repetitive boilerplate families (S7 noise, counted to keep the canary
# clean). Checked in order against the RAW line, first match wins — progress
# bars can carry embedded warnings; fact lines never reach this table.
NOISE = [
    ("progress-bar", re.compile(r"Multi-thread loading shards|Capturing (?:prefill shape|batches)|%\|")),
    ("data-race-warning", re.compile(r"Warning: Data race detected")),
    ("warning-detail", re.compile(r"^ {2}\w+(?:\[\d+\])?(?:\$\d+)? = \d+$")),
    ("warning-hint", re.compile(r"^If you believe this is a false positive")),
    ("warning-continuation", re.compile(r"^ {2}\S")),
    ("python-warning", re.compile(r"\.py:\d+: \w*Warning:")),
    ("torch-inductor", re.compile(r"^\[rank\d+\]:[WI]\d")),
    ("tilelang", re.compile(r"\[TileLang:")),
    ("transformers-rope", re.compile(r"^\[transformers\]")),
    ("muse-vr-plugin", re.compile(r"muse_vr_plugin:")),
    ("flashinfer-autotune", re.compile(r"FlashInfer autotune|Prewarmed FlashInfer")),
    ("gdn-kernels", re.compile(r"\bGDN\b")),
    ("qsa", re.compile(r"\bQSA\b")),
    ("dflash-detail", re.compile(r"DFLASH|Draft metadata")),
    ("checkpoint-detect", re.compile(r"Detected .* checkpoint")),
    ("model-loader", re.compile(r"ModelOptModelLoader|already quantized")),
    ("multimodal-info", re.compile(r"Multimodal")),
    ("chat-template", re.compile(r"chat template")),
    ("torchcodec", re.compile(r"torchcodec")),
    ("memory-baseline", re.compile(r"Memory baseline taken")),
    ("attention-backend", re.compile(r"[Aa]ttention.*backend|attn output gate")),
    ("radix-cache", re.compile(r"Radix Cache|Tree cache")),
    ("qwen4-vl-processor", re.compile(r"Qwen4VLProcessor")),
    ("replayssm", re.compile(r"replayssm")),
    ("kernel-warm", re.compile(r"Warmed .* kernel")),
    ("kv-budget-reserve", re.compile(r"Reserving .* of the KV budget")),
]


# ===== SMALL HELPERS =====

def clip(s: str, n: int = 88) -> str:
    return s if len(s) <= n else s[: n - 1] + "…"


def fmt_dur(secs: float) -> str:  # 509.0 -> '8m 29s'
    m, s = divmod(int(round(secs)), 60)
    return f"{m}m {s:02d}s"


def stat_row(label: str, vals: list, unit: str, nd: int = 2) -> str:  # n/mean/median/min/max row
    if not vals:
        return f"| {label} | 0 | — | — | — | — | {unit} |"
    return (f"| {label} | {len(vals)} | {statistics.mean(vals):.{nd}f} | "
            f"{statistics.median(vals):.{nd}f} | {min(vals):.{nd}f} | {max(vals):.{nd}f} | {unit} |")


STAT_HDR = "| metric | n | mean | median | min | max | unit |\n|---|---|---|---|---|---|---|"


# ===== CORE PARSER PIPELINE (single pass) =====

def handle_facts(d: dict, rest: str, ts) -> bool:
    """Route one startup-fact line; True if matched (appends a timeline entry)."""
    tl = d["timeline"]
    m = F_IMAGE_FIX.match(rest)
    if m: tl.append((ts, "image fix applied", m.group(1))); return True
    m = F_GPU_PROBE.search(rest)
    if m:
        d["gpu_total_mib"] = int(m.group(1))
        tl.append((ts, "GPU memory probe", f"total {m.group(1)} MiB")); return True
    m = F_ARGS.match(rest)
    if m:
        for k in SERVER_ARG_KEYS:
            km = re.search(rf"'{k}': ('[^']*'|[\d.]+|None)", m.group(1))
            d["server_args"][k] = km.group(1).strip("'") if km else "?"
        tl.append((ts, "server_args logged", "selected keys extracted (S1)")); return True
    m = F_W_BEGIN.match(rest)
    if m: tl.append((ts, "weight load begin", f"avail mem {m.group(1)} GB")); return True
    m = F_W_END.match(rest)
    if m:
        el, wtype, avail, mem = m.groups()
        role = "draft" if "draft" in wtype.lower() else "target"
        d["weights"].append({"role": role, "type": wtype, "elapsed": float(el),
                             "avail": float(avail), "mem": float(mem)})
        tl.append((ts, f"weight load end ({role})", f"{mem} GB in {el} s, avail {avail} GB"))
        return True
    m = F_INIT_PAR.match(rest)
    if m: tl.append((ts, f"init parallel {m.group(1)}", f"elapsed {m.group(2)} s" if m.group(2) else "")); return True
    m = F_DFLASH_INI.match(rest)
    if m: tl.append((ts, "DFLASH draft runner initialized", f"block_size={m.group(1)}")); return True
    m = F_DFLASH_RDY.match(rest)
    if m: tl.append((ts, "DFLASH draft runner ready", "")); return True
    m = F_MAMBA.match(rest)
    if m:
        slots, conv, ssm = m.groups()
        d["mamba"] = {"slots": int(slots), "conv": float(conv), "ssm": float(ssm)}
        tl.append((ts, "mamba cache allocated", f"{slots} slots, conv {conv} GB + ssm {ssm} GB"))
        return True
    m = F_KV.match(rest)
    if m:
        dtype, tokens, k, v = m.groups()
        # Pools are allocated in order: the target's pool first, the draft's
        # second (the draft model is loaded second).
        role = "target" if not d["kv_pools"] else "draft"
        d["kv_pools"].append({"role": role, "dtype": dtype, "tokens": int(tokens),
                              "k": float(k), "v": float(v)})
        tl.append((ts, f"KV cache allocated ({role})", f"{int(tokens):,} tokens, K {k} GB / V {v} GB"))
        return True
    m = F_POOL_END.match(rest)
    if m: tl.append((ts, "memory pool end", f"avail mem {m.group(1)} GB")); return True
    m = F_GRAPH.match(rest)
    if m:
        who, what, phase, tail = m.groups()
        el = re.search(r"elapsed=([\d.]+) s", tail)
        det = f"elapsed {el.group(1)} s" if el else clip(tail.strip(), 80)
        tl.append((ts, f"capture {who} {what} CUDA graph {phase}", det)); return True
    m = F_SIZING.match(rest)
    if m:
        d["sizing"] = {"max_total_num_tokens": int(m.group(1)), "chunked_prefill": int(m.group(2)),
                       "max_prefill_tokens": int(m.group(3)), "max_running": int(m.group(4)),
                       "context_len": int(m.group(5)), "avail_gb": float(m.group(6))}
        tl.append((ts, "sizing summary", f"max_total_num_tokens={m.group(1)}, "
                  f"context_len={m.group(5)}, avail {m.group(6)} GB")); return True
    m = F_ENG_TIME.match(rest)
    if m:
        d["engine_timings"] = m.group(1)
        tl.append((ts, "engine startup timings", clip(m.group(1), 80))); return True
    for rx, label, det in ((F_UVICORN, "uvicorn running", "{}"), (F_PROC, "server process started", "pid {}"),
                           (F_WAIT, "waiting for application startup", ""), (F_APP_OK, "application startup complete", "")):
        m = rx.match(rest)
        if m: tl.append((ts, label, det.format(m.group(1)) if det else "")); return True
    m = F_FIRED.match(rest)
    if m:
        d["ready_ts"] = ts
        tl.append((ts, "READY — server fired up", "The server is fired up and ready to roll!")); return True
    m = F_SAMPLING.match(rest)
    if m: tl.append((ts, "chat sampling defaults", clip(m.group(1), 80))); return True
    return False


def handle_line(d: dict, raw: str, lineno: int) -> None:
    """Classify one raw line into exactly one bucket."""
    m = TS.match(raw)
    if m:
        ts = datetime.strptime(m.group(1), "%Y-%m-%d %H:%M:%S")
        if d["first_ts"] is None:
            d["first_ts"] = ts
        rest = m.group(3)
    else:
        ts, rest = None, raw
    # 1. batch metrics
    m = PREFILL.search(rest)
    if m:
        g = m.groups()
        d["prefill"].append({"ts": ts, "new_seq": int(g[0]), "new_tok": int(g[1]), "cached_tok": int(g[2]),
                             "running": int(g[5]), "queue": int(g[6]), "pending": int(g[7]),
                             "cuda": g[8] == "True", "tput": float(g[9])})
        return
    m = DECODE.search(rest)
    if m:
        g = m.groups()
        d["decode"].append({"ts": ts, "running": int(g[0]), "full_tok": int(g[1]), "mamba_num": int(g[3]),
                            "accept_len": float(g[5]), "accept_rate": float(g[6]), "cuda": g[7] == "True",
                            "tput": float(g[8]), "queue": int(g[9])})
        return
    # 2. startup facts
    if handle_facts(d, rest, ts):
        return
    # 3. HTTP access
    m = ACCESS.search(rest)
    if m:
        d["accesses"].append({"ts": ts, "peer": f"{m.group(1)}:{m.group(2)}", "method": m.group(3),
                              "path": m.group(4), "status": m.group(5), "reason": m.group(6)})
        return
    # 4. known noise families (matched against the RAW line)
    for name, rx in NOISE:
        if rx.search(raw):
            d["noise"][name] = d["noise"].get(name, 0) + 1
            return
    # 5. canary: nothing matched
    d["unrecognized"].append((lineno, clip(raw, 120)))


def parse(path: str) -> dict:
    """Single pass over the log; returns every collected bucket."""
    d = {"total": 0, "nonempty": 0, "timeline": [], "server_args": {}, "weights": [],
         "kv_pools": [], "mamba": None, "gpu_total_mib": None, "sizing": None,
         "engine_timings": None, "first_ts": None, "ready_ts": None,
         "prefill": [], "decode": [], "accesses": [], "noise": {}, "unrecognized": []}
    with open(path, encoding="utf-8", errors="replace", newline="") as f:
        # newline="" -> NO translation: tqdm's \r-separated updates stay on one
        # physical line (splitting them fragments bars, disagrees with `wc -l`).
        data = f.read()
    data = data[:-1] if data.endswith("\n") else data
    for lineno, raw in enumerate(data.split("\n"), 1):
        d["total"] += 1
        if not raw.strip():
            continue
        d["nonempty"] += 1
        handle_line(d, raw.rstrip("\r"), lineno)
    return d


# ===== REPORT RENDERING =====

def build_report(d: dict, src: str) -> str:
    L = []
    add = L.append
    add(f"# SGLang log report — `{src}`")
    add("")
    add(f"_Parsed {datetime.now():%Y-%m-%d %H:%M} by parse_docker_log.py — single pass, pure stdlib; "
        f"{d['nonempty']} non-empty of {d['total']} lines routed to exactly one bucket._")
    add("")
    # ---- S1 startup timeline ----
    add("## S1 · Startup timeline")
    add("")
    add("| time (UTC) | stage | detail |")
    add("|---|---|---|")
    for ts, label, detail in d["timeline"]:
        add(f"| {ts.strftime('%H:%M:%S') if ts else '—'} | {label} | {detail} |")
    add("")
    if d["first_ts"] and d["ready_ts"]:
        secs = (d["ready_ts"] - d["first_ts"]).total_seconds()
        add(f"**Container start → ready: {fmt_dur(secs)} ({secs:.0f} s)** — first timestamped line "
            f"{d['first_ts']:%H:%M:%S} → fired-up {d['ready_ts']:%H:%M:%S}. (The opening `image fix:` "
            f"line carries no timestamp; the first TS line is the practical container start.)")
    else:
        add("**Container start → ready:** n/a (no timestamped start/ready markers)")
    if d["engine_timings"]:
        add("")
        add(f"**Engine-reported timings (s):** `{d['engine_timings']}`")
    if d["server_args"]:
        add("")
        add("**server_args (selected keys):**")
        add("")
        add("| key | value |")
        add("|---|---|")
        for k, v in d["server_args"].items():
            add(f"| {k} | {v} |")
    # ---- S2 memory ----
    add("")
    add("## S2 · Memory")
    add("")
    add("| item | value |")
    add("|---|---|")
    for w in d["weights"]:
        add(f"| weight load — {w['role']} ({w['type']}) | {w['mem']:.2f} GB in {w['elapsed']:.2f} s |")
    for p in d["kv_pools"]:
        add(f"| KV pool — {p['role']} | {p['tokens']:,} tokens, K {p['k']:.2f} GB / V {p['v']:.2f} GB ({p['dtype']}) |")
    if d["mamba"]:
        m = d["mamba"]
        add(f"| mamba cache | {m['slots']} slots, conv {m['conv']:.2f} GB + ssm {m['ssm']:.2f} GB |")
    if d["gpu_total_mib"]:
        add(f"| GPU memory total | {d['gpu_total_mib']:,} MiB |")
    if d["sizing"]:
        s = d["sizing"]
        add(f"| sizing at ready | max_total_num_tokens {s['max_total_num_tokens']:,}, chunked_prefill "
            f"{s['chunked_prefill']:,}, max_prefill_tokens {s['max_prefill_tokens']:,}, max_running_requests "
            f"{s['max_running']}, context_len {s['context_len']:,} |")
        add(f"| available GPU mem at ready | {s['avail_gb']:.2f} GB |")
    # ---- S3 prefill ----
    pf = d["prefill"]
    new_sum = sum(x["new_tok"] for x in pf)
    cached_sum = sum(x["cached_tok"] for x in pf)
    tot = new_sum + cached_sum
    hit = 100.0 * cached_sum / tot if tot else 0.0
    add("")
    add("## S3 · Prefill")
    add("")
    add(f"**{len(pf)} prefill batches.**")
    add("")
    add(STAT_HDR)
    add(stat_row("input throughput", [x["tput"] for x in pf], "token/s"))
    add("")
    add(f"**Prefix-cache hit rate:** {cached_sum:,} cached vs {new_sum:,} new tokens → "
        f"{hit:.1f}% of all prefill tokens served from cache "
        f"(largest batch: {max((x['new_tok'] for x in pf), default=0):,} new tokens).")
    # ---- S4 decode ----
    dc = d["decode"]
    add("")
    add("## S4 · Decode")
    add("")
    add(f"**{len(dc)} decode batches.**")
    add("")
    add(STAT_HDR)
    add(stat_row("gen throughput", [x["tput"] for x in dc], "token/s"))
    # ---- S5 DFlash2 acceptance ----
    add("")
    add("## S5 · DFlash2 acceptance")
    add("")
    add(STAT_HDR)
    add(stat_row("accept len", [x["accept_len"] for x in dc], "tokens/step"))
    add(stat_row("accept rate", [x["accept_rate"] for x in dc], "ratio"))
    add("")
    add(f"> DFlash2 block size {d['server_args'].get('speculative_dflash_block_size', '?')} → ceiling "
        f"≈ 9 accepted tokens per verify window (block + 1 bonus). Observed max accept len: "
        f"{max((x['accept_len'] for x in dc), default=0.0):.2f}.")
    # ---- S6 HTTP access ----
    acc = d["accesses"]
    fails = [a for a in acc if not a["status"].startswith("2")]
    add("")
    add("## S6 · HTTP access")
    add("")
    add(f"{len(acc)} requests logged; {len(fails)} non-2xx.")
    if fails:
        add("")
        add("| time | peer | method | path | status |")
        add("|---|---|---|---|---|")
        for a in fails:
            t = a["ts"].strftime("%H:%M:%S") if a["ts"] else "—"
            add(f"| {t} | {a['peer']} | {a['method']} | {a['path']} | {a['status']} {a['reason']} |")
    # ---- S7 noise + canary ----
    add("")
    add("## S7 · Recognized noise & canary")
    add("")
    add("| family | count |")
    add("|---|---|")
    for name in sorted(d["noise"], key=d["noise"].get, reverse=True):
        add(f"| {name} | {d['noise'][name]} |")
    add("")
    un = d["unrecognized"]
    if un:
        add(f"**Unrecognized lines (canary): {len(un)}** — the log format changed; extend the grammar "
            f"in `parse_docker_log.py` (samples below):")
        add("")
        add("| line | content |")
        add("|---|---|")
        for lineno, snip in un[:20]:
            add(f"| {lineno} | `{snip}` |")
    else:
        add("**Unrecognized lines (canary): 0** — every non-empty line matched the grammar. ✓")
    return "\n".join(L) + "\n"


# ===== CLI ENTRY POINT =====

def main() -> None:
    """CLI entrypoint: parse -> build_report -> write -> print summary."""
    ap = argparse.ArgumentParser(description="Parse an SGLang docker-log dump into a Markdown report.")
    ap.add_argument("log_file", help="Path to the raw SGLang log dump (.txt)")
    ap.add_argument("-o", "--output", default=None,
                    help="Output markdown path (default: <input>.report.md)")
    args = ap.parse_args()
    out = args.output or (
        args.log_file[:-4] + ".report.md" if args.log_file.endswith(".txt") else args.log_file + ".report.md")
    d = parse(args.log_file)
    with open(out, "w", encoding="utf-8") as f:
        f.write(build_report(d, args.log_file))
    print(
        f"wrote {out}  (lines={d['total']} prefill={len(d['prefill'])} decode={len(d['decode'])} "
        f"access={len(d['accesses'])} noise={sum(d['noise'].values())} unrecognized={len(d['unrecognized'])})")


if __name__ == "__main__":
    main()