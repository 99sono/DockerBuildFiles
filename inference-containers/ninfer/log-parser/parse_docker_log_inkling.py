#!/usr/bin/env python3
"""NInfer docker-log -> Markdown performance report (inkling-2-mini).

WHAT THIS TOOL DOES
===================
Takes a raw `docker logs <container>` dump of the inkling-2-mini NInfer serve
container (RTX 5090) and turns it into one self-contained Markdown report:

    S1  Startup       - boot facts: weights, engine, KV arena, capacity, speculative
    S2  Per-request   - one row per request (started + done, paired by req id)
    S3  Timeline      - the 5-second throughput-interval samples, verbatim
    S4  Aggregates    - single-session performance, per-request distributions,
                        cache-mode breakdown, speculative acceptance vs prompt size
    S5  Errors        - every "req#N response failed during transport" line
    S6  Unrecognized  - every line no pattern matched. THIS IS THE CANARY:
                        if S6 grows, the log format changed and a pattern
                        below needs updating.

INPUT LINE GRAMMAR
==================
Every non-empty, non-banner line looks like:

    <timestamp>  INFO  <payload>

One clock (container clock); the payload is one of:

    configuration  serve                    <- untimestamped config block, skipped
    starting engine / initializing runtime / calibrating speculative execution
    loading weights | 18.3 GiB
    weights ready | 18.3 GiB | 4.8s | 3.84 GiB/s
    engine ready | inkling-2-mini | total 29.4s | weights 18.3 GiB | CUDA sync spin
    capacity | kv fp8 | linear state fp32 | 1 ranks | 2 active lanes
    context | device 10.4 GiB across 1 rank | KV ~485,737 tokens | ~1.9 x 262144-token contexts
    context | history on | checkpoint interval 8192 tokens
    speculative | dspark | adaptive | draft window 7 | target widths 1, 2, 4, 8 | calibrated 28 anchors across 2 contexts in 1.2s
    rank 0 | node 0 device 0 | budget 30.2 GiB | runtime 11.3 GiB | startup free 0 B
    runtime initialized | 370 ms
    speculative execution calibrated | 1.2s
    CUDA graph memory calibrated | 21.2s
    listening on http://0.0.0.0:8000 | model inkling-2-mini | auth bearer
    req#1 started | openai-chat stream | 9 messages | max output 32,000 | thinking template default | tools 11
    req#1 done | openai-chat | stop token | prompt 14,688 | output 26 | cache 0 (0.0%) | TTFT 2.1s | total 2.3s | prefill 7.41k tok/s | decode 106.8 tok/s | dspark accepted 7/59 (11.9%), bypass 9
    throughput | 5.0s | prefill 2.93k tok/s (14,688 tok) | decode 5.0 tok/s (25 tok) | running 0 | batch 1.00 | chunk 283 ms | step 13.0 ms | draft accepted 7/59 (11.9%), bypass 9 | host 12.4% (623 ms)
    req#N response failed during transport | HTTP 499 | client disconnected

Banner lines (CUDA banner before the first timestamp) and the config block
are consumed, not matched: banner -> S6, config block is skipped silently.

DESIGN DECISIONS
================
* Pure stdlib (re / datetime / math / statistics): no pip packages, so the
  conda env is reproducible with zero network dependencies.
* Request pairing: `started` and `done` lines are keyed by the integer req
  id "req#N", so a request that errored can still be listed (via S2/S5).
* Nothing is silently dropped: any timestamped line no pattern matched lands
  in S6 with its 1-based line number.
* The host "|" timestamps used by the qwen parser don't exist here; this is a
  single-clock format.

USAGE
=====
    python3 parse_docker_log_inkling.py <log_file> [-o output.md]
    # default output: <log_file>.report.md (log.txt -> log.report.md)

Sibling note: the qwen-3.8-27b model has its own parser
(parse_docker_log_qwen.py). Both share helpers via ninfer_log_common.py.
"""
import re          # line-grammar patterns defined below
from datetime import datetime  # timestamp parsing + session-span math

from ninfer_log_common import (header_lines, errors_lines, canary_lines,
                               stat_row, run_cli, parse_rate, int_comma)

