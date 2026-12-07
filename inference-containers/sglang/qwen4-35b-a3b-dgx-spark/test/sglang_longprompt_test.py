#!/usr/bin/env python3
"""Long-prompt prefill/TTFT + exact-resend prefix-cache test.
Reuses the reviewed sglang_bench module (run_one/build_request/fmt_iter).
Key comes from env (INFERENCE_API_KEY), never printed."""
import sys, time, types
sys.path.insert(0, "/tmp/opencode")
import sglang_bench as sb

PARA = ("The history of machine computation begins not with accounting machines but with the "
        "accountants: a ledger, a column of figures, a rule for carrying the one, a method for "
        "summing a thousand lines without losing the remainder. Every general-purpose computer "
        "descends from that paperwork. When we speak of a model reading a long document, the same "
        "constraint appears in a new dress: the machine must hold the whole passage in view before "
        "it can answer a question about it, and the cost of holding grows with the passage. Some "
        "architectures cache what they have already read so that a second look is cheaper than the "
        "first; others re-read everything, honestly, from the beginning. The difference between "
        "those two habits is the difference between a conversation and an interrogation, and it is "
        "measured in milliseconds at the start of every turn, and in whole seconds when the "
        "passage is long and the turn is many.")

REPEATS = 65  # ~8-9K tokens of English prose
COLD_SUFFIX = " [prefill-test-cold %d] In one sentence, summarize the main claim of the passage above." % int(time.time())
WARM_SUFFIX = " [prefill-test-warm-fixed] In one sentence, summarize the main claim of the passage above."

args = types.SimpleNamespace(
    model="qwen4-35b-a3b", max_tokens=400, temperature=0.0, thinking=False,
    base_url="http://localhost:8000/v1", api_key_env="INFERENCE_API_KEY")

body = PARA * REPEATS
print("prompt body: %d chars, ~%d repeats" % (len(body), REPEATS), flush=True)

print("\n== cold long prompt (unique salt, no cache reuse possible) ==", flush=True)
cold = body + COLD_SUFFIX
m = sb.run_one(sb.build_request(args, cold), cold, "cold")
print(sb.fmt_iter("cold-long", m), flush=True)

print("\n== exact-resend x3 (identical content; prefix cache should kick in) ==", flush=True)
warm = body + WARM_SUFFIX
for i in (1, 2, 3):
    m = sb.run_one(sb.build_request(args, warm), warm, "warm#%d" % i)
    print(sb.fmt_iter("warm#%d" % i, m), flush=True)

print("\ndone.", flush=True)
