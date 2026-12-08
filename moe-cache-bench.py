#!/usr/bin/env python3
"""
llama.cpp MoE cache comparison: starts llama-server once per configuration and sends
fresh (never cached) streaming chat completions at a few prompt sizes.

    python3 moe-cache-bench.py --server ~/src/llama.cpp/build/bin/llama-server \
        --model /path/Qwen3.6-35B-A3B-UD-IQ2_M.gguf --out results/moe-cache.jsonl
    python3 moe-cache-bench.py ... --configs B,C        # a subset

Each request starts with a unique line and sends "cache_prompt": false, so TTFT is always a cold
prompt. Thinking is off (chat_template_kwargs enable_thinking=false), temperature 0, seed 42.
Records decode tok/s (client- and server-side), TTFT, prompt tok/s, peak VRAM, server RSS,
minimum MemAvailable, peak GPU temperature, and errors. Aborts above --max-temp (default 90 °C).

Uses the prompt builder and kernel-log check from magnitude-repro.py. Standard library only.
Pin the GPU with MESA_VK_DEVICE_SELECT; the script passes the environment through.
"""
import argparse, importlib.util, json, os, re, signal, subprocess, sys, threading, time
import urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("repro", os.path.join(HERE, "magnitude-repro.py"))
repro = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(repro)

CONFIGS = {
    "A": [],
    "B": ["-cmoe"],
    "C": ["-cmoe", "--moe-cache-mib", "400", "--moe-cache-cpu-share", "1"],
    "D": ["-cmoe", "--moe-cache-mib", "600", "--moe-cache-cpu-share", "1"],
    "E": ["-cmoe", "--moe-cache-mib", "400", "--moe-cache-cpu-share", "0"],
    # what scripts/moe-cache-tune.py recommended on this machine, and its best measured run
    "F": ["-cmoe", "--moe-cache-mib", "1728", "--moe-cache-cpu-share", "0.8"],
    "G": ["-cmoe", "--moe-cache-mib", "1728", "--moe-cache-cpu-share", "0.95"],
}


def gpu_dir():
    out = subprocess.run(["bash", "-c", f". {HERE}/lib-gpu.sh && echo $D $H"],
                         capture_output=True, text=True, check=True).stdout.split()
    return out[0], out[1]


def read_int(path):
    try:
        with open(path) as f:
            return int(f.read().split()[0])
    except (OSError, ValueError, IndexError):
        return None


def mem_available_mib():
    with open("/proc/meminfo") as f:
        for line in f:
            if line.startswith("MemAvailable:"):
                return int(line.split()[1]) // 1024


def rss_mib(pid):
    try:
        with open(f"/proc/{pid}/status") as f:
            for line in f:
                if line.startswith("VmRSS:"):
                    return int(line.split()[1]) // 1024
    except OSError:
        return None


class Sampler(threading.Thread):
    """Samples GPU temperature, VRAM, server RSS and MemAvailable every 0.5 s."""
    def __init__(self, D, H, pid, max_temp, on_hot):
        super().__init__(daemon=True)
        self.D, self.H, self.pid, self.max_temp, self.on_hot = D, H, pid, max_temp, on_hot
        self.stop_ev = threading.Event(); self.reset()

    def reset(self):
        self.peak = {"temp_c": 0, "vram_mib": 0, "rss_mib": 0, "power_w": 0.0}
        self.min_avail = 10**9; self.sclk = {}; self.mclk = {}

    def run(self):
        while not self.stop_ev.wait(0.5):
            t = (read_int(f"{self.H}/temp1_input") or 0) // 1000
            v = (read_int(f"{self.D}/mem_info_vram_used") or 0) // 2**20
            p = (read_int(f"{self.H}/power1_average") or read_int(f"{self.H}/power1_input") or 0) / 1e6
            r = rss_mib(self.pid) or 0
            pk = self.peak
            pk["temp_c"] = max(pk["temp_c"], t); pk["vram_mib"] = max(pk["vram_mib"], v)
            pk["rss_mib"] = max(pk["rss_mib"], r); pk["power_w"] = max(pk["power_w"], round(p, 1))
            self.min_avail = min(self.min_avail, mem_available_mib())
            for name, d in (("pp_dpm_sclk", self.sclk), ("pp_dpm_mclk", self.mclk)):
                try:
                    with open(f"{self.D}/{name}") as f:
                        cur = next((l.split()[1] for l in f if "*" in l), None)
                    if cur:
                        d[cur] = d.get(cur, 0) + 1
                except OSError:
                    pass
            if t >= self.max_temp:
                self.on_hot(t)

    def snapshot(self):
        return dict(self.peak, min_mem_available_mib=self.min_avail,
                    sclk_seen=dict(self.sclk), mclk_seen=dict(self.mclk))