# =====================================================================
# LINE-GRAMMAR PATTERNS
# =======================================================================
# Group numbers referenced below (d[1], d[4]...) are the capture groups of
# these patterns, in order. Keep in sync if ninfer-serve changes its log
# format; report section S6 (unrecognized lines) is the canary that tells
# you when they diverged.

LINE = re.compile(r"^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\.\d{3})\s+INFO\s+(.*)$")
#   <ts> INFO <payload>  -- splits every timestamped raw line

DONE = re.compile(
    r"req#(\d+) done \| ([\w-]+) \| (stop token|cancelled|tool calls \d+) \| "
    r"prompt ([\d,]+) \| output ([\d,]+) \| cache ([\d,]+) \(([\d.]+)%(?:, (\w+))?\) \| "
    r"TTFT ([\d.]+) ?(ms|s) \| total ([\d.]+) ?(ms|s) \| "
    r"prefill ([\d.]+[kK]?) tok/s \| decode ([\d.]+[kK]?) tok/s"
    r"(?: \| dspark accepted ([\d,]+)/([\d,]+) \(([\d.]+)%\)(?:, bypass (\d+))?)?")
#   request completion. g1=req  g2=method  g3=finish(stop token|cancelled|tool calls N)
#   g4=prompt tok  g5=output tok  g6=cached tok  g7=cache %  g8=cache mode (optional)
#   g9=TTFT val  g10=TTFT unit  g11=total val  g12=total unit
#   g13=prefill (k suffix)  g14=decode (k suffix)
#   g15=accepted  g16=drafts  g17=accept %  g18=bypass (optional)

SUB = re.compile(
    r"req#(\d+) started \| ([\w-]+) (stream|non-stream) \| (\d+) messages \| "
    r"max output ([\d,]+) \| thinking template (\S+) \| tools (\d+)")
#   request submission. g1=req  g2=method  g3=stream mode  g4=messages
#   g5=max output (client)  g6=thinking template  g7=tools

THR = re.compile(
    r"throughput \| ([\d.]+)s \|(?: prefill ([\d.]+[kK]?) tok/s \(([\d,]+) tok\) \|)?"
    r" decode ([\d.]+[kK]?) tok/s \(([\d,]+) tok\) \| running (\d+)"
    r"(?: \(([\w-]+) (\d+)\))? \| batch ([\d.]+)(?: \| chunk ([\d.]+) ms)? "
    r"\| step ([\d.]+) ms(?: \| draft accepted ([\d,]+)/([\d,]+) \(([\d.]+)%\)(?:, bypass (\d+))?)? "
    r"\| host ([\d.]+)% \(([\d.]+) ?(ms|s)\)")
#   periodic 5s server sample. g1=interval  g2=prefill  g3=prefill tok
#   g4=decode  g5=decode tok  g6=running  g7=running state (optional)
#   g8=state count (optional)  g9=batch  g10=chunk (optional)
#   g11=step  g12=accepted  g13=drafts  g14=accept %  g15=bypass
#   g16=host %  g17=host ms (or s)  g18=host unit

ERR = re.compile(r"req#(\d+) response failed during transport \| (.*)$")
#   request failure transport. g1=req  g2=detail (\"HTTP 499 | client disconnected\")

KV_CTX = re.compile(
    r"context \| device ([\d.]+) GiB across (\d+) rank "
    r"\| KV ~([\d,]+) tokens \| ~([\d.]+) x ([\d,]+)-token contexts")
#   boot: KV arena sizing. g1=device GiB  g2=ranks  g3=tokens  g4=contexts
#   g5=per-context tokens

CTX_HIST = re.compile(r"context \| history (on|off) \| checkpoint interval ([\d,]+) tokens")
#   boot: prefix-reuse/checkpoint policy. g1=on/off  g2=interval

READY = re.compile(r"engine ready \| ([\w.-]+) \| total ([\d.]+)s \| weights ([\d.]+) GiB")
#   boot: engine ready line. g1=model id  g2=total boot s  g3=weights GiB

WEIGHTS_READY = re.compile(r"weights ready \| ([\d.]+) GiB \| ([\d.]+)s \| ([\d.]+) GiB/s")
#   boot: weight-load time. g1=weights GiB  g2=seconds  g3=GiB/s

