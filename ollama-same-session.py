#!/usr/bin/env python3
"""Ollama counterpart of moe-cache-bench.py: the same prompts and measurements against Ollama.

    python3 ollama-same-session.py --tag qwen3.6-35b-a3b:ud-iq2_m --out results/moe-cache.jsonl

Native /api/chat, streaming, think=false, temperature 0, seed 42, num_ctx 8192, num_predict 128.
Each prompt starts with a unique line, so Ollama can't reuse a cached prefix. Ollama has no
ignore_eos, so the completion length is recorded (eval_count). Decode tok/s is the server's
eval_count / eval_duration; TTFT is measured by the client. Standard library only.
"""
import argparse, importlib.util, json, os, subprocess, sys, time, urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
def _load(name, file):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, file))
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); return mod
repro = _load("repro", "magnitude-repro.py")
bench = _load("bench", "moe-cache-bench.py")


def ollama_version(url):
    with urllib.request.urlopen(f"{url}/api/version", timeout=10) as r:
        return json.load(r).get("version")


def runner_pid():
    out = subprocess.run(["pgrep", "-f", "ollama runner|lib/ollama/llama-server"], capture_output=True, text=True).stdout.split()
    return int(out[0]) if out else None


def request(url, tag, prompt, ctx, max_tokens, timeout):
    body = {"model": tag, "stream": True, "think": False, "keep_alive": "30m",
            "messages": [{"role": "user", "content": prompt}],
            "options": {"num_ctx": ctx, "num_predict": max_tokens, "temperature": 0, "seed": 42}}
    req = urllib.request.Request(f"{url}/api/chat", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    t0 = time.perf_counter(); t_first = None; text = []; final = {}; error = None; thinking = 0
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            for raw in resp:
                obj = json.loads(raw)
                if obj.get("error"):
                    error = str(obj["error"])[:300]; break
                msg = obj.get("message") or {}
                if msg.get("thinking"):
                    thinking += 1
                if msg.get("content"):
                    t_first = t_first or time.perf_counter(); text.append(msg["content"])
                if obj.get("done"):
                    final = obj
                if time.perf_counter() - t0 > timeout:
                    error = f"no answer within {timeout} s"; break
    except urllib.error.HTTPError as e:
        error = f"HTTP {e.code} {e.read().decode('utf-8', 'replace')[:300]}"
    except Exception as e:
        error = f"{type(e).__name__}: {e}"[:300]
    ev, evd = final.get("eval_count"), final.get("eval_duration")
    pe, ped = final.get("prompt_eval_count"), final.get("prompt_eval_duration")
    return {"error": error, "prompt_tokens": pe, "completion_tokens": ev,
            "ttft_s": round(t_first - t0, 2) if t_first else None,
            "decode_tps": round(ev / (evd / 1e9), 2) if ev and evd else None,
            "server_prompt_tps": round(pe / (ped / 1e9), 2) if pe and ped else None,
            "reasoning_chunks": thinking, "text_head": "".join(text)[:60]}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--url", default="http://127.0.0.1:11434")
    ap.add_argument("--out", required=True, help="JSONL file, appended to")
    ap.add_argument("--sizes", default="1500,4000")
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--ctx", type=int, default=8192)
    ap.add_argument("--max-tokens", type=int, default=128)
    ap.add_argument("--timeout", type=int, default=900)
    ap.add_argument("--pause", type=int, default=20)
    ap.add_argument("--max-temp", type=int, default=90)
    ap.add_argument("--expect-cap", type=float, default=35)
    a = ap.parse_args()

    D, H = bench.gpu_dir()
    ver = ollama_version(a.url)
    print(f"Ollama {ver}, {a.tag}, ctx {a.ctx}")
    # warm-up load (not recorded): a tiny request so the first timed one doesn't include loading
    t = time.perf_counter()
    w = request(a.url, a.tag, f"Load {time.time_ns()}. Say OK.", a.ctx, 4, a.timeout)
    load_s = round(time.perf_counter() - t, 1)
    if w["error"]:
        sys.exit(f"load failed: {w['error']}")
    pid = runner_pid()
    hot = []
    sampler = bench.Sampler(D, H, pid or os.getpid(), a.max_temp, lambda t: hot.append(t))
    sampler.start()
    loaded = {"vram_mib": (bench.read_int(f"{D}/mem_info_vram_used") or 0) // 2**20,
              "rss_mib": bench.rss_mib(pid) if pid else None, "mem_available_mib": bench.mem_available_mib()}
    print(f"loaded in {load_s} s: {loaded}")
    with open(a.out, "a") as out:
        for size in [int(s) for s in a.sizes.split(",")]:
            for run in range(1, a.runs + 1):
                cap = (bench.read_int(f"{H}/power1_cap") or 0) / 1e6
                if a.expect_cap and abs(cap - a.expect_cap) > 0.5:
                    sys.exit(f"power cap is {cap} W, expected {a.expect_cap} W")
                prompt = f"Request ollama-{size}-{run}-{time.time_ns()}.\n" + repro.build_prompt(size)
                since = time.strftime("%Y-%m-%d %H:%M:%S"); sampler.reset()
                r = request(a.url, a.tag, prompt, a.ctx, a.max_tokens, a.timeout)
                r.update(sampler.snapshot(), ring_timeouts=repro.ring_timeouts_since(since),
                         power_cap_w=cap, config="ollama", engine=f"ollama {ver}", tag=a.tag,
                         ctx=a.ctx, target_tokens=size, run=run, load_s=load_s, loaded=loaded,
                         ts=time.strftime("%Y-%m-%dT%H:%M:%S"))
                out.write(json.dumps(r) + "\n"); out.flush()
                print(f"   {size:>5} #{run} prompt={r['prompt_tokens']} ttft={r['ttft_s']} s "
                      f"pp={r['server_prompt_tps']} t/s decode={r['decode_tps']} t/s "
                      f"n={r['completion_tokens']} vram={r['vram_mib']} temp={r['temp_c']} "
                      f"think={r['reasoning_chunks']} err={r['error']}", flush=True)
                if hot:
                    sys.exit(f"stopped: GPU reached {hot[-1]} °C")
                time.sleep(a.pause)
    sampler.stop_ev.set()


if __name__ == "__main__":
    main()