def request(url, prompt, max_tokens, timeout):
    body = {"messages": [{"role": "user", "content": prompt}], "max_tokens": max_tokens,
            "temperature": 0, "seed": 42, "stream": True, "cache_prompt": False, "ignore_eos": True,
            "stream_options": {"include_usage": True},
            "chat_template_kwargs": {"enable_thinking": False}}
    req = urllib.request.Request(f"{url}/v1/chat/completions", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    t0 = time.perf_counter(); t_first = None; text = []; usage = {}; timings = {}
    error = None; reasoning_chunks = 0
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            for raw in resp:
                if time.perf_counter() - t0 > timeout:
                    error = f"no answer within {timeout} s"; break
                line = raw.decode("utf-8", "replace").strip()
                if not line.startswith("data:") or line[5:].strip() == "[DONE]":
                    continue
                obj = json.loads(line[5:])
                if obj.get("error"):
                    error = json.dumps(obj["error"])[:300]; break
                usage = obj.get("usage") or usage
                timings = obj.get("timings") or timings
                for ch in obj.get("choices") or []:
                    d = ch.get("delta") or {}
                    if d.get("reasoning_content"):
                        reasoning_chunks += 1
                    piece = d.get("content") or d.get("reasoning_content")
                    if piece:
                        t_first = t_first or time.perf_counter()
                        text.append(d.get("content") or "")
    except urllib.error.HTTPError as e:
        error = f"HTTP {e.code} {e.read().decode('utf-8', 'replace')[:300]}"
    except Exception as e:
        error = f"{type(e).__name__}: {e}"[:300]
    t_end = time.perf_counter()
    n = usage.get("completion_tokens") or 0
    return {"error": error, "prompt_tokens": usage.get("prompt_tokens"), "completion_tokens": n,
            "ttft_s": round(t_first - t0, 2) if t_first else None,
            "decode_tps": round((n - 1) / (t_end - t_first), 2) if t_first and n > 1 and t_end > t_first else None,
            "server_decode_tps": round(timings["predicted_per_second"], 2) if timings.get("predicted_per_second") else None,
            "server_prompt_tps": round(timings["prompt_per_second"], 2) if timings.get("prompt_per_second") else None,
            "server_prompt_ms": round(timings["prompt_ms"]) if timings.get("prompt_ms") else None,
            "reasoning_chunks": reasoning_chunks, "e2e_s": round(t_end - t0, 2),
            "text": "".join(text).strip()[:200]}


def port_in_use(port):
    import socket
    with socket.socket() as so:
        return so.connect_ex(("127.0.0.1", port)) == 0


def wait_ready(url, proc, timeout):
    t0 = time.time()
    while time.time() - t0 < timeout:
        if proc.poll() is not None:
            return False
        try:
            with urllib.request.urlopen(f"{url}/health", timeout=5) as r:
                if r.status == 200:
                    return proc.poll() is None  # our server, not a leftover on the same port
        except Exception:
            pass
        time.sleep(2)
    return False


def log_facts(path):
    """Pulls the lines that matter out of the server log."""
    try:
        with open(path, errors="replace") as f:
            log = f.read()
    except OSError:
        return {}
    pick = lambda pat: [l.strip() for l in log.splitlines() if re.search(pat, l, re.I)][:20]
    return {"devices": pick(r"ggml_vulkan: \d+ =|Found \d+ Vulkan|using device|- Vulkan\d|- CPU "),
            "offload": pick(r"offloaded \d+/\d+ layers|llama_params_fit|fit_"),
            "moe_cache": pick(r"moe.cache|moe_cache"),
            "buffers": pick(r"model buffer size|KV buffer size|compute buffer size"),
            "errors": pick(r"error|failed|too small|abort|device lost")}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--server", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--out", required=True, help="JSONL file, appended to")
    ap.add_argument("--logdir", default=".", help="where the llama-server logs go")
    ap.add_argument("--configs", default="A,B,C,D,E")
    ap.add_argument("--sizes", default="1500,4000")
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--max-tokens", type=int, default=128)
    ap.add_argument("--ctx", type=int, default=8192)
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--port", type=int, default=8090)
    ap.add_argument("--timeout", type=int, default=900)
    ap.add_argument("--load-timeout", type=int, default=900)
    ap.add_argument("--pause", type=int, default=20, help="seconds between requests")
    ap.add_argument("--max-temp", type=int, default=90)
    ap.add_argument("--expect-cap", type=int, default=35,
                    help="stop if the GPU power cap (W) differs; it resets to the default after a "
                         "runtime suspend, so keep the GPU awake (power/control=on). 0 disables")
    a = ap.parse_args()

    D, H = gpu_dir()
    url = f"http://127.0.0.1:{a.port}"
    hot = threading.Event()
    sizes = [int(s) for s in a.sizes.split(",")]
    cap_w = lambda: (read_int(H + "/power1_cap") or 0) // 10**6
    print(f"gpu={D} cap={cap_w()} W", flush=True)
    if a.expect_cap and cap_w() != a.expect_cap:
        print(f"STOP: power cap is {cap_w()} W, expected {a.expect_cap} W", flush=True)
        return 1

    for cfg in a.configs.split(","):
        extra = CONFIGS[cfg]
        cmd = [a.server, "-m", a.model, "-c", str(a.ctx), "-t", str(a.threads), "-np", "1",
               "--jinja", "--no-webui", "-lv", "4", "--host", "127.0.0.1", "--port", str(a.port)] + extra
        logpath = os.path.join(a.logdir, f"server-{cfg}.log")
        if port_in_use(a.port):
            print(f"port {a.port} is already in use (leftover llama-server?); stopping", flush=True)
            return 1
        print(f"\n== {cfg}: {' '.join(extra) or '(default --fit)'}", flush=True)
        t_load = time.time()
        with open(logpath, "w") as lf:
            proc = subprocess.Popen(cmd, stdout=lf, stderr=subprocess.STDOUT, start_new_session=True)

        def on_hot(t, proc=proc):
            if not hot.is_set():
                hot.set(); print(f"THERMAL ABORT: {t} °C", flush=True)
                os.killpg(proc.pid, signal.SIGTERM)

        s = Sampler(D, H, proc.pid, a.max_temp, on_hot); s.start()
        ready = wait_ready(url, proc, a.load_timeout)
        load_s = round(time.time() - t_load, 1)
        idle = {"vram_mib": (read_int(f"{D}/mem_info_vram_used") or 0) // 2**20,
                "rss_mib": rss_mib(proc.pid), "mem_available_mib": mem_available_mib()}
        base = {"config": cfg, "args": extra, "cmd": cmd, "load_s": load_s, "loaded": idle,
                "ts": time.strftime("%Y-%m-%dT%H:%M:%S")}
        if not ready:
            time.sleep(1)
            row = dict(base, error=f"server did not start (exit {proc.poll()})", log=log_facts(logpath))
            print(json.dumps(row)[:600], flush=True)
            with open(a.out, "a") as f:
                f.write(json.dumps(row) + "\n")
            if proc.poll() is None:
                os.killpg(proc.pid, signal.SIGTERM); proc.wait(60)
            s.stop_ev.set()
            if hot.is_set():
                break
            continue
        print(f"   loaded in {load_s} s, VRAM {idle['vram_mib']} MiB, RSS {idle['rss_mib']} MiB", flush=True)

        for size in sizes:
            for run in range(1, a.runs + 1):
                if hot.is_set() or proc.poll() is not None:
                    break
                prompt = f"Request {cfg}-{size}-{run}-{time.time_ns()}.\n" + repro.build_prompt(size)
                since = time.strftime("%Y-%m-%d %H:%M:%S")
                s.reset()
                r = request(url, prompt, a.max_tokens, a.timeout)
                r.update(s.snapshot())
                r["ring_timeouts"] = repro.ring_timeouts_since(since)
                r["power_cap_w"] = cap_w()
                row = dict(base, target_tokens=size, run=run, **r)
                with open(a.out, "a") as f:
                    f.write(json.dumps(row) + "\n")
                print(f"   {size:>5} #{run} prompt={r['prompt_tokens']} ttft={r['ttft_s']} s "
                      f"pp={r['server_prompt_tps']} t/s decode={r['decode_tps']} (srv {r['server_decode_tps']}) "
                      f"vram={r['vram_mib']} rss={r['rss_mib']} avail>={r['min_mem_available_mib']} "
                      f"temp={r['temp_c']} °C err={r['error']}", flush=True)
                if a.expect_cap and r["power_cap_w"] != a.expect_cap:
                    print(f"STOP: power cap changed to {r['power_cap_w']} W", flush=True)
                    hot.set()
                    break
                time.sleep(a.pause)

        if proc.poll() is None:
            os.killpg(proc.pid, signal.SIGTERM)
            try:
                proc.wait(60)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGKILL); proc.wait()
        s.stop_ev.set()
        facts = log_facts(logpath)
        with open(a.out, "a") as f:
            f.write(json.dumps(dict(base, summary=True, exit=proc.returncode, log=facts)) + "\n")
        print("   log:", json.dumps(facts)[:1500], flush=True)
        if hot.is_set():
            print("stopped (thermal abort or power cap change)", flush=True); return 2
        time.sleep(a.pause)


if __name__ == "__main__":
    sys.exit(main())