LOADING = re.compile(r"loading weights \| ([\d.]+) GiB")
#   boot: loading phase (matched & discarded; weights_ready is the authoritative one)

CUDA_GRAPH = re.compile(r"CUDA graph memory calibrated \| ([\d.]+)s")
#   boot: CUDA graph calibration time

RUNTIME = re.compile(r"runtime initialized \| ([\d.]+) ?(ms|s)")
#   boot: runtime init time

SPEC_CAL = re.compile(r"speculative execution calibrated \| ([\d.]+)s")
#   boot: speculative-execution calibration time

CAPACITY = re.compile(r"capacity \| kv (\S+) \| linear state (\S+) \| (\d+) ranks \| (\d+) active lanes")
#   boot: memory dtypes + lanes. g1=KV dtype  g2=linear state dtype  g3=ranks
#   g4=active lanes

SPEC_CONF = re.compile(
    r"speculative \| ([\w-]+) \| (\w+) \| draft window (\d+) "
    r"\| target widths ([\d,\s]+) \| calibrated (\d+) anchors across (\d+) contexts in ([\d.]+)s")
#   boot: speculative-decoding configuration. g1=backend  g2=length policy
#   g3=draft window  g4=target widths  g5=calibrated anchors  g6=contexts
#   g7=calibration s

RANK = re.compile(
    r"rank (\d+) \| node (\d+) device (\d+) \| budget ([\d.]+) GiB "
    r"\| runtime ([\d.]+) GiB \| startup free ([\d.]+) B")
#   boot: rank budget. g1=rank  g2=node  g3=device  g4=budget GiB
#   g5=runtime GiB  g6=startup free B

LISTEN = re.compile(r"listening on (\S+) \| model ([\w.-]+) \| auth (\w+)")
#   boot: serve endpoint + registered model id + auth mode

EMPTY_PAYLOAD = re.compile(r"^\s*$")
#   bare "INFO" line with an empty payload (config block marker) -> skip

BANNER = re.compile(r"^(==========|== CUDA ==|CUDA Version|Container image Copyright|This container image|By pulling|https://|A copy of this|$)")
#   untimestamped container banner -> S6 canary

CONFIG_HEADER = re.compile(r"^configuration\s+serve\s*$")
#   untimestamped config-block opener -> consume the block silently

PLAIN_BOOT = re.compile(r"^(starting engine|initializing runtime|calibrating speculative execution)$")
#   boot lines with no payload worth capturing (matched & discarded)

BUCKETS = [("<10k", 0, 10000), ("10-30k", 10000, 30000), ("30-60k", 30000, 60000), (">60k", 60000, 10**9)]
#   prompt-size buckets for the S4.4 speculative-decoding table


# =====================================================================
# SMALL HELPERS (see ninfer_log_common.py)
# =======================================================================

# =====================================================================
# PARSER
# =======================================================================


