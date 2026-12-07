#!/usr/bin/env python3
"""sglang_bench.py -- stdlib-only streaming benchmark for an SGLang
OpenAI-compatible server (POST {base-url}/chat/completions): TTFT -> prefill
tok/s, decode tok/s, prefix-cache reuse (cached_tokens). API key from env,
never printed. E.g. INFERENCE_API_KEY=... python3 sglang_bench.py --iterations 3
"""
import argparse, json, os, statistics, sys, time
import urllib.error, urllib.request

TIMEOUT = 600  # generous socket timeout (seconds)

PROMPTS = {
    "code": "Write a Python function that computes the edit distance between two strings, with type hints and a docstring, then explain the algorithm.",
    "prose": "Describe in detail how a compost heap works, from the perspective of the microorganisms.",
}

def die(msg):
    sys.stderr.write("FATAL: " + msg + "\n")
    sys.exit(2)

def build_request(args, prompt):
    body = {"model": args.model,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": args.max_tokens, "temperature": args.temperature,
            "stream": True, "stream_options": {"include_usage": True},
            # sparkDash DecodeBench runs with thinking OFF; Qwen4 would otherwise
            # reason first, inflating completion tokens and skewing decode tok/s.
            "chat_template_kwargs": {"enable_thinking": bool(getattr(args, "thinking", False))}}
    req = urllib.request.Request(
        args.base_url.rstrip("/") + "/chat/completions",
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json", "Accept": "text/event-stream"})
    key = os.environ.get(args.api_key_env, "")
    if key:
        req.add_header("Authorization", "Bearer " + key)
    return req

def run_one(req, prompt, label):
    """Stream one chat completion; return a metrics dict. Fatal connection /
    HTTP errors exit non-zero with a diagnostic that never contains the key."""
    t0 = time.perf_counter()
    ttft, chunks, parse_errors, usage, done = None, 0, 0, None, False

    def handle(line):
        nonlocal ttft, chunks, parse_errors, usage, done
        if not line.startswith("data:"):
            return  # ignore comments / blank / event / id lines
        payload = line[5:].strip()
        if payload == "[DONE]":
            done = True
            return
        try:
            obj = json.loads(payload)
        except json.JSONDecodeError:
            parse_errors += 1
            return
        if obj.get("usage"):
            usage = obj["usage"]
        for choice in obj.get("choices") or []:
            if (choice.get("delta") or {}).get("content"):
                if ttft is None:
                    ttft = time.perf_counter() - t0
                chunks += 1

    try:
        resp = urllib.request.urlopen(req, timeout=TIMEOUT)
    except urllib.error.HTTPError as e:
        try: body = e.read(400).decode("utf-8", "replace")
        except Exception: body = ""
        die("HTTP %s from %s\n  server said: %s\n  check --model, the API-key env var, and server health"
            % (e.code, e.url, body))
    except OSError as e:  # URLError / socket.timeout / connection refused / ...
        die("cannot reach %s: %s\n  is the SGLang server up and --base-url correct?"
            % (req.full_url, e))
    try:
        buf = b""
        while not done:
            raw = resp.readline()  # blocks for a full SSE line; handles \r\n
            if not raw:
                break
            buf += raw
            while b"\n" in buf:  # reassemble partial reads into lines
                line, _, buf = buf.partition(b"\n")
                handle(line.rstrip(b"\r").decode("utf-8", "replace"))
        if not done and buf.strip():  # trailing line without newline at EOF
            handle(buf.rstrip(b"\r").decode("utf-8", "replace"))
    finally:
        resp.close()
    total = time.perf_counter() - t0
    if ttft is None:
        return {"error": "%s: no completion tokens received in %.1fs" % (label, total)}
    u = usage or {}
    prompt_tokens = u.get("prompt_tokens") or max(1, len(prompt) // 4)
    # Authoritative token count from usage when present; chunk count as fallback
    # (chunks can undercount if the server streams multi-token chunks).
    out_tokens = u.get("completion_tokens") or chunks
    cached = (u.get("prompt_tokens_details") or {}).get("cached_tokens")
    decode_time = max(total - ttft, 1e-6)
    return {"ttft": ttft, "total": total, "out_tokens": out_tokens, "prompt_tokens": prompt_tokens,
            "decode_time": decode_time, "prefill_tps": prompt_tokens / ttft, "decode_tps": out_tokens / decode_time,
            "cached": cached, "cached_frac": cached / prompt_tokens if cached is not None else None,
            "parse_errors": parse_errors}

def fmt_iter(label, m):
    if m.get("error"):
        return "  [%s] FAILED: %s" % (label, m["error"])
    cached = ("n/a" if m["cached"] is None else
              "%d/%d (%.1f%%)" % (m["cached"], m["prompt_tokens"], 100 * m["cached_frac"]))
    extra = ("  [parse errors %d]" % m["parse_errors"] if m["parse_errors"] else "") + ("  [NO TOKENS]" if not m["out_tokens"] else "")
    return ("  [%s] TTFT %.3fs | prefill %.0f tok/s | decode %.1f tok/s (%d tok/%.2fs) | cached %s%s"
            % (label, m["ttft"], m["prefill_tps"], m["decode_tps"], m["out_tokens"],
               m["decode_time"], cached, extra))

def summarize(name, ms):
    ok = [m for m in ms if not m.get("error")]
    if not ok:
        print("  prompt '%s': NO successful iterations" % name, flush=True)
        return None
    tt = [m["ttft"] for m in ok]
    pre = [m["prefill_tps"] for m in ok]
    dec = [m["decode_tps"] for m in ok]
    fr = [m["cached_frac"] for m in ok if m["cached_frac"] is not None]
    cached = "%.1f%%" % (100 * statistics.mean(fr)) if fr else "n/a"
    q = lambda v: (statistics.mean(v), statistics.median(v), min(v), max(v))
    mt, md, mn, mx = q(tt)
    pt = statistics.mean(pre)
    dt, dd, dn, dx = q(dec)
    print("  prompt '%s' averages (n=%d):" % (name, len(ok)), flush=True)
    print("    TTFT (s):     mean %.3f | median %.3f | min %.3f | max %.3f" % (mt, md, mn, mx), flush=True)
    print("    prefill:      mean %.0f tok/s" % pt, flush=True)
    print("    decode tok/s: mean %.1f | median %.1f | min %.1f | max %.1f" % (dt, dd, dn, dx), flush=True)
    print("    cached fraction mean: %s" % cached, flush=True)
    return {"n": len(ok), "tt": (mt, md, mn, mx), "pre": pt,
            "dec": (dt, dd, dn, dx), "cached": cached}

def cache_test(args, names):
    name = names[0]
    # Unique-per-invocation suffix so send #1 is genuinely COLD (the main loop's
    # prompt differs, so no prefix-cache carryover); both sends share it, so
    # send #2 is a true exact-repeat cache hit.
    prompt = PROMPTS[name] + " [cache-test-%d]" % int(time.time())
    print("\n== prefix-cache test: prompt '%s' sent TWICE with identical content ==" % name, flush=True)
    ms = []
    for i in (1, 2):
        m = run_one(build_request(args, prompt), prompt, "%s cache #%d" % (name, i))
        print(fmt_iter("%s cache #%d" % (name, i), m), flush=True)
        ms.append(m)
    head = "- prefix-cache test (prompt '%s', 2nd identical request): " % name
    if ms[1].get("error"):
        return head + "inconclusive (%s)" % ms[1]["error"]
    pt, c = ms[1]["prompt_tokens"], ms[1].get("cached")
    if c is None or not pt:
        return head + "server did not report cached_tokens"
    frac = c / pt
    verdict = "WORKING" if frac >= 0.5 else "LOW -- check the server's prefix-cache config"
    warm = " (1st request cached %d/%d -- may already be warm from the loop above)" % (ms[0]["cached"], ms[0]["prompt_tokens"]) if ms[0].get("cached") is not None else ""
    return head + "cached %d/%d tokens (%.1f%%) -> %s%s" % (c, pt, 100 * frac, verdict, warm)

def main():
    ap = argparse.ArgumentParser(description="SGLang streaming benchmark (pure stdlib)")
    ap.add_argument("--base-url", default="http://localhost:8000/v1")
    ap.add_argument("--model", default="qwen4-35b-a3b")
    ap.add_argument("--api-key-env", default="INFERENCE_API_KEY")
    ap.add_argument("--prompts", choices=["code", "prose", "both"], default="both")
    ap.add_argument("--iterations", type=int, default=3)
    ap.add_argument("--max-tokens", type=int, default=2000)
    ap.add_argument("--temperature", type=float, default=0.0)
    ap.add_argument("--thinking", action="store_true",
                    help="enable thinking/reasoning (default: off, sparkDash-equivalent)")
    args = ap.parse_args()
    if args.iterations < 1:
        die("--iterations must be >= 1")
    names = ["code", "prose"] if args.prompts == "both" else [args.prompts]
    key = os.environ.get(args.api_key_env, "")
    print("=" * 66)
    print("SGLang streaming benchmark (pure stdlib) | model %s | base %s" % (args.model, args.base_url))
    print("api key: %s | prompts %s x%d | max_tokens %d | temperature %s"
          % ("loaded from env var " + args.api_key_env if key else "NOT SET -- no Authorization sent",
             ", ".join(names), args.iterations, args.max_tokens, args.temperature))
    print("=" * 66, flush=True)
    summaries = {}
    for name in names:
        print("\n== prompt '%s' x%d ==" % (name, args.iterations), flush=True)
        ms = []
        for i in range(1, args.iterations + 1):
            m = run_one(build_request(args, PROMPTS[name]), PROMPTS[name], "%s #%d" % (name, i))
            print(fmt_iter("%s %d/%d" % (name, i, args.iterations), m), flush=True)
            ms.append(m)
        summaries[name] = summarize(name, ms)
    cache_line = cache_test(args, names)
    print("\n" + "=" * 66)
    print("MARKDOWN SUMMARY (paste into the performance report)")
    print("=" * 66)
    print("\n### SGLang benchmark -- `%s`" % args.model)
    print("- endpoint `%s`; %d iteration(s)/prompt; max_tokens %d; temperature %s; streamed with include_usage"
          % (args.base_url, args.iterations, args.max_tokens, args.temperature))
    print("- decode tok/s counts streamed delta.content chunks (fallback usage.completion_tokens); cached from usage.prompt_tokens_details.cached_tokens")
    print("\n| prompt | iters | TTFT s mean/med/min/max | prefill tok/s mean | decode tok/s mean/med/min/max | cached % mean |")
    print("|---|---|---|---|---|---|")
    for name in names:
        s = summaries.get(name)
        if not s:
            print("| %s | - | no successful iterations | - | - | - |" % name)
            continue
        print("| %s | %d | %.3f/%.3f/%.3f/%.3f | %.0f | %.1f/%.1f/%.1f/%.1f | %s |"
              % (name, s["n"], s["tt"][0], s["tt"][1], s["tt"][2], s["tt"][3],
                 s["pre"], s["dec"][0], s["dec"][1], s["dec"][2], s["dec"][3], s["cached"]))
    print(cache_line)
    if not any(summaries.values()):
        die("no successful measurements at all -- see diagnostics above")
    print("\ndone.", flush=True)

if __name__ == "__main__":
    main()
