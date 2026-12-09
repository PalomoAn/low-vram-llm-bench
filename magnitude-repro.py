#!/usr/bin/env python3
"""
Minimal reproduction: Magnitude chat completions with long prompts on a slow GPU.

Sends one streaming chat completion per prompt size and reports the prompt tokens,
time to first token, decode speed, the error (if any) and how many
"amdgpu: ring gfx timeout" kernel messages appeared during the request.

    python3 magnitude-repro.py                       # 1k, 2k, 4k, 8k tokens, 2 attempts each
    python3 magnitude-repro.py --sizes 4000 --attempts 3
    python3 magnitude-repro.py --model hf:LiquidAI/LFM2.5-8B-A1B-GGUF/LFM2.5-8B-A1B-Q4_K_M.gguf
    python3 magnitude-repro.py --ollama hf.co/unsloth/Qwen3.5-4B-GGUF:UD-IQ3_XXS   # same prompts on Ollama

Run one engine at a time: unload the other first (`magnitude models stop <id>` or
`ollama stop <tag>`), otherwise both share the GPU's memory and the numbers are meaningless.

Standard library only. Reading the kernel log needs `journalctl -k` access (systemd-journal
group or root); without it the timeout column shows "n/a".
"""
import argparse, json, subprocess, sys, time, urllib.error, urllib.request

DEFAULT_MODEL = "hf:unsloth/Qwen3.5-4B-GGUF/Qwen3.5-4B-UD-IQ3_XXS.gguf"

# A realistic, deterministic chunk of Python. Repeated with a counter so the prompt
# isn't trivially compressible. Roughly 295 tokens per chunk with the Qwen3.5 tokenizer.
CHUNK = '''
def load_records_{i}(path, min_score={i}):
    """Load CSV records from path and keep rows whose score is at least min_score."""
    import csv
    rows = []
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            try:
                score = float(row.get("score", "nan"))
            except ValueError:
                continue
            if score >= min_score:
                rows.append({{"id": row["id"], "name": row["name"].strip(), "score": score}})
    rows.sort(key=lambda r: (-r["score"], r["name"]))
    return rows


class Cache{i}:
    def __init__(self, capacity={i} + 8):
        self.capacity = capacity
        self.data = {{}}
        self.order = []

    def get(self, key):
        if key not in self.data:
            return None
        self.order.remove(key)
        self.order.append(key)
        return self.data[key]

    def put(self, key, value):
        if key in self.data:
            self.order.remove(key)
        elif len(self.data) >= self.capacity:
            oldest = self.order.pop(0)
            del self.data[oldest]
        self.data[key] = value
        self.order.append(key)
'''
TOKENS_PER_CHUNK = 295
QUESTION = "\n\nIn two sentences: what does this module do?"


def build_prompt(target_tokens):
    n = max(1, round(target_tokens / TOKENS_PER_CHUNK))
    return "".join(CHUNK.format(i=i) for i in range(n)) + QUESTION