def parse(path):
    """Single pass over the log file; returns a dict of parsed structures.

    Returned keys (see build_report() for how each is rendered):
        subs         {req_id: {req, method, stream, messages, max_output, tools, ts}}
        dones        {req_id: {req, method, finish, prompt, output, cache, cache_pct,
                               cache_mode, ttft_ms, total_s, prefill, decode,
                               spec_accepted, spec_drafts, spec_pct, bypass, ts}}
        thrs         [{ts, interval, prefill, prefill_tok, decode, decode_tok,
                       running, running_state, running_count, batch, chunk_ms,
                       step_ms, spec_accepted, spec_drafts, spec_pct, bypass,
                       host_pct, host_ms}, ...]  (log order)
        errs         [{req, what, ts}, ...]
        weights      {gib, s, mib_s} or None      (boot: weight load)
        cuda_graph   seconds (float or None)
        runtime_init seconds (float or None)
        spec_cal     seconds (float or None)
        engine       {model, total_s, weights_gib} or None
        kv           {device_gib, ranks, tokens, contexts_x, tokens_per_context} or None
        ctx_history  {on, interval_tokens} or None
        capacity     {kv_dtype, linear_dtype, ranks, lanes} or None
        spec_conf    {backend, policy, draft_window, widths, anchors, contexts, cal_s} or None
        rank0        {rank, node, device, budget_gib, runtime_gib, free_b} or None
        listen       {url, model, auth} or None
        unrecognized [(line_no, raw_text), ...]  -> report section S6
        total        non-empty line count
        first/last   min/max timestamp seen (container clock)

    All timestamps are the container clock; there is no separate host clock
    in this format.
    """
    subs, dones, thrs, errs = {}, {}, [], []
    weights = cuda_graph = runtime_init = spec_cal = engine = None
    kv = ctx_history = capacity = spec_conf = rank0 = listen = None
    unrecognized, total = [], 0          # S6 canary + non-empty line count
    first, last = None, None             # log-range bounds
    in_config_block = False              # consumed silently (no canary)

    def add_ts(t):
        nonlocal first, last
        first = t if first is None else min(first, t)
        last = t if last is None else max(last, t)

    with open(path) as f:
        for n, raw in enumerate(f, 1):
            raw = raw.rstrip("\n")
            if not raw.strip():
                continue                # blank lines are skipped, not counted
            total += 1

            # -- layer 1: split "<ts> INFO <payload>" ----------------------
            m = LINE.match(raw)
            if not m:
                if raw.lstrip().startswith("configuration"):
                    in_config_block = True
                    continue            # config block opener -> consume silently
                if in_config_block:
                    continue            # any untimestamped line inside the block
                # No timestamp at all -> unmatched (banner lines) -> S6
                unrecognized.append((n, raw))
                continue
            in_config_block = False      # timestamped line ends the block
            ts_str, msg = m.group(1), m.group(2).strip()
            if not msg:
                continue                # timestamped line with empty payload
            t = datetime.strptime(ts_str, "%Y-%m-%d %H:%M:%S.%f")
            add_ts(t)

            # -- layer 2: classify the payload -------------------------------
            # Most-specific anchor first; `continue` at the first hit means
            # each line is counted exactly once.
            d = DONE.search(msg)
            if d:
                # "req#N done ..." — completion line.
                spec_accepted = spec_drafts = spec_pct = spec_bypass = None
                if d.group(15) is not None:
                    spec_accepted = int_comma(d.group(15))
                    spec_drafts = int_comma(d.group(16))
                    spec_pct = float(d.group(17))
                    spec_bypass = int(d.group(18)) if d.group(18) else None
                ttft_unit, total_unit = d.group(10), d.group(12)
                ttft_ms = float(d.group(9)) * (1.0 if ttft_unit == "ms" else 1000.0)
                total_s = float(d.group(11)) * (1.0 / 1000.0 if total_unit == "ms" else 1.0)
                dones[int(d.group(1))] = dict(
                    req=int(d.group(1)), method=d.group(2), finish=d.group(3),
                    prompt=int_comma(d.group(4)), output=int_comma(d.group(5)),
                    cache=int_comma(d.group(6)), cache_pct=float(d.group(7)),
                    cache_mode=d.group(8),
                    ttft_ms=ttft_ms, total_s=total_s,
                    prefill=parse_rate(d.group(13)), decode=parse_rate(d.group(14)),
                    spec_accepted=spec_accepted, spec_drafts=spec_drafts,
                    spec_pct=spec_pct, bypass=spec_bypass, ts=t)
                continue
            s = SUB.search(msg)
            if s:
                # "req#N started ..." — submission line; pair it with its done line later.
                subs[int(s.group(1))] = dict(
                    req=int(s.group(1)), method=s.group(2), stream=s.group(3),
                    messages=int(s.group(4)), max_output=int_comma(s.group(5)),
                    thinking=s.group(6), tools=int(s.group(7)), ts=t)
                continue
            p = THR.search(msg)
            if p:
                # Periodic 5s sample; keep log order.
                prefill_tok = int_comma(p.group(3))
                decode_tok = int_comma(p.group(5))
                host_val = float(p.group(17))
                thrs.append(dict(
                    ts=t, interval=float(p.group(1)),
                    prefill=parse_rate(p.group(2)) if p.group(2) else None,
                    prefill_tok=prefill_tok,
                    decode=parse_rate(p.group(4)) if p.group(4) else None,
                    decode_tok=decode_tok,
                    running=int(p.group(6)),
                    running_state=p.group(7), running_count=int(p.group(8)) if p.group(8) else None,
                    batch=float(p.group(9)),
                    chunk_ms=float(p.group(10)) if p.group(10) else None,
                    step_ms=float(p.group(11)),
                    spec_accepted=int_comma(p.group(12)) if p.group(12) else None,
                    spec_drafts=int_comma(p.group(13)) if p.group(13) else None,
                    spec_pct=float(p.group(14)) if p.group(14) else None,
                    bypass=int(p.group(15)) if p.group(15) else None,
                    host_pct=float(p.group(16)),
                    host_val=host_val, ts_unit=p.group(18)))
                continue
            e = ERR.search(msg)
            if e:
                errs.append(dict(req=int(e.group(1)), what=e.group(2), ts=t))
                continue
            k = KV_CTX.search(msg)
            if k:
                kv = dict(device_gib=float(k.group(1)), ranks=int(k.group(2)),
                          tokens=int_comma(k.group(3)), contexts_x=float(k.group(4)),
                          tokens_per_context=int_comma(k.group(5)))
                continue
            kh = CTX_HIST.search(msg)
            if kh:
                ctx_history = dict(on=(kh.group(1) == "on"),
                                   interval_tokens=int_comma(kh.group(2)))
                continue
            r = READY.search(msg)
            if r:
                engine = dict(model=r.group(1), total_s=float(r.group(2)),
                              weights_gib=float(r.group(3)))
                continue
            w = WEIGHTS_READY.search(msg)
            if w:
                weights = dict(gib=float(w.group(1)), s=float(w.group(2)),
                                gib_s=float(w.group(3)))
                continue
            if LOADING.search(msg):
                continue                # matched & discarded (weights_ready is authoritative)
            c = CUDA_GRAPH.search(msg)
            if c:
                cuda_graph = float(c.group(1))
                continue
            rt = RUNTIME.search(msg)
            if rt:
                runtime_init = float(rt.group(1)) * (1.0 / 1000.0 if rt.group(2) == "ms" else 1.0)
                continue
            sc = SPEC_CAL.search(msg)
            if sc:
                spec_cal = float(sc.group(1))
                continue
            cp = CAPACITY.search(msg)
            if cp:
                capacity = dict(kv_dtype=cp.group(1), linear_dtype=cp.group(2),
                                ranks=int(cp.group(3)), lanes=int(cp.group(4)))
                continue
            sf = SPEC_CONF.search(msg)
            if sf:
                spec_conf = dict(backend=sf.group(1), policy=sf.group(2),
                                  draft_window=int(sf.group(3)),
                                  widths=sf.group(4).strip(),
                                  anchors=int(sf.group(5)),
                                  contexts=int(sf.group(6)),
                                  cal_s=float(sf.group(7)))
                continue
            rk = RANK.search(msg)
            if rk:
                rank0 = dict(rank=int(rk.group(1)), node=int(rk.group(2)),
                              device=int(rk.group(3)),
                              budget_gib=float(rk.group(4)),
                              runtime_gib=float(rk.group(5)),
                              free_b=float(rk.group(6)))
                continue
            ls = LISTEN.search(msg)
            if ls:
                listen = dict(url=ls.group(1), model=ls.group(2), auth=ls.group(3))
                continue
            if PLAIN_BOOT.match(msg):
                continue                # boot line we know: matched & discarded
            # Fallback: no pattern matched -> section S6 (canary, never dropped).
            unrecognized.append((n, raw))
    return dict(subs=subs, dones=dones, thrs=thrs, errs=errs, weights=weights,
                cuda_graph=cuda_graph, runtime_init=runtime_init, spec_cal=spec_cal,
                engine=engine, kv=kv, ctx_history=ctx_history, capacity=capacity,
                spec_conf=spec_conf, rank0=rank0, listen=listen,
                unrecognized=unrecognized, total=total, first=first, last=last)


# =====================================================================
# SESSION AGGREGATES
# =======================================================================

def single_session(d):
    """Compute the S4.1 single-session numbers.

    Assumes the log covers ONE chat session. Same math as the qwen parser:

    actual work = sum(prompt - cache) tokens truly pre-filled
    effective rate = actual work / sum((prompt - cache) / prefill)
    busy time = sum(total)                GPU time spent serving
    """
    subs, dones = d["subs"], d["dones"]
    if not subs or not dones:
        return None
    t0 = min(s["ts"] for s in subs.values())    # first submitted
    t1 = max(x["ts"] for x in dones.values())   # last done
    span = (t1 - t0).total_seconds()
    sp = sum(x["prompt"] for x in dones.values())   # total prompt tok (with overlap)
    sg = sum(x["output"] for x in dones.values())   # total generated tok
    sc = sum(x["cache"] for x in dones.values())    # total cached (skipped) tok
    sw = sum(x["total_s"] for x in dones.values())  # total serving time (s)
    actual = sp - sc                                # tokens actually re-prefilled
    pt = sum((x["prompt"] - x["cache"]) / x["prefill"]
              for x in dones.values() if x["prefill"] and x["prompt"] > x["cache"])
    return dict(span=span, sp=sp, sg=sg, sc=sc, sw=sw, actual=actual,
                hit=100.0 * sc / sp if sp else 0.0,
                busy=100.0 * sw / span if span else 0.0,
                gen_rate=sg / sw if sw else 0.0,
                eff_prefill=actual / pt if pt else None,
                t0=t0, t1=t1)