def ring_timeouts_since(since):
    try:
        out = subprocess.run(["journalctl", "-k", "--no-pager", "-q", "--since", since],
                             capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if out.returncode != 0:
        return None
    return sum("ring gfx timeout" in line for line in out.stdout.splitlines())


def magnitude_request(url, model, prompt, max_tokens, timeout):
    body = {"model": model, "messages": [{"role": "user", "content": prompt}],
            "max_tokens": max_tokens, "temperature": 0, "seed": 42, "stream": True,
            "stream_options": {"include_usage": True}, "reasoning_effort": "none"}
    return stream(f"{url}/inference/v1/chat/completions", body, timeout, openai=True)


def ollama_request(url, model, prompt, max_tokens, ctx, timeout):
    body = {"model": model, "messages": [{"role": "user", "content": prompt}], "stream": True,
            "think": False, "options": {"temperature": 0, "seed": 42, "num_predict": max_tokens,
                                        "num_ctx": ctx}}
    return stream(f"{url}/api/chat", body, timeout, openai=False)


def stream(url, body, timeout, openai):
    req = urllib.request.Request(url, data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    t0 = time.perf_counter(); t_first = None; text = []; usage = {}; error = None
    try:
        resp = urllib.request.urlopen(req, timeout=timeout)
    except urllib.error.HTTPError as e:
        msg = e.read().decode("utf-8", "replace")
        if openai and "reasoning" in msg.lower():  # model can't disable reasoning: retry without
            body.pop("reasoning_effort", None)
            req = urllib.request.Request(url, data=json.dumps(body).encode(),
                                         headers={"Content-Type": "application/json"})
            resp = urllib.request.urlopen(req, timeout=timeout)
        else:
            return {"error": f"HTTP {e.code} {msg[:200]}", "e2e_s": time.perf_counter() - t0}
    except (OSError, TimeoutError) as e:  # no response headers at all, e.g. queued behind a hung request
        return {"error": f"no response: {type(e).__name__}: {e}"[:200], "e2e_s": time.perf_counter() - t0}
    try:
        with resp:
            for raw in resp:
                # SSE keep-alive lines reset the socket timeout, so also cap the whole request.
                if time.perf_counter() - t0 > timeout:
                    error = f"no answer within {timeout} s (stream kept open by keep-alives)"; break
                line = raw.decode("utf-8", "replace").strip()
                if openai:
                    if not line.startswith("data:") or line[5:].strip() == "[DONE]":
                        continue
                    obj = json.loads(line[5:])
                    if obj.get("error"):
                        error = json.dumps(obj["error"])[:200]; break
                    usage = obj.get("usage") or usage
                    for ch in obj.get("choices") or []:
                        d = ch.get("delta") or {}
                        piece = d.get("content") or d.get("reasoning_content") or d.get("reasoning")
                        if piece:
                            t_first = t_first or time.perf_counter()
                            text.append(d.get("content") or "")
                else:
                    if not line:
                        continue
                    obj = json.loads(line)
                    if obj.get("error"):
                        error = str(obj["error"])[:200]; break
                    m = obj.get("message") or {}
                    if m.get("content") or m.get("thinking"):
                        t_first = t_first or time.perf_counter()
                        text.append(m.get("content") or "")
                    if obj.get("done"):
                        usage = {"prompt_tokens": obj.get("prompt_eval_count"),
                                 "completion_tokens": obj.get("eval_count")}
    except Exception as e:  # dropped connection, timeout, bad JSON
        error = error or f"{type(e).__name__}: {e}"[:200]
    t_end = time.perf_counter()
    n = usage.get("completion_tokens") or 0
    return {"error": error, "prompt_tokens": usage.get("prompt_tokens"),
            "ttft_s": (t_first - t0) if t_first else None,
            "decode_tps": (n - 1) / (t_end - t_first) if t_first and n > 1 and t_end > t_first else None,
            "e2e_s": t_end - t0, "text": "".join(text).strip()}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", default=DEFAULT_MODEL, help="Magnitude model id")
    ap.add_argument("--url", default="http://127.0.0.1:10100", help="Magnitude URL")
    ap.add_argument("--ollama", metavar="TAG", help="run the same prompts on Ollama with this model tag instead")
    ap.add_argument("--ollama-url", default="http://127.0.0.1:11434")
    ap.add_argument("--sizes", default="1000,2000,4000,8000", help="target prompt sizes in tokens")
    ap.add_argument("--attempts", type=int, default=2, help="requests per size (2nd one shows retry behaviour)")
    ap.add_argument("--max-tokens", type=int, default=64)
    ap.add_argument("--timeout", type=int, default=900, help="seconds per request, in total")
    ap.add_argument("--pause", type=int, default=30, help="seconds between requests (lets the GPU cool)")
    ap.add_argument("--dry-run", action="store_true", help="only print the prompt sizes")
    a = ap.parse_args()

    sizes = [int(s) for s in a.sizes.split(",")]
    engine = f"ollama {a.ollama}" if a.ollama else f"magnitude {a.model}"
    print(f"engine: {engine}")
    other = "magnitude" if a.ollama else "ollama"
    print(f"note: make sure no model is loaded in {other}, or both engines share the GPU's memory")
    print(f"{'target':>7} {'try':>3} {'prompt':>7} {'TTFT s':>8} {'tok/s':>6} {'ring t/o':>8}  result")
    for size in sizes:
        prompt = build_prompt(size)
        for attempt in range(1, a.attempts + 1):
            if a.dry_run:
                print(f"{size:>7} {attempt:>3} {len(prompt):>6}c")
                continue
            since = time.strftime("%Y-%m-%d %H:%M:%S")
            if a.ollama:
                ctx = max(2048, int(size * 1.25) + a.max_tokens)
                r = ollama_request(a.ollama_url, a.ollama, prompt, a.max_tokens, ctx, a.timeout)
            else:
                r = magnitude_request(a.url, a.model, prompt, a.max_tokens, a.timeout)
            to = ring_timeouts_since(since)
            fmt = lambda v, p=1: "—" if v is None else f"{v:.{p}f}"
            result = f"ERROR after {r['e2e_s']:.0f} s: {r['error']}" if r["error"] else (repr(r["text"][:60]) or "(reasoning only)")
            print(f"{size:>7} {attempt:>3} {r.get('prompt_tokens') or '—':>7} {fmt(r.get('ttft_s')):>8} "
                  f"{fmt(r.get('decode_tps')):>6} {'n/a' if to is None else to:>8}  {result}", flush=True)
            time.sleep(a.pause)


if __name__ == "__main__":
    sys.exit(main())