# =====================================================================
# REPORT BUILDER
# =======================================================================

def build_report(d, src):
    """Assemble the final Markdown string from parse() output.

    Layout is fixed (sections S1-S6, see the module docstring). Every cell
    that could be missing renders an em-dash / "_none_" so the report never
    crashes on a log lacking a startup line or an errored-only request.
    """
    L = []
    subs, dones = d["subs"], d["dones"]
    ts = lambda t: t.strftime("%H:%M:%S")

    # ---- header / summary line -----------------------------------------
    L += header_lines(src, d["total"], d["first"], d["last"],
                      f"requests: {len(subs)} submitted / {len(dones)} completed / "
                      f"{len(d['errs'])} errored | throughput samples: {len(d['thrs'])}")

    # ---- S1 startup facts (all optional; skip the table if none found) ----
    L.append("## 1. Startup\n")
    rows = []
    if d["listen"]:
        rows.append(f"| endpoint | {d['listen']['url']} (model: {d['listen']['model']}, auth: {d['listen']['auth']}) |")
    if d["engine"]:
        e = d["engine"]
        rows.append(f"| engine ready | model {e['model']} | total boot {e['total_s']} s | weights {e['weights_gib']} GiB |")
    if d["weights"]:
        w = d["weights"]
        rows.append(f"| weights loaded | {w['gib']} GiB in {w['s']} s ({w['gib_s']} GiB/s) |")
    if d["cuda_graph"] is not None:
        rows.append(f"| CUDA graph calibration | {d['cuda_graph']} s |")
    if d["runtime_init"] is not None:
        rows.append(f"| runtime initialized | {d['runtime_init'] * 1000:.0f} ms |")
    if d["spec_cal"] is not None:
        rows.append(f"| speculative calibration | {d['spec_cal']} s |")
    if d["capacity"]:
        c = d["capacity"]
        rows.append(f"| capacity | kv {c['kv_dtype']} | linear state {c['linear_dtype']} | {c['ranks']} ranks | {c['lanes']} active lanes |")
    if d["kv"]:
        k = d["kv"]
        rows.append(f"| KV arena | ~{k['tokens']:,} tokens (~{k['device_gib']} GiB across {k['ranks']} rank) |")
        rows.append(f"| contexts | ~{k['contexts_x']} x {k['tokens_per_context']:,}-token contexts |")
    if d["spec_conf"]:
        s = d["spec_conf"]
        rows.append(f"| speculative | {s['backend']} | {s['policy']} | draft window {s['draft_window']} | widths {s['widths']} | calibrated {s['anchors']} anchors across {s['contexts']} contexts ({s['cal_s']} s) |")
    if d["rank0"]:
        r = d["rank0"]
        rows.append(f"| rank {r['rank']} (node {r['node']} device {r['device']}) | budget {r['budget_gib']} GiB | runtime {r['runtime_gib']} GiB | startup free {r['free_b']:.0f} B |")
    if d["ctx_history"]:
        h = d["ctx_history"]
        rows.append(f"| context history | {'on' if h['on'] else 'off'} | checkpoint interval {h['interval_tokens']:,} tokens |")
    if rows:
        L += ["| field | value |", "|---|---|"] + rows + [""]
    else:
        L.append("_no startup lines found_\n")

    # ---- S2 one row per request --------------------------------------------
    L.append("## 2. Per-request table\n")
    L.append("| req | status | finish | msgs | prompt | output | cache | cache % | TTFT ms | total s | prefill t/s | decode t/s | spec % | bypass |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for req in sorted(set(subs) | set(dones)):
        s, x = subs.get(req), dones.get(req)
        if x is None:
            e = next((e for e in d["errs"] if e["req"] == req), None)
            L.append(f"| {req} | **{e['what'] if e else 'incomplete'}** | {'—' * 12} |")
            continue
        spec = f"{x['spec_pct']:.1f}" if x["spec_pct"] is not None else "—"
        e = next((e for e in d["errs"] if e["req"] == req), None)
        L.append("| " + " | ".join([str(req), "done†" if e else "done", x["finish"],
                                    str(s["messages"]) if s else "—",
                                    f"{x['prompt']:,}", f"{x['output']:,}",
                                    f"{x['cache']:,}", f"{x['cache_pct']:.1f}",
                                    f"{x['ttft_ms']:.0f}", f"{x['total_s']:.2f}",
                                    f"{x['prefill']:.1f}" if x["prefill"] else "—",
                                    f"{x['decode']:.1f}" if x["decode"] else "—",
                                    spec,
                                    str(x["bypass"]) if x["bypass"] is not None else "—"]) + " |")
    L.append("")
    if d["errs"]:
        L.append("_† request also recorded an error (see §5)_\n")

    # ---- S3 verbatim 5s samples, log order ---------------------------------
    L.append("## 3. Throughput interval timeline\n")
    L.append("_Rows appear in log-file order (throughput lines race; timestamps are not strictly monotonic)._\n")
    L.append("| time | window | prefill t/s (tok) | decode t/s (tok) | running | batch | chunk ms | step ms | spec % | host % |")
    L.append("|---|---|---|---|---|---|---|---|---|---|")
    for p in d["thrs"]:
        pf = f"{p['prefill']:.1f} ({p['prefill_tok']:,})" if p["prefill"] is not None else "—"
        dc = f"{p['decode']:.1f} ({p['decode_tok']:,})" if p["decode"] is not None else "—"
        running = str(p["running"])
        if p["running_state"]:
            running += f" ({p['running_state']} {p['running_count']})"
        chunk = f"{p['chunk_ms']:.1f}" if p["chunk_ms"] is not None else "—"
        spec = f"{p['spec_pct']:.1f}" if p["spec_pct"] is not None else "—"
        host = f"{p['host_pct']:.1f}% ({p['host_val']:g} {p['ts_unit']})"
        L.append(f"| {ts(p['ts'])} | {p['interval']:.1f} s | {pf} | {dc} | {running} | {p['batch']:.2f} | "
                 f"{chunk} | {p['step_ms']:.1f} | {spec} | {host} |")
    L.append("")

    # ---- S4 aggregates -----------------------------------------------------
    L.append("## 4. Aggregate statistics\n")
    L.append("### 4.1 Single-session performance\n")
    ss = single_session(d)
    if ss:
        L += ["| metric | value |", "|---|---|",
              f"| active span (first submitted → last done) | {ss['span']:.1f} s |",
              f"| total prompt tokens | {ss['sp']:,} |",
              f"| total generated tokens | {ss['sg']:,} |",
              f"| tokens actually re-prefilled (prompt − cache) | {ss['actual']:,} |",
              f"| session cache-hit rate | {ss['hit']:.1f}% |",
              f"| busy time (Σ total) | {ss['sw']:.1f} s ({ss['busy']:.1f}% of span) |",
              (f"| effective prefill rate | {ss['eff_prefill']:.1f} tok/s |" if ss["eff_prefill"] else "| effective prefill rate | — |"),
              f"| busy-time generation rate (Σoutput / Σtotal) | {ss['gen_rate']:.1f} tok/s |",
              f"| wall-clock generation rate (Σoutput / span) | {ss['sg']/ss['span']:.1f} tok/s |",
              ""]
    else:
        L.append("_not enough data_\n")

    # ---- S4.2 per-request distributions -----------------------------------
    L.append("### 4.2 Per-request distributions\n")
    L.append("| metric | n | mean | median | min | max | p95 | unit |")
    L.append("|---|---|---|---|---|---|---|---|")
    L.append(stat_row("ttft", [x["ttft_ms"] for x in dones.values()], "ms", 0))
    L.append(stat_row("prefill", [x["prefill"] for x in dones.values() if x["prefill"]], "tok/s", 0))
    L.append(stat_row("decode", [x["decode"] for x in dones.values() if x["decode"]], "tok/s", 1))
    L.append(stat_row("total", [x["total_s"] for x in dones.values()], "s", 2))
    L.append(stat_row("prompt size", [x["prompt"] for x in dones.values()], "tok", 0))
    L.append(stat_row("output size", [x["output"] for x in dones.values()], "tok", 0))
    L.append(stat_row("speculative acceptance", [x["spec_pct"] for x in dones.values() if x["spec_pct"] is not None], "%", 1))
    L.append("")

    # ---- S4.3 cache-mode breakdown ------------------------------------------
    L.append("### 4.3 Cache-mode breakdown\n")
    L.append("| cache mode | n | prompt tok | output tok | cache tok | cache hit % | mean TTFT ms |")
    L.append("|---|---|---|---|---|---|---|")
    modes = {}
    for x in dones.values():
        m = modes.setdefault(x["cache_mode"] or "—", [0, 0, 0, 0, 0.0])
        m[0] += 1; m[1] += x["prompt"]; m[2] += x["output"]; m[3] += x["cache"]; m[4] += x["ttft_ms"]
    for mode in sorted(modes, key=lambda k: -modes[k][0]):
        n, p, g, c, t = modes[mode]
        L.append(f"| {mode} | {n} | {p:,} | {g:,} | {c:,} | {100*c/p:.1f}% | {t/n:.0f} |")
    L.append("")

    # ---- S4.4 speculative acceptance vs prompt size -------------------------
    L.append("### 4.4 Speculative acceptance vs prompt size\n")
    L.append("| prompt bucket | n | mean prompt | mean spec % | mean decode t/s | mean bypass |")
    L.append("|---|---|---|---|---|---|")
    for label, lo, hi in BUCKETS:
        sel = [x for x in dones.values() if lo <= x["prompt"] < hi and x["spec_pct"] is not None]
        if not sel:
            continue
        L.append(f"| {label} | {len(sel)} | {sum(x['prompt'] for x in sel)/len(sel):.0f} | "
                 f"{sum(x['spec_pct'] for x in sel)/len(sel):.1f} | {sum(x['decode'] for x in sel)/len(sel):.1f} | "
                 f"{sum(x['bypass'] for x in sel if x['bypass'] is not None)/len(sel):.1f} |")
    L.append("")

    # ---- S5 errors ---------------------------------------------------------
    L += errors_lines(d["errs"])

    # ---- S6 unrecognized lines (the canary) --------------------------------
    L += canary_lines(d["unrecognized"])
    return "\n".join(L) + "\n"


# =====================================================================
# CLI ENTRY POINT
# =======================================================================

if __name__ == "__main__":
    # parse -> build_report -> write -> print a one-line count summary.
    # The printed counts double as a quick sanity check: compare them with
    # `grep -c "done" <log_file>` / `grep -c "throughput" <log_file>` on the
    # raw log to confirm nothing was misclassified.
    run_cli(description="Parse an NInfer (inkling-2-mini) docker-log dump into a Markdown report.",
            parse_fn=parse, build_fn=build_report)
