#!/usr/bin/env python3
"""
Magnitude vs Ollama benchmark suite (stdlib only).

Question: does Magnitude let this machine run a smarter model at a usable
speed than (tuned) Ollama can?

Subcommands, run in this order:
  init       write bench_config.json (models, your previous PR numbers, thresholds)
  setup      read-only checks: GPUs, engines, versions, health, Ollama Vulkan/pinning
  baseline   Phase 1: reproduce previous Ollama PR numbers, same GGUFs on Magnitude
  quick      Phase 2: prefix cache, concurrency, determinism -> GO / NO-GO
  ladder     Phase 3: model ladder x context lengths, usability gate, drafter round
  quality    Phase 4: 10 coding tasks with hidden tests -> pass rate
  soak       Phase 5: idle cost, cold start, long run, outbound connections
  agent      Phase 6: OpenCode coding agent on 4 scratch repos (gated on a Phase 2 GO)
  report     rebuild report.md from results.jsonl

Every result is appended to <out>/results.jsonl as soon as it finishes, so a crash
or thermal reset loses nothing; re-run with --resume to skip finished cases.
Nothing is downloaded unless you pass --pull. Containers and system settings are
never touched.
"""
import argparse, copy, datetime, glob, io, json, os, platform, re, shutil, statistics, subprocess
import sys, tempfile, threading, time, urllib.error, urllib.request

CONFIG_FILE = "bench_config.json"

# =============================================================== default config
DEFAULT_CONFIG = {
    "out_dir": "bench-results",
    "ollama": {"url": "http://127.0.0.1:11434", "service": "ollama"},
    "magnitude": {"url": "http://127.0.0.1:10100", "api_key": None},
    "gpu": {
        "_comment": "card: 'dgpu' (largest VRAM, the RX 560X), 'igpu' (smallest, Vega 8) or a sysfs path like /sys/class/drm/card1/device",
        "card": "dgpu",
        "label": "RX 560X 4 GB",
    },
    "thresholds": {"ttft_s": 5.0, "decode_tps": 8.0, "cool_c": 60, "cool_max_s": 120, "abort_c": 90},
    "runs": 5,
    "max_tokens": 256,
    "baseline": {
        "_comment": "prior = your posted numbers: [layers_on_gpu, tok/s]. Ollama 0.40.19, Fedora 44, kernel 7.3.3, Mesa 26.2.6, RX 560X (ollama/ollama#20114).",
        "cases": [
            {
                "label": "qwen2.5-coder 7B Q3_K_M",
                "ollama_tag": "qwen2.5-coder:7b-instruct-q3_K_M",
                "magnitude_id": "Qwen/Qwen2.5-Coder-7B-Instruct-GGUF:Q3_K_M",
                "layers_total": 29,
                "ctx": [2048, 4096, 8192],
                "prior": {
                    "2048": {"default": [23, 8.9], "num_gpu99": [29, 13.3], "fit256": [29, 14.2]},
                    "4096": {"default": [22, 8.5], "num_gpu99": [29, 13.1], "fit256": [29, 13.7]},
                    "8192": {"default": [21, 8.0], "num_gpu99": [29, 13.0]},
                },
            },
            {
                "label": "qwen2.5-coder 7B Q4_K_M",
                "ollama_tag": "qwen2.5-coder:7b-instruct-q4_K_M",
                "magnitude_id": "Qwen/Qwen2.5-Coder-7B-Instruct-GGUF:Q4_K_M",
                "layers_total": 29,
                "ctx": [2048],
                "prior": {"2048": {"default": [18, 7.9], "fit256": [24, 10.6]}},
            },
        ],
    },
    "quick": {
        "_comment": "model used for Phase 2; use Ollama's best config from Phase 1",
        "ollama_tag": "qwen2.5-coder:7b-instruct-q3_K_M",
        "ollama_options": {"num_gpu": 99},
        "magnitude_id": "Qwen/Qwen2.5-Coder-7B-Instruct-GGUF:Q3_K_M",
    },
    "ladder": {
        "_comment": "smallest first. Replace REPLACE_ME with real IDs (magnitude models search / ollama list). null = not available on that engine.",
        "contexts": [1536, 4096, 8192],
        "ollama_options": {},
        "models": [
            {"label": "Qwen2.5-Coder 1.5B", "ollama_tag": "qwen2.5-coder:1.5b", "magnitude_id": "Qwen/Qwen2.5-Coder-1.5B-Instruct-GGUF:Q4_K_M", "size_gb": 1.0},
            {"label": "Qwen2.5-Coder 3B", "ollama_tag": "qwen2.5-coder:3b", "magnitude_id": "Qwen/Qwen2.5-Coder-3B-Instruct-GGUF:Q4_K_M", "size_gb": 1.9},
            {"label": "Qwen2.5-Coder 7B Q4_K_M", "ollama_tag": "qwen2.5-coder:7b-instruct-q4_K_M", "magnitude_id": "Qwen/Qwen2.5-Coder-7B-Instruct-GGUF:Q4_K_M", "size_gb": 4.7},
            {"label": "Qwen3.5 4B", "ollama_tag": None, "magnitude_id": "REPLACE_ME", "size_gb": 4.4},
            {"label": "Gemma 4 12B", "ollama_tag": None, "magnitude_id": "REPLACE_ME", "size_gb": 7.1},
            {"label": "Qwen3.6 35B-A3B", "ollama_tag": None, "magnitude_id": "REPLACE_ME", "size_gb": 13.9},
        ],
    },
    "agent": {
        "_comment": "Phase 6: OpenCode coding agent on 4 scratch tasks. Use models that passed the ladder gate (7B+ recommended; small models are poor at tool calling).",
        "models": [
            {"label": "Qwen2.5-Coder 7B Q4_K_M", "ollama_tag": "qwen2.5-coder:7b-instruct-q4_K_M", "magnitude_id": "Qwen/Qwen2.5-Coder-7B-Instruct-GGUF:Q4_K_M"},
        ],
        "attempts": 3,
        "timeout_min": 15,
        "ollama_num_ctx": 16384,
        "context_limit": 32768,
        "output_limit": 8192,
        "command": ["opencode", "run"],
        "schema": "auto",
        "extra_config": {},
        "proxy_port": 18080,
    },
}

# =============================================================== prompts
SHORT_PROMPT = ("Write a Python function that reads a CSV file and returns the average of a "
                "given numeric column, skipping missing or invalid values. Code only.")

def code_context(target_tokens, nonce=""):
    """Realistic-looking Python module of roughly target_tokens tokens (~3.3 chars/token)."""
    parts, i = [f"# module {nonce}\nimport csv, json, logging\nlog = logging.getLogger(__name__)\n\n"], 0
    while sum(len(p) for p in parts) < target_tokens * 3.3:
        parts.append(
            f"class Record{i}:\n"
            f"    def __init__(self, row):\n"
            f"        self.id = int(row.get('id', {i}))\n"
            f"        self.value = float(row.get('value', 0) or 0)\n"
            f"        self.tags = [t.strip() for t in row.get('tags', '').split(';') if t]\n\n"
            f"def load_batch_{i}(path, threshold={i * 3}):\n"
            f"    out = []\n"
            f"    with open(path, newline='') as f:\n"
            f"        for row in csv.DictReader(f):\n"
            f"            rec = Record{i}(row)\n"
            f"            if rec.value > threshold:\n"
            f"                out.append(rec)\n"
            f"    log.info('batch {i}: %d records', len(out))\n"
            f"    return out\n\n")
        i += 1
    code = "".join(parts)
    return ("Here is a Python module from my project:\n\n```python\n" + code + "```\n\n"
            "Refactor the load_batch_* functions and Record* classes into one generic "
            "Record class and one load function. Show the new code only.")

# =============================================================== quality tasks
QUALITY_TASKS = [
    ("parse_duration", "parse_duration(s) that converts strings like '1h30m15s', '45m', '2h', '90s' into total seconds (int). Empty string returns 0.",
     "assert parse_duration('1h30m15s') == 5415\nassert parse_duration('45m') == 2700\nassert parse_duration('2h') == 7200\nassert parse_duration('90s') == 90\nassert parse_duration('') == 0"),
    ("merge_intervals", "merge_intervals(intervals) that takes a list of [start, end] pairs (unsorted, possibly overlapping or touching) and returns the merged list sorted by start.",
     "assert merge_intervals([[1,3],[2,6],[8,10],[15,18]]) == [[1,6],[8,10],[15,18]]\nassert merge_intervals([[1,4],[4,5]]) == [[1,5]]\nassert merge_intervals([]) == []\nassert merge_intervals([[5,7],[1,2]]) == [[1,2],[5,7]]"),
    ("moving_average", "moving_average(nums, k) that returns the list of averages (floats) of every window of k consecutive numbers. If k <= 0 or k > len(nums), return [].",
     "assert moving_average([1,2,3,4,5], 2) == [1.5,2.5,3.5,4.5]\nassert moving_average([1,2,3], 3) == [2.0]\nassert moving_average([1,2], 3) == []\nassert moving_average([1,2], 0) == []"),
    ("flatten", "flatten(items) that flattens arbitrarily nested lists into a single flat list, keeping order.",
     "assert flatten([1,[2,[3,[4]],5]]) == [1,2,3,4,5]\nassert flatten([]) == []\nassert flatten([[[]]]) == []\nassert flatten([1,2]) == [1,2]"),
    ("is_balanced", "is_balanced(s) that returns True if the brackets (), [] and {} in s are balanced and correctly nested, ignoring all other characters.",
     "assert is_balanced('a(b[c]{d}e)f')\nassert not is_balanced('(]')\nassert not is_balanced('(()')\nassert is_balanced('')\nassert not is_balanced('}{')"),
    ("days_between", "days_between(a, b) that takes two dates as 'YYYY-MM-DD' strings and returns the absolute number of days between them.",
     "assert days_between('2024-02-28', '2024-03-01') == 2\nassert days_between('2023-02-28', '2023-03-01') == 1\nassert days_between('2024-01-10', '2024-01-01') == 9\nassert days_between('2020-01-01', '2020-01-01') == 0"),
    ("run_length_encode", "run_length_encode(s) that encodes consecutive runs as char followed by count, e.g. 'aaabcc' -> 'a3b1c2'. Empty string returns ''.",
     "assert run_length_encode('aaabcc') == 'a3b1c2'\nassert run_length_encode('') == ''\nassert run_length_encode('a') == 'a1'\nassert run_length_encode('aaaaaaaaaaaa') == 'a12'"),
    ("top_k_words", "top_k_words(text, k) that returns the k most frequent words (lowercased; a word is a run of letters a-z) as a list, most frequent first, ties broken alphabetically.",
     "assert top_k_words('the cat and the hat and the bat', 2) == ['the', 'and']\nassert top_k_words('b a c', 2) == ['a', 'b']\nassert top_k_words('Hello, hello! HELLO world.', 1) == ['hello']\nassert top_k_words('', 3) == []"),
    ("LRUCache", "a class LRUCache(capacity) with get(key) returning the value or -1, and put(key, value) that evicts the least recently used key when over capacity. get counts as a use.",
     "c = LRUCache(2)\nc.put(1, 1); c.put(2, 2)\nassert c.get(1) == 1\nc.put(3, 3)\nassert c.get(2) == -1\nc.put(4, 4)\nassert c.get(1) == -1\nassert c.get(3) == 3\nassert c.get(4) == 4"),
    ("roman_to_int", "roman_to_int(s) that converts a Roman numeral string (I, V, X, L, C, D, M, with subtractive forms) to an int.",
     "assert roman_to_int('III') == 3\nassert roman_to_int('IV') == 4\nassert roman_to_int('IX') == 9\nassert roman_to_int('LVIII') == 58\nassert roman_to_int('MCMXCIV') == 1994"),
]

# Harder set (--tasks hard): more edge cases, more code per task. Added after three models
# scored 8-10/10 on the basic set, which left too little room to tell them apart.
QUALITY_TASKS_HARD = [
    ("eval_expr", "eval_expr(s) that evaluates an arithmetic expression string with + - * /, parentheses, unary minus, integers and decimals, with normal precedence and left associativity, and returns the number. Do not use eval, exec or compile.",
     "import builtins\nbuiltins.eval = builtins.exec = builtins.compile = None\nassert eval_expr('2+3*4') == 14\nassert eval_expr('(2+3)*4') == 20\nassert eval_expr('2-3-4') == -5\nassert eval_expr('-3+5') == 2\nassert eval_expr('2*-3') == -6\nassert eval_expr('10/4') == 2.5\nassert eval_expr('-(1+2)*2') == -6\nassert eval_expr(' 7 ') == 7\nassert abs(eval_expr('1.5*2') - 3.0) < 1e-9\nassert eval_expr('8/2/2') == 2"),
    ("topo_sort", "topo_sort(deps) where deps maps each node to a list of nodes it depends on. Return a list of all nodes (including ones that only appear as dependencies) so every node comes after its dependencies; when several nodes are ready, take the alphabetically smallest first. Raise ValueError if there is a cycle.",
     "assert topo_sort({'b': ['a'], 'c': ['a', 'b']}) == ['a', 'b', 'c']\nassert topo_sort({'x': [], 'a': []}) == ['a', 'x']\nassert topo_sort({'app': ['lib', 'util'], 'lib': ['util']}) == ['util', 'lib', 'app']\nassert topo_sort({'d': ['b', 'c'], 'b': ['a'], 'c': ['a']}) == ['a', 'b', 'c', 'd']\nassert topo_sort({}) == []\ntry:\n    topo_sort({'a': ['b'], 'b': ['a']}); assert False, 'no ValueError'\nexcept ValueError:\n    pass"),
    ("wrap_text", "wrap_text(text, width) that splits text into words on any whitespace and greedily packs them into lines of at most width characters, words joined by single spaces. A word longer than width starts on a new line and is cut into pieces of width characters (the last piece may be shorter and can be followed by more words on the same line if they fit). Returns the list of lines; empty or blank text returns [].",
     "assert wrap_text('the quick brown fox', 10) == ['the quick', 'brown fox']\nassert wrap_text('abcdefghijkl', 5) == ['abcde', 'fghij', 'kl']\nassert wrap_text('  a   b  ', 3) == ['a b']\nassert wrap_text('', 5) == []\nassert wrap_text('   ', 5) == []\nassert wrap_text('hi abcdefg', 4) == ['hi', 'abcd', 'efg']\nassert wrap_text('abcdefg hi', 4) == ['abcd', 'efg', 'hi']\nassert wrap_text('abcdef g', 4) == ['abcd', 'ef g']"),
    ("parse_csv_line", "parse_csv_line(line) that splits one CSV line into a list of strings: fields are separated by commas, a field may be wrapped in double quotes so it can contain commas, and inside a quoted field two double quotes stand for one. Empty fields are kept. Do not use the csv module.",
     "import sys\nassert 'csv' not in sys.modules, 'csv module used'\nassert parse_csv_line('a,b,c') == ['a', 'b', 'c']\nassert parse_csv_line('\"a,b\",c') == ['a,b', 'c']\nassert parse_csv_line('\"say \"\"hi\"\"\",x') == ['say \"hi\"', 'x']\nassert parse_csv_line('a,,') == ['a', '', '']\nassert parse_csv_line('') == ['']\nassert parse_csv_line('\"\",b') == ['', 'b']"),
    ("RateLimiter", "a class RateLimiter(limit, window) with allow(t) for a call at time t (a number, non-decreasing between calls). It returns True and records the call if fewer than limit allowed calls happened in the half-open interval (t - window, t]; otherwise it returns False and the call is not recorded.",
     "r = RateLimiter(2, 10)\nassert r.allow(0)\nassert r.allow(1)\nassert not r.allow(5)\nassert r.allow(10)\nassert r.allow(11)\nassert not r.allow(12)\nassert r.allow(20)\nassert r.allow(21)\nassert not r.allow(22)\nr2 = RateLimiter(1, 5)\nassert r2.allow(0) and not r2.allow(4.9) and r2.allow(5)"),
    ("semver_sort", "semver_sort(versions) that sorts version strings by Semantic Versioning 2.0 precedence: MAJOR.MINOR.PATCH compared numerically, a version with a pre-release tag (after '-') is lower than the same version without one, pre-release identifiers separated by '.' are compared left to right (numeric ones numerically, numeric lower than alphanumeric, alphanumeric ones in ASCII order), and a shorter identifier list is lower when all earlier ones are equal. Build metadata after '+' is ignored. Return a new list, lowest first.",
     "assert semver_sort(['1.10.0', '1.9.0', '1.0.0']) == ['1.0.0', '1.9.0', '1.10.0']\nassert semver_sort(['1.0.0', '1.0.0-alpha']) == ['1.0.0-alpha', '1.0.0']\nv = ['1.0.0', '1.0.0-rc.1', '1.0.0-beta.11', '1.0.0-beta.2', '1.0.0-beta', '1.0.0-alpha.beta', '1.0.0-alpha.1', '1.0.0-alpha']\nassert semver_sort(v) == ['1.0.0-alpha', '1.0.0-alpha.1', '1.0.0-alpha.beta', '1.0.0-beta', '1.0.0-beta.2', '1.0.0-beta.11', '1.0.0-rc.1', '1.0.0']\nassert semver_sort(['2.0.0+build.5', '1.0.0']) == ['1.0.0', '2.0.0+build.5']"),
]
QUALITY_SETS = {"basic": QUALITY_TASKS, "hard": QUALITY_TASKS_HARD}

def quality_prompt(desc):
    return (f"Write Python code: {desc}\nReturn only the code in a single ```python block. "
            "No tests, no example usage, no input().")

def extract_code(text):
    blocks = re.findall(r"```(?:python|py)?\s*\n(.*?)```", text, re.S)
    if blocks:
        return max(blocks, key=len)
    return text

# =============================================================== sandbox for model-written code
# Model-written code (quality answers, agent-edited repos) runs in the strongest sandbox available:
#   bwrap   - read-only system, empty $HOME, only the work folder writable, no network, own PIDs
#   unshare - no network only
#   none    - resource limits only
# Every level also gets limits on memory, CPU time and file size, and the whole process group is
# killed on timeout. Override with BENCH_SANDBOX=bwrap|unshare|none.
# On native Windows the level is always 'none' and there are no resource limits: only the timeout,
# which kills the whole process tree. Use WSL2 for the full sandbox.
SANDBOX_MEM_MB = 2048
WINDOWS = os.name == "nt"
_sandbox_level = None

def sandbox_level():
    global _sandbox_level
    if _sandbox_level is None and WINDOWS:
        _sandbox_level = "none"
        print("  note: on native Windows, model-written code runs with a timeout only, no sandbox "
              "(run under WSL2 for the full sandbox)", file=sys.stderr)
    if _sandbox_level is None:
        want = os.environ.get("BENCH_SANDBOX")
        for level in ([want] if want else ["bwrap", "unshare", "none"]):
            if level == "none" or (have(level) and _sandbox_run(["true"], tempfile.gettempdir(), 10, level=level)[0] == 0):
                _sandbox_level = level
                break
        else:
            raise SystemExit(f"BENCH_SANDBOX={want} doesn't work on this machine")
        if _sandbox_level != "bwrap":
            print(f"  note: model-written code runs with sandbox level '{_sandbox_level}' "
                  "(install bubblewrap for a read-only system and a hidden home folder)", file=sys.stderr)
    return _sandbox_level

def _limits(cpu_s, mem_mb):
    import resource
    def apply():
        resource.setrlimit(resource.RLIMIT_CPU, (cpu_s, cpu_s + 1))
        resource.setrlimit(resource.RLIMIT_AS, (mem_mb * 2**20,) * 2)
        resource.setrlimit(resource.RLIMIT_FSIZE, (64 * 2**20,) * 2)
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    return apply

def _sandbox_run(cmd, cwd, timeout, env=None, level=None, mem_mb=SANDBOX_MEM_MB):
    """Run cmd in cwd under the sandbox. Returns (returncode, stdout, stderr); returncode None = timeout."""
    level = level or sandbox_level()
    cwd = os.path.realpath(cwd)
    if level == "bwrap":
        prefix = ["bwrap", "--ro-bind", "/", "/", "--dev", "/dev", "--proc", "/proc", "--tmpfs", "/tmp",
                  "--tmpfs", os.path.expanduser("~"), "--tmpfs", "/run"]
        exe_dir = os.path.dirname(os.path.realpath(sys.executable))
        for d in sorted({sys.prefix, sys.base_prefix, exe_dir}):  # a Python under $HOME stays visible
            prefix += ["--ro-bind", d, d]
        prefix += ["--bind", cwd, cwd, "--chdir", cwd, "--unshare-net", "--unshare-pid",
                   "--unshare-ipc", "--die-with-parent", "--new-session", "--"]
    elif level == "unshare":
        prefix = ["unshare", "--map-root-user", "--net", "--"]
    else:
        prefix = []
    if WINDOWS:
        group = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP}
    else:
        group = {"start_new_session": True, "preexec_fn": _limits(int(timeout) + 1, mem_mb)}
    p = subprocess.Popen(prefix + cmd, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                         encoding="utf-8", errors="replace", **group)
    try:
        out, err = p.communicate(timeout=timeout)
        return p.returncode, out, err
    except subprocess.TimeoutExpired:
        # Kill the whole group/tree, so a child the code started can't outlive the test.
        if WINDOWS:
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True)
        else:
            try:
                os.killpg(p.pid, 9)
            except ProcessLookupError:
                pass
        p.communicate()
        return None, "", ""

def run_quality_test(code, tests, timeout=10):
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "solution.py")
        with open(path, "w", encoding="utf-8") as f:
            f.write(code + "\n\n# --- hidden tests ---\n" + tests + "\nprint('ALL_TESTS_PASSED')\n")
        if WINDOWS:  # Python on Windows can't start without SYSTEMROOT
            env = {"SYSTEMROOT": os.environ.get("SYSTEMROOT", r"C:\Windows"), "PATH": os.environ.get("PATH", ""),
                   "USERPROFILE": d, "TEMP": d, "TMP": d}
        else:
            env = {"PATH": "/usr/bin:/bin", "HOME": d}
        rc, out, err = _sandbox_run([sys.executable, "-I", "-X", "utf8", path], d, timeout, env=env)
        if rc is None:
            return False, "timeout"
        r = subprocess.CompletedProcess([], rc, out, err)
        if "ALL_TESTS_PASSED" in r.stdout:
            return True, ""
        err = (r.stderr.strip().splitlines() or ["no output"])[-1]
        return False, err[:200]

# =============================================================== system helpers
def sh(cmd, timeout=30):
    try:
        r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
        out = (r.stdout or "").strip()
        return out if out else (r.stderr or "").strip()
    except Exception as e:
        return f"(failed: {e})"

def have(cmd):
    return shutil.which(cmd) is not None

def read_int(path):
    try:
        with open(path) as f:
            return int(f.read().strip())
    except (OSError, ValueError):
        return None

def amd_cards():
    cards = []
    for dev in sorted(glob.glob("/sys/class/drm/card*/device")):
        try:
            with open(f"{dev}/vendor") as f:
                if f.read().strip() != "0x1002":
                    continue
        except OSError:
            continue
        if any(c["path"] == os.path.realpath(dev) for c in cards):
            continue
        cards.append({"path": os.path.realpath(dev), "sysfs": dev,
                      "vram_total": read_int(f"{dev}/mem_info_vram_total") or 0,
                      "pci": os.path.basename(os.path.realpath(dev))})
    return cards

def pick_card(spec):
    cards = amd_cards()
    if not cards:
        return None
    if spec == "dgpu":
        return max(cards, key=lambda c: c["vram_total"])["sysfs"]
    if spec == "igpu":
        return min(cards, key=lambda c: c["vram_total"])["sysfs"]
    return spec if os.path.exists(spec) else None

def gpu_temp_c(card):
    if not card:
        return None
    for p in glob.glob(f"{card}/hwmon/hwmon*/temp1_input"):
        v = read_int(p)
        if v is not None:
            return v / 1000
    return None

def cpu_temp_c():
    for d in glob.glob("/sys/class/hwmon/hwmon*"):
        try:
            with open(f"{d}/name") as f:
                if f.read().strip() != "k10temp":
                    continue
        except OSError:
            continue
        for p in sorted(glob.glob(f"{d}/temp*_input")):
            v = read_int(p)
            if v is not None:
                return v / 1000
    return None

def cpu_mhz():
    try:
        with open("/proc/cpuinfo") as f:
            vals = [float(l.split(":")[1]) for l in f if l.startswith("cpu MHz")]
        return sum(vals) / len(vals) if vals else None
    except OSError:
        return None

def meminfo():
    out = {}
    try:
        with open("/proc/meminfo") as f:
            for line in f:
                k, v = line.split(":", 1)
                out[k] = int(v.split()[0])
    except OSError:
        pass
    return out

def versions():
    return {
        "ollama": sh("ollama --version") if have("ollama") else "not installed",
        "magnitude": sh("magnitude --version") if have("magnitude") else "not installed",
        "kernel": platform.release(),
        "mesa": sh("rpm -q mesa-vulkan-drivers") if have("rpm") else "?",
    }

def docker_restarts():
    if not have("docker"):
        return None
    out = sh("docker inspect -f '{{.Name}} {{.RestartCount}} {{.State.OOMKilled}}' $(docker ps -aq) 2>/dev/null")
    res = {}
    for line in out.splitlines():
        parts = line.split()
        if len(parts) == 3 and parts[1].isdigit():
            res[parts[0].lstrip("/")] = (int(parts[1]), parts[2])
    return res

def kernel_ooms_since(epoch):
    out = sh(f"journalctl -k --since @{int(epoch)} --no-pager 2>/dev/null | grep -iE 'out of memory|oom-kill' ")
    return [l for l in out.splitlines() if l and not l.startswith("(failed")]

def ollama_layers_since(epoch, service):
    out = sh(f"journalctl -u {service} --since @{int(epoch)} --no-pager 2>/dev/null")
    found = re.findall(r"offloaded (\d+)/(\d+) layers to GPU", out)
    return f"{found[-1][0]}/{found[-1][1]}" if found else None

def proc_pids(pattern):
    out = sh(f"pgrep -f '{pattern}'")
    return [int(p) for p in out.split() if p.isdigit() and int(p) != os.getpid()]

def proc_rss_mb(pids):
    total = 0
    for p in pids:
        try:
            with open(f"/proc/{p}/status") as f:
                for line in f:
                    if line.startswith("VmRSS:"):
                        total += int(line.split()[1])
        except OSError:
            pass
    return total / 1024

def proc_cpu_ticks(pids):
    """utime+stime ticks per pid that is still alive (dict pid -> ticks)."""
    out = {}
    for p in pids:
        try:
            with open(f"/proc/{p}/stat") as f:
                fields = f.read().rsplit(")", 1)[1].split()
            out[p] = int(fields[11]) + int(fields[12])
        except (OSError, IndexError, ValueError):
            pass
    return out

ENGINE_PROC = {"ollama": "ollama", "magnitude": "magnitude"}

# =============================================================== sampler / thermal guard
class ThermalAbort(Exception):
    pass

class Sampler(threading.Thread):
    """Samples GPU mem, RAM, swap, temps, CPU MHz every 200 ms; trips abort above abort_c."""
    def __init__(self, card, abort_c):
        super().__init__(daemon=True)
        self.card, self.abort_c = card, abort_c
        self.stop_evt, self.abort = threading.Event(), False
        mi = meminfo()
        self.base_avail = mi.get("MemAvailable")
        self.peak = {"vram_mib": None, "gtt_mib": None, "ram_used_mib": 0, "swap_mib": None,
                     "cpu_c": None, "gpu_c": None}
        self.mhz = []
    def _max(self, k, v):
        if v is not None:
            self.peak[k] = v if self.peak[k] is None else max(self.peak[k], v)
    def run(self):
        while not self.stop_evt.is_set():
            if self.card:
                v, g = read_int(f"{self.card}/mem_info_vram_used"), read_int(f"{self.card}/mem_info_gtt_used")
                self._max("vram_mib", v / 2**20 if v is not None else None)
                self._max("gtt_mib", g / 2**20 if g is not None else None)
            mi = meminfo()
            if self.base_avail and "MemAvailable" in mi:
                self._max("ram_used_mib", (self.base_avail - mi["MemAvailable"]) / 1024)
            if "SwapTotal" in mi:
                self._max("swap_mib", (mi["SwapTotal"] - mi.get("SwapFree", 0)) / 1024)
            c, gt = cpu_temp_c(), gpu_temp_c(self.card)
            self._max("cpu_c", c); self._max("gpu_c", gt)
            m = cpu_mhz()
            if m: self.mhz.append(m)
            if (c and c >= self.abort_c) or (gt and gt >= self.abort_c):
                self.abort = True
            time.sleep(0.2)
    def stop(self):
        self.stop_evt.set(); self.join()
        out = {f"peak_{k}": (round(v, 1) if v is not None else None) for k, v in self.peak.items()}
        out["avg_cpu_mhz"] = round(sum(self.mhz) / len(self.mhz)) if self.mhz else None
        return out

COOL_CARD = None  # set in main(): the GPU whose temperature cool_down() also waits for

def cool_down(th, quiet=False):
    t0 = time.time()
    while time.time() - t0 < th["cool_max_s"]:
        c, g = cpu_temp_c(), gpu_temp_c(COOL_CARD)
        if (c is None or c < th["cool_c"]) and (g is None or g < th["cool_c"]):
            return
        if not quiet:
            print(f"    cooling: CPU {c or 0:.0f} °C / GPU {g or 0:.0f} °C (target < {th['cool_c']} °C) ...", flush=True)
        time.sleep(10)

# =============================================================== engines
class Engine:
    name = "?"
    def __init__(self, cfg, timeout):
        self.cfg, self.timeout = cfg, timeout
    def _post(self, url, body, headers=None):
        h = {"Content-Type": "application/json"}
        h.update(headers or {})
        req = urllib.request.Request(url, data=json.dumps(body).encode(), headers=h)
        return urllib.request.urlopen(req, timeout=self.timeout)
    def healthy(self):
        raise NotImplementedError

class OllamaEngine(Engine):
    name = "ollama"
    def __init__(self, cfg, timeout):
        super().__init__(cfg, timeout)
        self.url = cfg["ollama"]["url"].rstrip("/")
        self.service = cfg["ollama"].get("service", "ollama")
    def healthy(self):
        try:
            with urllib.request.urlopen(f"{self.url}/api/version", timeout=5) as r:
                return r.status == 200
        except Exception:
            return False
    def chat(self, model, prompt, max_tokens, ctx=None, options=None, guard=None):
        opts = {"temperature": 0, "seed": 42, "num_predict": max_tokens}
        if ctx:
            opts["num_ctx"] = ctx
        opts.update(options or {})
        # think=False: thinking models (Qwen3.5) otherwise spend the token budget on hidden
        # reasoning, which inflates "decode tok/s" and leaves the answer empty. Ignored by
        # non-thinking models (checked with qwen2.5-coder:3b).
        body = {"model": model, "messages": [{"role": "user", "content": prompt}],
                "stream": True, "think": False, "options": opts}
        t0 = time.perf_counter(); t_first = None; t_answer = None; text = []; final = {}; reasoning = 0
        with self._post(f"{self.url}/api/chat", body) as resp:
            for raw in resp:
                if guard and guard.abort:
                    raise ThermalAbort()
                # The socket timeout only fires on silence; an engine that sends keep-alive
                # lines while stuck would never trip it, so cap the whole request too.
                if time.perf_counter() - t0 > self.timeout:
                    raise TimeoutError(f"request exceeded --timeout {self.timeout}s in total")
                line = raw.decode("utf-8", "replace").strip()
                if not line:
                    continue
                obj = json.loads(line)
                if obj.get("error"):
                    raise RuntimeError(obj["error"])
                if (obj.get("message") or {}).get("thinking"):
                    reasoning += 1
                    if t_first is None:
                        t_first = time.perf_counter()
                piece = (obj.get("message") or {}).get("content")
                if piece:
                    if t_first is None:
                        t_first = time.perf_counter()
                    if t_answer is None:
                        t_answer = time.perf_counter()
                    text.append(piece)
                if obj.get("done"):
                    final = obj
                    break
        t_end = time.perf_counter()
        if not final:
            raise RuntimeError(f"stream ended early after {len(text)} chunks (server crashed or connection dropped)")
        r = timing(t0, t_first, t_end, final.get("eval_count") or len(text), "".join(text), t_answer)
        ec, ed = final.get("eval_count"), final.get("eval_duration")
        pc, pd = final.get("prompt_eval_count"), final.get("prompt_eval_duration")
        r["server_eval_tps"] = round(ec / ed * 1e9, 2) if ec and ed else None
        r["server_prompt_tps"] = round(pc / pd * 1e9, 2) if pc and pd else None
        r["prompt_tokens"] = pc
        r["load_s"] = round(final["load_duration"] / 1e9, 2) if final.get("load_duration") else None
        r["reasoning_chunks"] = reasoning  # should be 0; >0 means the decode numbers are not comparable
        return r
    def unload(self, model=None):
        if model and have("ollama"):
            sh(f"ollama stop {model}")
        elif have("ollama"):
            for line in sh("ollama ps").splitlines()[1:]:
                if line.split():
                    sh(f"ollama stop {line.split()[0]}")
    def placement(self):
        return sh("ollama ps") if have("ollama") else "(ollama CLI not found)"

class MagnitudeEngine(Engine):
    name = "magnitude"
    def __init__(self, cfg, timeout):
        super().__init__(cfg, timeout)
        self.url = cfg["magnitude"]["url"].rstrip("/")
        self.key = cfg["magnitude"].get("api_key") or os.environ.get("MAGNITUDE_API_KEY")
    def healthy(self):
        try:
            with urllib.request.urlopen(f"{self.url}/health", timeout=5) as r:
                return r.status == 200
        except Exception:
            return False
    def chat(self, model, prompt, max_tokens, ctx=None, options=None, guard=None):
        # reasoning_effort none: same reason as think=False on Ollama.
        body = {"model": model, "messages": [{"role": "user", "content": prompt}],
                "max_tokens": max_tokens, "temperature": 0, "seed": 42, "stream": True,
                "stream_options": {"include_usage": True}, "reasoning_effort": "none"}
        headers = {"Authorization": f"Bearer {self.key}"} if self.key else {}
        t0 = time.perf_counter()  # before the request, so TTFT includes the server's wait
        try:
            resp = self._post(f"{self.url}/inference/v1/chat/completions", body, headers)
        except urllib.error.HTTPError as e:
            msg = e.read().decode("utf-8", "replace")
            e.close()
            if "reasoning" not in msg.lower():
                raise urllib.error.HTTPError(e.url, e.code, e.reason, e.headers, io.BytesIO(msg.encode()))
            # Model can't disable reasoning (e.g. LFM2.5): retry without the field.
            # Its reasoning tokens are then counted in decode_tps and flagged in reasoning_chunks.
            body.pop("reasoning_effort")
            resp = self._post(f"{self.url}/inference/v1/chat/completions", body, headers)
        t_first = None; t_answer = None; text = []; usage = None; finished = False; reasoning = 0
        with resp:
            for raw in resp:
                if guard and guard.abort:
                    raise ThermalAbort()
                # The socket timeout only fires on silence; an engine that sends keep-alive
                # lines while stuck would never trip it, so cap the whole request too.
                if time.perf_counter() - t0 > self.timeout:
                    raise TimeoutError(f"request exceeded --timeout {self.timeout}s in total")
                line = raw.decode("utf-8", "replace").strip()
                if not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    finished = True
                    break
                try:
                    obj = json.loads(data)
                except json.JSONDecodeError:
                    continue
                if obj.get("error"):
                    raise RuntimeError(str(obj["error"]))
                if obj.get("usage"):
                    usage = obj["usage"]
                for ch in obj.get("choices") or []:
                    if ch.get("finish_reason"):
                        finished = True
                    d = ch.get("delta") or {}
                    if d.get("reasoning_content") or d.get("reasoning"):
                        reasoning += 1
                        if t_first is None:
                            t_first = time.perf_counter()
                    piece = d.get("content")
                    if piece:
                        if t_first is None:
                            t_first = time.perf_counter()
                        if t_answer is None:
                            t_answer = time.perf_counter()
                        text.append(piece)
        t_end = time.perf_counter()
        if not finished:
            raise RuntimeError(f"stream ended early after {len(text)} chunks (server crashed or connection dropped)")
        r = timing(t0, t_first, t_end, (usage or {}).get("completion_tokens") or len(text), "".join(text), t_answer)
        r["prompt_tokens"] = (usage or {}).get("prompt_tokens")
        r["token_source"] = "usage" if usage else "chunk count"
        r["reasoning_chunks"] = reasoning  # should be 0; >0 means the decode numbers are not comparable
        return r
    def unload(self, model=None):
        if have("magnitude"):
            sh(f"magnitude models stop {model}" if model else "magnitude models stop")
    def placement(self):
        return sh("magnitude status") if have("magnitude") else "(magnitude CLI not found)"
    def set_drafter(self, model, mode):
        return sh(f"magnitude models drafter {model} {mode}") if have("magnitude") else "(no CLI)"

def timing(t0, t_first, t_end, tokens, text, t_answer=None):
    # t_first = first generated token of ANY kind (reasoning or answer), so decode_tps counts
    # all completion tokens over the time they took, even for models that always think.
    # answer_s = time until the first visible answer token (equals ttft_s when nothing reasoned).
    ttft = (t_first - t0) if t_first else None
    dt = (t_end - t_first) if t_first else None
    return {"ttft_s": round(ttft, 3) if ttft is not None else None,
            "decode_tps": round((tokens - 1) / dt, 2) if dt and tokens > 1 else None,
            "answer_s": round(t_answer - t0, 3) if t_answer else None,
            "e2e_s": round(t_end - t0, 3), "completion_tokens": tokens, "text": text}

# =============================================================== results store
class Store:
    def __init__(self, out, resume):
        os.makedirs(out, exist_ok=True)
        self.out, self.path = out, os.path.join(out, "results.jsonl")
        self.done = set()
        if resume and os.path.exists(self.path):
            for r in self.all():
                self.done.add(r["key"])
        elif not resume and os.path.exists(self.path):
            pass  # keep appending; keys are unique per phase/case/run
    def all(self):
        rows = []
        if os.path.exists(self.path):
            with open(self.path) as f:
                for line in f:
                    line = line.strip()
                    if line:
                        try:
                            rows.append(json.loads(line))
                        except json.JSONDecodeError:
                            pass
        return rows
    def has(self, key):
        return key in self.done
    def add(self, rec):
        rec["ts"] = datetime.datetime.now().isoformat(timespec="seconds")
        with open(self.path, "a") as f:
            f.write(json.dumps(rec) + "\n")
        self.done.add(rec["key"])
    def meta(self, key, value):
        p = os.path.join(self.out, "meta.json")
        m = {}
        if os.path.exists(p):
            with open(p) as f:
                m = json.load(f)
        m[key] = value
        with open(p, "w") as f:
            json.dump(m, f, indent=2)
    def load_meta(self):
        p = os.path.join(self.out, "meta.json")
        if os.path.exists(p):
            with open(p) as f:
                return json.load(f)
        return {}

# =============================================================== measured run wrapper
def measured(store, key, base, engine, model, prompt, max_tokens, ctx, options, ctxobj, save_text=False):
    """Run one request with sampler + thermal guard; store ok/failed record. Returns record."""
    if store.has(key):
        return None
    th, card = ctxobj["th"], ctxobj["card"]
    cool_down(th)
    s = Sampler(card, th["abort_c"]); s.start()
    t_epoch = time.time()
    rec = dict(base, key=key, engine=engine.name, model=model, ctx=ctx)
    try:
        r = engine.chat(model, prompt, max_tokens, ctx=ctx, options=options, guard=s)
        rec.update(status="ok", **{k: v for k, v in r.items() if k != "text"})
        if save_text:
            rec["text"] = r["text"]
        rec["_text"] = r["text"]
    except ThermalAbort:
        rec.update(status="failed: thermal abort (>= %s °C)" % th["abort_c"])
    except urllib.error.HTTPError as e:
        rec.update(status=f"failed: HTTP {e.code} {e.read()[:200].decode('utf-8', 'replace')}")
    except Exception as e:
        rec.update(status=f"failed: {type(e).__name__}: {str(e)[:200]}")
    rec.update(s.stop())
    if engine.name == "ollama":
        # the model was loaded by warmup() before this run; look back far enough to see its load line
        rec["layers"] = ollama_layers_since(t_epoch - 3600, engine.service)
    text = rec.pop("_text", None)
    store.add(rec)
    rec["_text"] = text
    mark = "ok " if rec["status"] == "ok" else "ERR"
    print(f"    [{mark}] {key}: TTFT {fmt(rec.get('ttft_s'))}s  decode {fmt(rec.get('decode_tps'), 1)} tok/s"
          + (f"  server {fmt(rec.get('server_eval_tps'), 1)}" if rec.get('server_eval_tps') else "")
          + (f"  layers {rec['layers']}" if rec.get('layers') else "")
          + ("" if rec["status"] == "ok" else f"  ({rec['status']})"), flush=True)
    return rec

def warmup(engine, model, ctx, options):
    try:
        engine.chat(model, SHORT_PROMPT, 16, ctx=ctx, options=options)
        return None
    except urllib.error.HTTPError as e:
        return f"HTTP {e.code} {e.read()[:200].decode('utf-8', 'replace')}"
    except Exception as e:
        return f"{type(e).__name__}: {str(e)[:200]}"

def phase_versions(store, phase, when):
    store.meta(f"versions_{phase}_{when}", versions())

def check_version_drift(meta, phase):
    a, b = meta.get(f"versions_{phase}_before"), meta.get(f"versions_{phase}_after")
    if a and b and a != b:
        return [f"{k}: {a.get(k)} -> {b.get(k)}" for k in a if a.get(k) != b.get(k)]
    return []

def maybe_pull(args, engine_name, model):
    if not args.pull or not model or "REPLACE_ME" in str(model):
        return None
    t0 = time.time()
    if engine_name == "magnitude" and have("magnitude"):
        print(f"  pulling {model} on Magnitude (includes kernel tuning)...", flush=True)
        out = sh(f"magnitude models pull {model}", timeout=7200)
    elif engine_name == "ollama" and have("ollama"):
        print(f"  pulling {model} on Ollama...", flush=True)
        out = sh(f"ollama pull {model}", timeout=7200)
    else:
        return None
    return {"seconds": round(time.time() - t0, 1), "tail": out[-300:]}

# =============================================================== phases
def strip_machine_names(text):
    """Remove the laptop/desktop product name and vendor (DMI), which identify the machine more than needed."""
    for f in ("product_name", "product_family", "product_version", "board_name"):
        name = sh(f"cat /sys/class/dmi/id/{f} 2>/dev/null").strip()
        if len(name) > 3 and not name.lower().startswith(("to be filled", "default", "system product")):
            text = re.sub(re.escape(name) + r"\s*(·\s*)?", "", text)
    return text

def phase_setup(cfg, args, store):
    print("== Phase 0: setup checks (read-only) ==")
    lines = []
    def add(k, v):
        lines.append((k, v)); print(f"  {k}: {v}")
    add("OS", sh("grep PRETTY_NAME /etc/os-release | cut -d= -f2 | tr -d '\"'"))
    add("kernel", platform.release())
    add("CPU", sh("grep -m1 'model name' /proc/cpuinfo | cut -d: -f2").strip())
    add("RAM", sh("free -h | awk '/Mem:/{print $2}'"))
    for c in amd_cards():
        name = sh(f"lspci -s {c['pci']} 2>/dev/null | cut -d: -f3-") if have("lspci") else c["pci"]
        add(f"AMD GPU {c['pci']}", f"{name.strip()} | VRAM {c['vram_total'] / 2**20:.0f} MiB | {c['sysfs']}")
    card = pick_card(cfg["gpu"]["card"])
    add("sampling card", f"{card} (gpu.card = '{cfg['gpu']['card']}')")
    if have("vulkaninfo"):
        add("vulkan devices", "; ".join(re.findall(r"deviceName\s*=\s*(.+)", sh("vulkaninfo --summary 2>/dev/null"))) or "none found")
    else:
        add("vulkaninfo", "missing -> sudo dnf install vulkan-tools mesa-vulkan-drivers")
    for k, v in versions().items():
        add(f"version {k}", v)
    ol, mg = OllamaEngine(cfg, 10), MagnitudeEngine(cfg, 10)
    add("ollama API", "up" if ol.healthy() else f"DOWN at {ol.url}")
    add("magnitude API", "up" if mg.healthy() else f"DOWN at {mg.url} (start: tmux new -s mag 'magnitude serve')")
    if have("systemctl"):
        env = sh(f"systemctl show {ol.service} -p Environment")
        env = re.sub(r"\bPATH=\S+", "PATH=(redacted)", env)  # PATH holds home paths
        add("ollama service env", env or "(none)")
        add("ollama GPU pinning", "GGML_VK_VISIBLE_DEVICES set" if "GGML_VK_VISIBLE_DEVICES" in env
            else "not pinned in the unit env (see the device Ollama actually used below)")
        used = sorted(set(re.findall(r"using device (\S+ \(.+?\)) \([0-9a-fA-F:.]+\)", sh(f"journalctl -u {ol.service} --no-pager -n 5000 2>/dev/null | grep 'using device'"))))
        add("ollama devices used (log)", "; ".join(used) if used else "none in the recent log (load a model, then rerun setup)")
    j = sh(f"journalctl -u {ol.service} -n 1 --no-pager 2>&1")
    add("journal readable", "yes" if "No journal files" not in j and "Permission" not in j and not j.startswith("(failed") else f"no ({j[:80]}) - layer counts will be empty")
    cfgp = os.path.expanduser("~/.magnitude/config.json")
    if os.path.exists(cfgp):
        txt = open(cfgp).read()
        add("magnitude config", "mentions update setting: " + ", ".join(sorted(set(re.findall(r'"([^"]*update[^"]*)"', txt, re.I)))) if "update" in txt.lower() else "no update setting found")
    else:
        add("magnitude config", "not found (~/.magnitude/config.json)")
    if have("magnitude"):
        add("magnitude hardware", "\n" + strip_machine_names(sh("magnitude hardware")))
    add("opencode", sh("opencode --version") if have("opencode") else "not installed (only needed for Phase 6)")
    add("docker", "readable" if docker_restarts() is not None else "not readable (container restart check disabled)")
    store.meta("setup", lines)
    print("\n  Install Magnitude (read the script first):\n"
          "    curl -fsSL https://magnitude.dev/install.sh -o install.sh && less install.sh && sh install.sh")

def phase_baseline(cfg, args, store, ctxobj):
    print("== Phase 1: baseline ==")
    ol, mg = OllamaEngine(cfg, args.timeout), MagnitudeEngine(cfg, args.timeout)
    runs, mt = cfg["runs"], cfg["max_tokens"]
    prompt = SHORT_PROMPT
    if args.fit_target:
        configs = {f"fit{args.fit_target}": {}}
        print(f"  Ollama must already be restarted with LLAMA_ARG_FIT_TARGET={args.fit_target}.")
    else:
        configs = {"default": {}, "num_gpu99": {"num_gpu": 99}}
    for case in cfg["baseline"]["cases"]:
        if not args.skip_ollama:
            mg.unload(); time.sleep(2)
            for ctx in case["ctx"]:
                for cname, opts in configs.items():
                    base = {"phase": "baseline", "case": case["label"], "config": cname}
                    keyp = f"baseline|ollama|{case['label']}|{ctx}|{cname}"
                    if all(store.has(f"{keyp}|{i}") for i in range(1, runs + 1)):
                        continue
                    print(f"  ollama {case['ollama_tag']} ctx {ctx} {cname}")
                    ol.unload(case["ollama_tag"]); time.sleep(2)
                    err = warmup(ol, case["ollama_tag"], ctx, opts)
                    if err:
                        store.add(dict(base, key=f"{keyp}|1", engine="ollama", model=case["ollama_tag"], ctx=ctx, status=f"failed: {err}"))
                        print(f"    [ERR] load failed: {err}")
                        continue
                    for i in range(1, runs + 1):
                        measured(store, f"{keyp}|{i}", dict(base, run=i), ol, case["ollama_tag"], prompt, mt, ctx, opts, ctxobj)
            store.meta(f"placement_baseline_ollama_{case['label']}", ol.placement())
            ol.unload(case["ollama_tag"])
        if not args.skip_magnitude:
            pull = maybe_pull(args, "magnitude", case["magnitude_id"])
            if pull:
                store.meta(f"pull_{case['magnitude_id']}", pull)
            keyp = f"baseline|magnitude|{case['label']}|auto|default"
            if all(store.has(f"{keyp}|{i}") for i in range(1, runs + 1)):
                continue
            ol.unload(); time.sleep(2)
            print(f"  magnitude {case['magnitude_id']}")
            base = {"phase": "baseline", "case": case["label"], "config": "default"}
            err = warmup(mg, case["magnitude_id"], None, None)
            if err:
                store.add(dict(base, key=f"{keyp}|1", engine="magnitude", model=case["magnitude_id"], ctx="auto", status=f"failed: {err}"))
                print(f"    [ERR] load failed: {err}")
                continue
            store.meta(f"placement_baseline_magnitude_{case['label']}", mg.placement()
                       + ("\n\n" + sh(f"magnitude models show {case['magnitude_id']}") if have("magnitude") else ""))
            for i in range(1, runs + 1):
                measured(store, f"{keyp}|{i}", dict(base, run=i), mg, case["magnitude_id"], prompt, mt, "auto", None, ctxobj)
            mg.unload()

def phase_quick(cfg, args, store, ctxobj):
    print("== Phase 2: quick wins ==")
    q = cfg["quick"]
    engines = []
    if not args.skip_ollama:
        engines.append((OllamaEngine(cfg, args.timeout), q["ollama_tag"], q.get("ollama_options") or {}, 8192))
    if not args.skip_magnitude:
        engines.append((MagnitudeEngine(cfg, args.timeout), q["magnitude_id"], None, None))
    mt = cfg["max_tokens"]
    for eng, model, opts, ctx in engines:
        other = MagnitudeEngine(cfg, 10) if eng.name == "ollama" else OllamaEngine(cfg, 10)
        other.unload(); time.sleep(2)
        print(f"  {eng.name}: {model}")
        err = warmup(eng, model, ctx, opts)
        if err:
            store.add({"phase": "quick", "key": f"quick|{eng.name}|load", "engine": eng.name, "model": model, "status": f"failed: {err}"})
            print(f"    [ERR] load failed: {err}")
            continue
        # prefix cache: same ~4k prompt twice, unique nonce so the 1st is a cold prefix
        nonce = f"{eng.name}-{time.time():.0f}"
        long_p = code_context(4000, nonce)
        for i in (1, 2):
            measured(store, f"quick|{eng.name}|prefix|{i}", {"phase": "quick", "test": "prefix", "run": i},
                     eng, model, long_p, 64, ctx, opts, ctxobj)
        # determinism
        for i in (1, 2, 3):
            measured(store, f"quick|{eng.name}|determinism|{i}", {"phase": "quick", "test": "determinism", "run": i},
                     eng, model, SHORT_PROMPT, mt, ctx, opts, ctxobj, save_text=True)
        # concurrency
        for n in (1, 2, 3):
            key = f"quick|{eng.name}|concurrency|{n}"
            if store.has(key):
                continue
            cool_down(ctxobj["th"])
            results, errs = [None] * n, []
            s = Sampler(ctxobj["card"], ctxobj["th"]["abort_c"]); s.start()
            def worker(idx):
                try:
                    results[idx] = eng.chat(model, f"[{idx}] " + SHORT_PROMPT, mt, ctx=ctx, options=opts, guard=s)
                except Exception as e:
                    errs.append(f"{type(e).__name__}: {e}")
            t0 = time.perf_counter()
            ths = [threading.Thread(target=worker, args=(k,)) for k in range(n)]
            for t in ths: t.start()
            for t in ths: t.join()
            wall = time.perf_counter() - t0
            ok = [r for r in results if r]
            rec = {"phase": "quick", "test": "concurrency", "key": key, "engine": eng.name, "model": model, "n": n,
                   "status": "ok" if not errs else f"failed: {errs[0][:200]}",
                   "wall_s": round(wall, 3),
                   "total_tps": round(sum(r["completion_tokens"] for r in ok) / wall, 2) if ok else None,
                   "per_request": [{k: r[k] for k in ("ttft_s", "decode_tps", "completion_tokens")} for r in ok]}
            rec.update(s.stop())
            store.add(rec)
            print(f"    [{'ok ' if not errs else 'ERR'}] concurrency x{n}: total {fmt(rec['total_tps'], 1)} tok/s, wall {wall:.1f}s")
        store.meta(f"placement_quick_{eng.name}", eng.placement())
        eng.unload(model)

def ladder_models(cfg, engine_name):
    k = "ollama_tag" if engine_name == "ollama" else "magnitude_id"
    return [(m["label"], m.get(k)) for m in cfg["ladder"]["models"]
            if m.get(k) and "REPLACE_ME" not in str(m.get(k))]

def num_ctx_for(prompt_tokens, max_tokens):
    need = int(prompt_tokens * 1.15) + max_tokens + 64
    return ((need + 1023) // 1024) * 1024

def phase_ladder(cfg, args, store, ctxobj):
    print(f"== Phase 3: model ladder (GPU: {args.gpu or cfg['gpu']['card']}) ==")
    th, runs, mt = ctxobj["th"], args.ladder_runs, cfg["max_tokens"]
    contexts = cfg["ladder"]["contexts"]
    tag = args.gpu or cfg["gpu"]["card"]
    for ename in ("ollama", "magnitude"):
        if (ename == "ollama" and args.skip_ollama) or (ename == "magnitude" and args.skip_magnitude):
            continue
        eng = OllamaEngine(cfg, args.timeout) if ename == "ollama" else MagnitudeEngine(cfg, args.timeout)
        other = MagnitudeEngine(cfg, 10) if ename == "ollama" else OllamaEngine(cfg, 10)
        opts = (cfg["ladder"].get("ollama_options") or {}) if ename == "ollama" else None
        other.unload(); time.sleep(2)
        for label, model in ladder_models(cfg, ename):
            pull = maybe_pull(args, ename, model)
            if pull:
                store.meta(f"pull_{ename}_{model}", pull)
            print(f"  {ename}: {label} ({model})")
            err = warmup(eng, model, 2048 if ename == "ollama" else None, opts)
            if err:
                store.add({"phase": "ladder", "key": f"ladder|{tag}|{ename}|{label}|load", "engine": ename,
                           "model": model, "label": label, "gpu": tag, "status": f"failed: {err}"})
                print(f"    [ERR] load failed: {err}")
                if not args.no_stop:
                    print(f"    stopping {ename} ladder (use --no-stop to continue)")
                    break
                continue
            for target in contexts:
                prompt = code_context(target)
                ctx = num_ctx_for(target, mt) if ename == "ollama" else None
                for i in range(1, runs + 1):
                    measured(store, f"ladder|{tag}|{ename}|{label}|{target}|{i}",
                             {"phase": "ladder", "label": label, "gpu": tag, "target_ctx": target, "run": i, "drafter": "auto"},
                             eng, model, prompt, mt, ctx, opts, ctxobj)
            store.meta(f"placement_ladder_{tag}_{ename}_{label}", eng.placement())
            ok = usable(store.all(), tag, ename, label, contexts[0], th)
            print(f"    usable at {contexts[0]} ctx: {'YES' if ok else 'NO'}")
            if ok and ename == "magnitude" and not args.no_drafter_round:
                print("    drafter off round...")
                eng.set_drafter(model, "none")
                try:
                    p = code_context(contexts[0])
                    for i in range(1, min(runs, 3) + 1):
                        measured(store, f"ladder|{tag}|{ename}|{label}|{contexts[0]}|nodrafter|{i}",
                                 {"phase": "ladder", "label": label, "gpu": tag, "target_ctx": contexts[0], "run": i, "drafter": "none"},
                                 eng, model, p, mt, None, None, ctxobj)
                finally:
                    eng.set_drafter(model, "auto")
            eng.unload(model)
            if not ok and not args.no_stop:
                print(f"    {label} failed the usability gate; skipping larger models on {ename} (use --no-stop)")
                break

def usable(rows, tag, ename, label, ctx0, th):
    rs = [r for r in rows if r.get("phase") == "ladder" and r.get("gpu") == tag and r.get("engine") == ename
          and r.get("label") == label and r.get("target_ctx") == ctx0 and r.get("drafter") == "auto" and r.get("status") == "ok"]
    if not rs:
        return False
    t, d = med([r.get("ttft_s") for r in rs]), med([r.get("decode_tps") for r in rs])
    return t is not None and d is not None and t <= th["ttft_s"] and d >= th["decode_tps"]

def phase_quality(cfg, args, store, ctxobj):
    print("== Phase 4: quality ==")
    rows, tag, th = store.all(), cfg["gpu"]["card"], ctxobj["th"]
    for ename in ("ollama", "magnitude"):
        if (ename == "ollama" and args.skip_ollama) or (ename == "magnitude" and args.skip_magnitude):
            continue
        eng = OllamaEngine(cfg, args.timeout) if ename == "ollama" else MagnitudeEngine(cfg, args.timeout)
        other = MagnitudeEngine(cfg, 10) if ename == "ollama" else OllamaEngine(cfg, 10)
        opts = (cfg["ladder"].get("ollama_options") or {}) if ename == "ollama" else None
        other.unload(); time.sleep(2)
        models = ladder_models(cfg, ename)
        tested = [l for l, _ in models if any(r.get("phase") == "ladder" and r.get("engine") == ename and r.get("label") == l for r in rows)]
        if tested and not args.all_models:
            models = [(l, m) for l, m in models if usable(rows, tag, ename, l, cfg["ladder"]["contexts"][0], th)]
            print(f"  {ename}: testing models that passed the ladder gate: {[l for l, _ in models] or 'none'} (--all-models for all)")
        for label, model in models:
            print(f"  {ename}: {label}")
            err = warmup(eng, model, 4096 if ename == "ollama" else None, opts)
            if err:
                store.add({"phase": "quality", "key": f"quality|{ename}|{label}|load", "engine": ename, "label": label, "model": model, "status": f"failed: {err}"})
                print(f"    [ERR] load failed: {err}")
                continue
            for tset in (["basic", "hard"] if args.tasks == "all" else [args.tasks]):
              for name, desc, tests in QUALITY_SETS[tset]:
                key = f"quality|{ename}|{label}|{name}"
                if store.has(key):
                    continue
                cool_down(th, quiet=True)
                rec = {"phase": "quality", "key": key, "engine": ename, "label": label, "model": model, "task": name, "set": tset}
                try:
                    limit = 768 if tset == "basic" else 1536
                    r = eng.chat(model, quality_prompt(desc), limit, ctx=4096 if ename == "ollama" else None, options=opts)
                    passed, why = run_quality_test(extract_code(r["text"]), tests)
                    if not passed and (r.get("completion_tokens") or 0) >= limit:
                        why = f"answer cut off at the {limit}-token limit; {why}"
                    rec.update(status="ok", passed=passed, error=why, decode_tps=r["decode_tps"],
                               completion_tokens=r.get("completion_tokens"), answer=r["text"][:8000])
                except Exception as e:
                    rec.update(status=f"failed: {type(e).__name__}: {str(e)[:200]}", passed=False, error="request failed")
                store.add(rec)
                print(f"    {'PASS' if rec['passed'] else 'fail'} {name} {rec.get('error') or ''}")
            eng.unload(model)

def phase_soak(cfg, args, store, ctxobj):
    print("== Phase 5: real conditions ==")
    th = ctxobj["th"]
    models = {l: (o, m) for l, o, m in [(x["label"], x.get("ollama_tag"), x.get("magnitude_id")) for x in cfg["ladder"]["models"]]}
    label = args.model or cfg["ladder"]["models"][0]["label"]
    if label not in models:
        raise SystemExit(f"--model must be one of: {list(models)}")
    for ename in ("ollama", "magnitude"):
        if (ename == "ollama" and args.skip_ollama) or (ename == "magnitude" and args.skip_magnitude):
            continue
        model = models[label][0 if ename == "ollama" else 1]
        if not model or "REPLACE_ME" in str(model):
            print(f"  {ename}: no model for {label}, skipping")
            continue
        eng = OllamaEngine(cfg, args.timeout) if ename == "ollama" else MagnitudeEngine(cfg, args.timeout)
        other = MagnitudeEngine(cfg, 10) if ename == "ollama" else OllamaEngine(cfg, 10)
        opts = (cfg["ladder"].get("ollama_options") or {}) if ename == "ollama" else None
        ctx = 4096 if ename == "ollama" else None
        other.unload(); eng.unload(model); time.sleep(3)
        base = {"phase": "soak", "label": label}
        # cold start
        print(f"  {ename}: cold start")
        measured(store, f"soak|{ename}|{label}|coldstart|{int(time.time())}", dict(base, test="coldstart"),
                 eng, model, SHORT_PROMPT, 64, ctx, opts, ctxobj)
        # idle cost
        pids = proc_pids(ENGINE_PROC[ename])
        print(f"  {ename}: idle cost over {args.idle_minutes} min (pids {pids})")
        hz = os.sysconf("SC_CLK_TCK")
        t0, c0 = time.time(), proc_cpu_ticks(pids)
        rss = []
        while time.time() - t0 < args.idle_minutes * 60:
            rss.append(proc_rss_mb(pids)); time.sleep(5)
        # Only count processes alive at both ends: a model runner that exits during the idle
        # window (e.g. Ollama unloading the model) would otherwise make the delta negative.
        c1 = proc_cpu_ticks(pids)
        cpu_pct = sum(c1[p] - c0[p] for p in c1 if p in c0) / hz / (time.time() - t0) * 100
        store.add(dict(base, key=f"soak|{ename}|{label}|idle|{int(t0)}", engine=ename, model=model, test="idle", status="ok",
                       idle_cpu_pct=round(cpu_pct, 2), idle_rss_mb=round(med(rss) or 0, 1), pids=pids))
        print(f"    idle CPU {cpu_pct:.2f}%  RSS {med(rss) or 0:.0f} MB")
        # outbound connections
        conns = sh("ss -tpn 2>/dev/null")
        mine = []
        for l in conns.splitlines()[1:]:
            parts = l.split()
            if len(parts) < 6 or ENGINE_PROC[ename] not in l:
                continue
            peer = parts[4]
            if re.match(r"^(127\.|\[::1\]|\[::ffff:127\.|::1)", peer):
                continue
            # Keep only the remote end and the process name: the local address is the machine's LAN IP.
            proc = re.search(r'users:\(\("([^"]+)"', l)
            mine.append(f"{peer} ({proc.group(1) if proc else '?'})")
        store.add(dict(base, key=f"soak|{ename}|{label}|outbound|{int(time.time())}", engine=ename, test="outbound", status="ok",
                       connections=mine[:20]))
        print(f"    outbound (non-local) connections: {len(mine)}")
        # soak loop
        if args.duration > 0:
            print(f"  {ename}: soak for {args.duration} min")
            restarts0, oom_t = docker_restarts(), time.time()
            end, i = time.time() + args.duration * 60, 0
            while time.time() < end:
                i += 1
                rec = measured(store, f"soak|{ename}|{label}|loop|{int(oom_t)}|{i}", dict(base, test="loop", run=i),
                               eng, model, SHORT_PROMPT, cfg["max_tokens"], ctx, opts,
                               {"th": dict(th, cool_max_s=0), "card": ctxobj["card"]})
                if rec is not None:
                    store.add(dict(base, key=f"soak|{ename}|{label}|rss|{int(oom_t)}|{i}", engine=ename, test="rss", status="ok",
                                   run=i, rss_mb=round(proc_rss_mb(proc_pids(ENGINE_PROC[ename])), 1)))
                    if rec["status"].startswith("failed: thermal"):
                        print("    thermal abort, cooling before continuing")
                        cool_down(th)
            restarts1 = docker_restarts()
            changed = []
            if restarts0 is not None and restarts1 is not None:
                for name, (cnt, oom) in restarts1.items():
                    if name in restarts0 and (cnt != restarts0[name][0] or oom != restarts0[name][1]):
                        changed.append(f"{name}: restarts {restarts0[name][0]}->{cnt}, OOMKilled={oom}")
            store.add(dict(base, key=f"soak|{ename}|{label}|health|{int(oom_t)}", engine=ename, test="health", status="ok",
                           docker_changes=changed, kernel_ooms=kernel_ooms_since(oom_t)[:10],
                           docker_checked=restarts0 is not None))
        eng.unload(model)
    print("\n  To verify the offline claim yourself: at the machine's own keyboard (NOT over SSH - it cuts your connection),\n"
          "  run `nmcli networking off`, send one request with curl to each engine, then `nmcli networking on`.")

# =============================================================== Phase 6: agent (OpenCode)
AGENT_TASKS = {
    "off_by_one": {
        "prompt": "The function last_n in stats.py should return the last n items of a list, but the tests fail. "
                  "Fix the bug in stats.py. Run `python3 test_stats.py` to check. Do not modify test_stats.py.",
        "test": "test_stats.py",
        "files": {
            "stats.py": "def last_n(items, n):\n    \"\"\"Return the last n items (all items if n >= len).\"\"\"\n    if n <= 0:\n        return []\n    return items[-n - 1:]\n\n\ndef mean(items):\n    return sum(items) / len(items) if items else 0.0\n",
            "test_stats.py": "from stats import last_n, mean\n\nassert last_n([1, 2, 3, 4, 5], 2) == [4, 5]\nassert last_n([1, 2, 3], 3) == [1, 2, 3]\nassert last_n([1, 2, 3], 10) == [1, 2, 3]\nassert last_n([1, 2, 3], 0) == []\nassert mean([2, 4]) == 3.0\nprint('OK')\n",
        },
    },
    "missing_function": {
        "prompt": "Implement slugify(text) in textutils.py: lowercase, replace every run of non-alphanumeric characters with a single '-', "
                  "and strip leading/trailing '-'. Run `python3 test_textutils.py` to check. Do not modify test_textutils.py.",
        "test": "test_textutils.py",
        "files": {
            "textutils.py": "def title_case(text):\n    return ' '.join(w.capitalize() for w in text.split())\n\n\ndef slugify(text):\n    raise NotImplementedError\n",
            "test_textutils.py": "from textutils import slugify, title_case\n\nassert slugify('Hello, World!') == 'hello-world'\nassert slugify('  Multiple   spaces  ') == 'multiple-spaces'\nassert slugify('Already-slugged') == 'already-slugged'\nassert slugify('Año 2026: ¿Qué?') in ('a-o-2026-qu', 'año-2026-qué', 'ano-2026-que')\nassert title_case('hi there') == 'Hi There'\nprint('OK')\n",
        },
    },
    "rename_across_files": {
        "prompt": "Rename the function area_rect to rectangle_area everywhere in this repository (geometry.py and report.py), "
                  "keeping behavior the same. Run `python3 test_geometry.py` to check. Do not modify test_geometry.py.",
        "test": "test_geometry.py",
        "files": {
            "geometry.py": "def area_rect(w, h):\n    return w * h\n\n\ndef perimeter_rect(w, h):\n    return 2 * (w + h)\n",
            "report.py": "from geometry import area_rect, perimeter_rect\n\n\ndef summary(w, h):\n    return f'area={area_rect(w, h)} perimeter={perimeter_rect(w, h)}'\n",
            "test_geometry.py": "import geometry, report\n\nassert not hasattr(geometry, 'area_rect'), 'old name still exists'\nassert geometry.rectangle_area(3, 4) == 12\nassert report.summary(3, 4) == 'area=12 perimeter=14'\nprint('OK')\n",
        },
    },
    "parser_bug": {
        "prompt": "parse_config in config.py should parse 'key = value' lines, ignore blank lines and lines starting with '#', "
                  "strip whitespace around keys and values, and keep any '=' that appears inside the value. The tests fail; fix config.py. "
                  "Run `python3 test_config.py` to check. Do not modify test_config.py.",
        "test": "test_config.py",
        "files": {
            "config.py": "def parse_config(text):\n    result = {}\n    for line in text.splitlines():\n        if line.startswith('#'):\n            continue\n        key, value = line.split('=')\n        result[key] = value\n    return result\n",
            "test_config.py": "from config import parse_config\n\ntext = '''\n# comment\nname = homelab\n\nurl = http://x/?a=1&b=2\n  port=8080  \n'''\nassert parse_config(text) == {'name': 'homelab', 'url': 'http://x/?a=1&b=2', 'port': '8080'}\nassert parse_config('') == {}\nprint('OK')\n",
        },
    },
}

AGENT_REFERENCE_FIXES = {  # used only by the self-check (`agent --self-check`)
    "off_by_one": {"stats.py": "def last_n(items, n):\n    if n <= 0:\n        return []\n    return items[-n:]\n\n\ndef mean(items):\n    return sum(items) / len(items) if items else 0.0\n"},
    "missing_function": {"textutils.py": "import re\n\ndef title_case(text):\n    return ' '.join(w.capitalize() for w in text.split())\n\n\ndef slugify(text):\n    return re.sub(r'[^a-z0-9]+', '-', text.lower()).strip('-')\n"},
    "rename_across_files": {"geometry.py": "def rectangle_area(w, h):\n    return w * h\n\n\ndef perimeter_rect(w, h):\n    return 2 * (w + h)\n",
                            "report.py": "from geometry import rectangle_area, perimeter_rect\n\n\ndef summary(w, h):\n    return f'area={rectangle_area(w, h)} perimeter={perimeter_rect(w, h)}'\n"},
    "parser_bug": {"config.py": "def parse_config(text):\n    result = {}\n    for line in text.splitlines():\n        line = line.strip()\n        if not line or line.startswith('#'):\n            continue\n        key, value = line.split('=', 1)\n        result[key.strip()] = value.strip()\n    return result\n"},
}

def write_task(dirpath, task):
    os.makedirs(dirpath, exist_ok=True)
    for name, content in task["files"].items():
        with open(os.path.join(dirpath, name), "w", encoding="utf-8") as f:
            f.write(content)

def run_task_test(dirpath, test_file, timeout=30):
    rc, out, err = _sandbox_run([sys.executable, "-s", "-E", "-X", "utf8", test_file], dirpath, timeout)
    if rc is None:
        return False, "test timeout"
    r = subprocess.CompletedProcess([], rc, out, err)
    if r.returncode == 0 and "OK" in r.stdout:
        return True, ""
    return False, ((r.stderr.strip().splitlines() or ["no output"])[-1])[:200]

def file_hash(path):
    import hashlib
    try:
        with open(path, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()
    except OSError:
        return None

class StepProxy:
    """Local proxy between OpenCode and an engine. Records one entry per model call:
    time to first content/tool-call byte, total time, request size and token usage if reported."""
    def __init__(self, port):
        import http.server
        self.port, self.records, self.target, self.auth = port, [], None, {}
        proxy = self
        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass
            def _forward(self, method):
                import http.client, urllib.parse
                n = int(self.headers.get("Content-Length") or 0)
                body = self.rfile.read(n) if n else None
                suffix = self.path.split("/v1", 1)[1] if "/v1" in self.path else self.path
                u = urllib.parse.urlsplit(proxy.target + suffix)
                t0 = time.perf_counter()
                rec = {"method": method, "path": suffix, "req_bytes": n, "status": None, "ttft_s": None}
                if body and method == "POST":
                    try:
                        j = json.loads(body)
                        rec["messages"] = len(j.get("messages") or [])
                        rec["tools"] = len(j.get("tools") or [])
                    except Exception:
                        pass
                try:
                    conn = http.client.HTTPConnection(u.hostname, u.port or 80, timeout=900)
                    hdrs = {"Content-Type": self.headers.get("Content-Type", "application/json"), "Accept": self.headers.get("Accept", "*/*")}
                    hdrs.update(proxy.auth)
                    conn.request(method, u.path + (("?" + u.query) if u.query else ""), body, hdrs)
                    r = conn.getresponse()
                    rec["status"] = r.status
                    self.send_response(r.status)
                    self.send_header("Content-Type", r.getheader("Content-Type", "application/json"))
                    self.send_header("Connection", "close")
                    self.end_headers()
                    tail = b""
                    pat = re.compile(rb'"content"\s*:\s*"[^"]|"tool_calls"\s*:\s*\[\s*\{|"reasoning_content"\s*:\s*"[^"]')
                    while True:
                        chunk = r.read1(65536)
                        if not chunk:
                            break
                        if rec["ttft_s"] is None and pat.search(chunk):
                            rec["ttft_s"] = round(time.perf_counter() - t0, 3)
                        tail = (tail + chunk)[-65536:]
                        try:
                            self.wfile.write(chunk); self.wfile.flush()
                        except (BrokenPipeError, ConnectionResetError):
                            break
                    for m in re.finditer(rb'"usage"\s*:\s*(\{[^{}]*\})', tail):
                        try:
                            us = json.loads(m.group(1))
                            rec["prompt_tokens"] = us.get("prompt_tokens")
                            rec["completion_tokens"] = us.get("completion_tokens")
                        except Exception:
                            pass
                except Exception as e:
                    rec["status"] = f"error: {type(e).__name__}: {e}"
                    try:
                        self.send_response(502); self.end_headers()
                    except Exception:
                        pass
                rec["total_s"] = round(time.perf_counter() - t0, 3)
                proxy.records.append(rec)
            def do_POST(self):
                self._forward("POST")
            def do_GET(self):
                self._forward("GET")
        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", port), Handler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
    @property
    def base(self):
        return f"http://127.0.0.1:{self.port}/v1"
    def close(self):
        self.server.shutdown()

def opencode_major(cmd0):
    v = sh(f"{cmd0} --version")
    m = re.search(r"(\d+)\.\d+", v)
    return (int(m.group(1)) if m else None), v

def opencode_config(schema, model_id, base, acfg):
    if schema == "v1":
        c = {"$schema": "https://opencode.ai/config.json", "model": f"bench/{model_id}", "autoupdate": False,
             "provider": {"bench": {"npm": "@ai-sdk/openai-compatible", "name": "Bench proxy",
                                    "options": {"baseURL": base, "apiKey": "bench"},
                                    "models": {model_id: {"name": model_id, "limit": {"context": acfg["context_limit"], "output": acfg["output_limit"]}}}}},
             "permission": {"edit": "allow", "bash": "allow", "webfetch": "deny"}}
    else:
        c = {"$schema": "https://opencode.ai/config.json", "model": f"bench/{model_id}",
             "providers": {"bench": {"name": "Bench proxy", "package": "@opencode/ai/providers/openai-compatible",
                                     "env": ["BENCH_API_KEY"], "settings": {"baseURL": base},
                                     "models": {model_id: {"name": model_id}}}}}
    return deep_merge(c, acfg.get("extra_config") or {})

def deep_merge(a, b):
    out = dict(a)
    for k, v in b.items():
        out[k] = deep_merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out

def ollama_ctx_model(tag, num_ctx):
    """Create (once) a local alias of tag with a bigger num_ctx so OpenCode's long prompt isn't cut off."""
    name = re.sub(r"[^a-zA-Z0-9._-]", "-", tag) + f"-ctx{num_ctx // 1024}k"
    if name in sh("ollama list"):
        return name, False
    with tempfile.TemporaryDirectory() as d:
        mf = os.path.join(d, "Modelfile")
        with open(mf, "w") as f:
            f.write(f"FROM {tag}\nPARAMETER num_ctx {num_ctx}\n")
        out = sh(f"ollama create {name} -f {mf}", timeout=600)
    if "error" in out.lower():
        raise RuntimeError(f"ollama create failed: {out[-200:]}")
    return name, True

def quick_summary(rows):
    q = [r for r in rows if r.get("phase") == "quick"]
    summary = {}
    for e in ("ollama", "magnitude"):
        p1 = ok_rows(q, engine=e, test="prefix", run=1); p2 = ok_rows(q, engine=e, test="prefix", run=2)
        t1 = p1[-1]["ttft_s"] if p1 else None; t2 = p2[-1]["ttft_s"] if p2 else None
        texts = [r.get("text") for r in q if r.get("engine") == e and r.get("test") == "determinism" and r.get("status") == "ok"]
        conc = {n: (ok_rows(q, engine=e, test="concurrency", n=n) or [{}])[-1].get("total_tps") for n in (1, 2, 3)}
        if any([t1, t2, texts, any(conc.values())]):
            summary[e] = {"t1": t1, "t2": t2, "texts": texts, "conc": conc}
    go, gains = None, []
    if "ollama" in summary and "magnitude" in summary:
        o, m = summary["ollama"], summary["magnitude"]
        def g(a, b, inv=False):
            if not a or not b: return None
            return (b / a - 1) if inv else (a / b - 1)
        vals = (("single-request speed", g(m["conc"][1], o["conc"][1])), ("prefix-cache TTFT", g(m["t2"], o["t2"], True)),
                ("3-request throughput", g(m["conc"][3], o["conc"][3])))
        gains = [(n, v) for n, v in vals if v is not None]
        go = any(v >= 0.15 for _, v in gains)
    return summary, go, gains

def phase_agent(cfg, args, store, ctxobj):
    print("== Phase 6: agent (OpenCode) ==")
    acfg = cfg.get("agent") or DEFAULT_CONFIG["agent"]
    th = ctxobj["th"]
    if args.self_check:
        ok = True
        for name, task in AGENT_TASKS.items():
            with tempfile.TemporaryDirectory() as d:
                write_task(d, task)
                before, _ = run_task_test(d, task["test"])
                for fn, content in AGENT_REFERENCE_FIXES[name].items():
                    with open(os.path.join(d, fn), "w") as f:
                        f.write(content)
                after, why = run_task_test(d, task["test"])
            print(f"  {name}: fails before fix: {not before}, passes after fix: {after} {why}")
            ok = ok and (not before) and after
        print("  self-check", "PASSED" if ok else "FAILED")
        return
    rows = store.all()
    _, go, _ = quick_summary(rows)
    if not args.force:
        problems = []
        if go is None:
            problems.append("no Phase 2 (quick) results yet")
        elif not go:
            problems.append("Phase 2 verdict was NO-GO")
        if problems:
            raise SystemExit("Agent phase gated: " + "; ".join(problems) + ". Run `quick` first, or pass --force.")
    cmd = list(acfg.get("command") or ["opencode", "run"])
    if cmd[0].startswith("./"):  # relative to this script's folder, so the repo works from any path
        cmd[0] = os.path.join(os.path.dirname(os.path.abspath(__file__)), cmd[0][2:])
    if not have(cmd[0]):
        raise SystemExit(f"`{cmd[0]}` not found. Install OpenCode first (see https://opencode.ai).")
    schema = acfg.get("schema", "auto")
    major, vstr = opencode_major(cmd[0])
    if schema == "auto":
        schema = "v1" if major == 1 else "v2"
    store.meta("opencode_version", f"{vstr} (config schema {schema})")
    print(f"  OpenCode {vstr} -> config schema {schema}")
    proxy = StepProxy(int(acfg.get("proxy_port", 18080)))
    tasks = list(AGENT_TASKS) if not args.task else [args.task]
    attempts = args.attempts or acfg.get("attempts", 3)
    tmo = (args.agent_timeout or acfg.get("timeout_min", 15)) * 60
    logdir = os.path.join(store.out, "agent-logs"); os.makedirs(logdir, exist_ok=True)
    try:
        for m in acfg["models"]:
            for ename in ("ollama", "magnitude"):
                if (ename == "ollama" and args.skip_ollama) or (ename == "magnitude" and args.skip_magnitude):
                    continue
                model = m.get("ollama_tag") if ename == "ollama" else m.get("magnitude_id")
                if not model or "REPLACE_ME" in str(model):
                    continue
                eng = OllamaEngine(cfg, args.timeout) if ename == "ollama" else MagnitudeEngine(cfg, args.timeout)
                other = MagnitudeEngine(cfg, 10) if ename == "ollama" else OllamaEngine(cfg, 10)
                other.unload(); time.sleep(2)
                served = model
                if ename == "ollama":
                    try:
                        served, created = ollama_ctx_model(model, int(acfg.get("ollama_num_ctx", 16384)))
                        if created:
                            print(f"  created Ollama alias {served} (num_ctx {acfg.get('ollama_num_ctx', 16384)}); remove later with `ollama rm {served}`")
                    except Exception as e:
                        print(f"  [ERR] {e}")
                        continue
                    proxy.target, proxy.auth = eng.url + "/v1", {}
                else:
                    proxy.target = eng.url + "/inference/v1"
                    proxy.auth = {"Authorization": f"Bearer {eng.key}"} if eng.key else {}
                err = warmup(eng, served, None, None)
                if err:
                    store.add({"phase": "agent", "key": f"agent|{ename}|{m['label']}|load", "engine": ename, "label": m["label"], "status": f"failed: {err}"})
                    print(f"  [ERR] {ename} {m['label']}: load failed: {err}")
                    continue
                for tname in tasks:
                    task = AGENT_TASKS[tname]
                    for i in range(1, attempts + 1):
                        key = f"agent|{ename}|{m['label']}|{tname}|{i}"
                        if store.has(key):
                            continue
                        cool_down(th)
                        rec = {"phase": "agent", "key": key, "engine": ename, "label": m["label"], "model": served, "task": tname, "run": i}
                        with tempfile.TemporaryDirectory(prefix="agent-") as work:
                            write_task(work, task)
                            test_path = os.path.join(work, task["test"])
                            h0 = file_hash(test_path)
                            conf = opencode_config(schema, served, proxy.base, acfg)
                            with open(os.path.join(work, "opencode.json"), "w") as f:
                                json.dump(conf, f, indent=2)
                            env = dict(os.environ, OPENCODE_CONFIG_CONTENT=json.dumps(conf), BENCH_API_KEY="bench")
                            proxy.records = []
                            s = Sampler(ctxobj["card"], th["abort_c"]); s.start()
                            t0 = time.perf_counter(); status = "ok"
                            logf = os.path.join(logdir, f"{ename}_{re.sub(r'[^A-Za-z0-9]+', '-', m['label'])}_{tname}_{i}.log")
                            with open(logf, "w") as lf:
                                p = subprocess.Popen(cmd + [task["prompt"]], cwd=work, env=env, stdout=lf, stderr=subprocess.STDOUT,
                                                     stdin=subprocess.DEVNULL, start_new_session=True)
                                while p.poll() is None:
                                    if time.perf_counter() - t0 > tmo:
                                        status = f"failed: timeout after {tmo / 60:.1f} min"; break
                                    if s.abort:
                                        status = f"failed: thermal abort (>= {th['abort_c']} °C)"; break
                                    time.sleep(1)
                                if p.poll() is None:
                                    try:
                                        os.killpg(p.pid, 15); time.sleep(3); os.killpg(p.pid, 9)
                                    except ProcessLookupError:
                                        pass
                                    p.wait()
                            wall = time.perf_counter() - t0
                            rec.update(s.stop())
                            passed, why = run_task_test(work, task["test"])
                            tampered = file_hash(test_path) != h0
                            if tampered:
                                passed, why = False, "test file was modified"
                            steps = [r for r in proxy.records if r["method"] == "POST"]
                            rec.update(status=status, exit_code=p.returncode, passed=passed if status == "ok" else False,
                                       error=why if status == "ok" else status, wall_s=round(wall, 1), steps=len(steps),
                                       step_ttft=[r.get("ttft_s") for r in steps], step_total=[r.get("total_s") for r in steps],
                                       step_prompt_tokens=[r.get("prompt_tokens") for r in steps],
                                       step_errors=[r["status"] for r in steps if r.get("status") != 200], log=os.path.relpath(logf, store.out))
                        store.add(rec)
                        t1 = rec["step_ttft"][0] if rec["step_ttft"] else None
                        later = med(rec["step_ttft"][1:])
                        print(f"    [{'PASS' if rec['passed'] else 'fail'}] {ename} {m['label']} {tname} #{i}: {rec['wall_s']}s, "
                              f"{rec['steps']} steps, step TTFT first {fmt(t1)}s / later {fmt(later)}s"
                              + ("" if rec["passed"] else f"  ({rec['error']})"), flush=True)
                eng.unload(served)
    finally:
        proxy.close()

# =============================================================== report
def med(xs):
    xs = [x for x in xs if isinstance(x, (int, float))]
    return statistics.median(xs) if xs else None

def fmt(x, nd=2):
    return "—" if x is None else f"{x:.{nd}f}"

def pct(new, old):
    return "—" if not new or not old else f"{(new - old) / old * 100:+.1f}%"

def maxv(rows, k):
    xs = [r.get(k) for r in rows if isinstance(r.get(k), (int, float))]
    return max(xs) if xs else None

def ok_rows(rows, **kw):
    return [r for r in rows if r.get("status") == "ok" and all(r.get(k) == v for k, v in kw.items())]

def build_report(cfg, store):
    rows, meta = store.all(), store.load_meta()
    L = ["# Magnitude vs Ollama — benchmark report", ""]
    L.append(f"_Generated {datetime.datetime.now():%Y-%m-%d %H:%M}. GPU target: {cfg['gpu']['label']} (`{cfg['gpu']['card']}`)._\n")

    if meta.get("conditions"):
        L.append("## Measurement conditions\n\n| | |\n|---|---|")
        for k, v in meta["conditions"].items():
            L.append(f"| {k} | {str(v).replace('|', '/')} |")
        flagged = [r["key"] for r in rows if r.get("reasoning_chunks")]
        if flagged:
            L.append(f"| rows where the model reasoned anyway | {len(flagged)} (decode includes reasoning tokens): "
                     + ", ".join(f"`{k}`" for k in flagged[:8]) + (" …" if len(flagged) > 8 else "") + " |")
        L.append("")

    if meta.get("setup"):
        L.append("## Setup\n\n| | |\n|---|---|")
        for k, v in meta["setup"]:
            v = str(v).strip().replace("|", "/").replace("\n", "<br>")
            L.append(f"| {k} | {v} |")
        L.append("")

    drift = []
    for ph in ("baseline", "quick", "ladder", "quality", "soak", "agent"):
        for d in check_version_drift(meta, ph):
            drift.append(f"- **{ph}:** {d}")
    if drift:
        L.append("> ⚠️ **Version changed during a phase — those results may be invalid:**")
        L += ["> " + d for d in drift]
        L.append("")

    # ---- baseline
    b = [r for r in rows if r.get("phase") == "baseline"]
    if b:
        L.append("## Phase 1 — baseline (reproducing previous PR results)\n")
        L.append("| Model / quant | ctx | Engine / config | Layers on GPU | Server tok/s | Client decode tok/s | TTFT (s) | Peak VRAM (MiB) | Previous tok/s | Δ vs previous | Check |")
        L.append("|---|---|---|---|---|---|---|---|---|---|---|")
        for case in cfg["baseline"]["cases"]:
            best_ol = None
            for ctx in case["ctx"]:
                for cname in sorted({r["config"] for r in b if r.get("engine") == "ollama" and r.get("case") == case["label"] and r.get("ctx") == ctx}):
                    rs = ok_rows(b, engine="ollama", case=case["label"], ctx=ctx, config=cname)
                    fails = [r for r in b if r.get("engine") == "ollama" and r.get("case") == case["label"] and r.get("ctx") == ctx and r.get("config") == cname and r.get("status") != "ok"]
                    st = med([r.get("server_eval_tps") for r in rs])
                    ct = med([r.get("decode_tps") for r in rs])
                    layers = next((r["layers"] for r in reversed(rs) if r.get("layers")), None)
                    prior = (case.get("prior", {}).get(str(ctx), {}) or {}).get(cname)
                    ptps = prior[1] if prior else None
                    cmp_v = st or ct
                    check = "—"
                    if cmp_v and ptps:
                        check = "PASS" if abs(cmp_v - ptps) / ptps <= 0.05 else "WARN"
                    if not rs and fails:
                        check = "FAILED: " + fails[-1]["status"][8:80]
                    if cmp_v and (best_ol is None or cmp_v > best_ol[0]):
                        best_ol = (cmp_v, f"{cname} @ ctx {ctx}")
                    pl = f"{layers or '—'}" + (f" (was {prior[0]}/{case.get('layers_total', '?')})" if prior else "")
                    L.append(f"| {case['label']} | {ctx} | ollama / {cname} | {pl} | {fmt(st, 1)} | {fmt(ct, 1)} | "
                             f"{fmt(med([r.get('ttft_s') for r in rs]))} | {fmt(med([r.get('peak_vram_mib') for r in rs]), 0)} | "
                             f"{fmt(ptps, 1)} | {pct(cmp_v, ptps)} | {check} |")
            rs = ok_rows(b, engine="magnitude", case=case["label"])
            mfail = [r for r in b if r.get("engine") == "magnitude" and r.get("case") == case["label"] and r.get("status") != "ok"]
            mt = med([r.get("decode_tps") for r in rs])
            if rs or mfail:
                L.append(f"| {case['label']} | auto | **magnitude** | see placement | — | {fmt(mt, 1)} | "
                         f"{fmt(med([r.get('ttft_s') for r in rs]))} | {fmt(med([r.get('peak_vram_mib') for r in rs]), 0)} | — | — | "
                         f"{'FAILED: ' + mfail[-1]['status'][8:80] if not rs and mfail else ''} |")
            if mt and best_ol:
                L.append(f"| | | **Magnitude vs best Ollama ({best_ol[1]})** | | | **{mt / best_ol[0]:.2f}x** | | | | | |")
        L.append("\n_Server tok/s = Ollama eval_count / eval_duration (same metric as `ollama run --verbose`). Client decode = (tokens − 1) / time after first token; it's the only metric Magnitude exposes. Check = PASS if within ±5% of the previously posted number._\n")
        L.append("<details><summary>Device placement</summary>\n")
        for k, v in meta.items():
            if k.startswith("placement_baseline"):
                L.append(f"`{k[19:]}`\n```\n{v}\n```")
        L.append("</details>\n")

    # ---- quick
    q = [r for r in rows if r.get("phase") == "quick"]
    if q:
        L.append("## Phase 2 — quick wins\n")
        L.append("| Engine | Prefix 1st TTFT (s) | Prefix 2nd TTFT (s) | Cache speedup | Deterministic (3 runs) | x1 tok/s | x2 total tok/s | x3 total tok/s |")
        L.append("|---|---|---|---|---|---|---|---|")
        summary = {}
        for e in ("ollama", "magnitude"):
            p1 = ok_rows(q, engine=e, test="prefix", run=1); p2 = ok_rows(q, engine=e, test="prefix", run=2)
            t1 = p1[-1]["ttft_s"] if p1 else None; t2 = p2[-1]["ttft_s"] if p2 else None
            det = [r for r in rows if r.get("phase") == "quick" and r.get("engine") == e and r.get("test") == "determinism" and r.get("status") == "ok"]
            texts = [r.get("text") for r in det]
            dstr = "—" if not texts else ("yes" if len(set(texts)) == 1 else f"no ({len(set(texts))} variants)")
            conc = {n: (ok_rows(q, engine=e, test="concurrency", n=n) or [{}])[-1].get("total_tps") for n in (1, 2, 3)}
            if not any([t1, t2, texts, any(conc.values())]):
                continue
            summary[e] = {"t2": t2, "speedup": (t1 / t2 if t1 and t2 else None), "x1": conc[1], "x3": conc[3], "texts": texts}
            L.append(f"| {e} | {fmt(t1)} | {fmt(t2)} | {fmt(t1 / t2 if t1 and t2 else None)}x | {dstr} | "
                     f"{fmt(conc[1], 1)} | {fmt(conc[2], 1)} | {fmt(conc[3], 1)} |")
        if "ollama" in summary and "magnitude" in summary:
            o, m = summary["ollama"], summary["magnitude"]
            same = o["texts"] and m["texts"] and o["texts"][0] == m["texts"][0]
            L.append(f"\nMagnitude vs Ollama output at temperature 0: **{'identical' if same else 'different'}**"
                     + (" (expected: even with the same GGUF, the engines use different kernels and sampling code, so only"
                        " each engine's own runs should match; check output quality in Phase 4)" if not same else ""))
            wins = []
            def gain(a, bb, invert=False):
                if not a or not bb: return None
                return (bb / a - 1) if invert else (a / bb - 1)
            g_dec = gain(m["x1"], o["x1"]); g_pre = gain(m["t2"], o["t2"], invert=True); g_con = gain(m["x3"], o["x3"])
            for name, g in (("single-request speed", g_dec), ("prefix-cache TTFT", g_pre), ("3-request throughput", g_con)):
                if g is not None:
                    wins.append(f"{name}: {g * 100:+.0f}%")
            go = any(g is not None and g >= 0.15 for g in (g_dec, g_pre, g_con))
            L.append(f"\n**{'GO' if go else 'NO-GO'}** — Magnitude vs Ollama: " + ", ".join(wins)
                     + ". (GO = ≥15% better on at least one.)\n")

    # ---- ladder
    lad = [r for r in rows if r.get("phase") == "ladder"]
    if lad:
        th = cfg["thresholds"]
        L.append(f"## Phase 3 — model ladder (usable = TTFT ≤ {th['ttft_s']} s and decode ≥ {th['decode_tps']} tok/s at {cfg['ladder']['contexts'][0]} ctx)\n")
        L.append("_Each cell: TTFT for a fresh prompt (cold) / TTFT when the same prompt was already processed "
                 "(cached) / decode tok/s. Runs repeat the same prompt, so only the first successful run per "
                 "context pays the full prefill. **Usable, fresh** judges the cold TTFT (a new question); "
                 "**usable, follow-up** judges the cached TTFT (a later turn in the same conversation). "
                 "Phase 4 picked its models with the follow-up verdict._\n")
        ctxs = cfg["ladder"]["contexts"]
        hdr = ("| GPU | Model | Engine | " + " | ".join(f"cold / cached TTFT, decode @{c}" for c in ctxs)
               + " | Peak VRAM/GTT (MiB) | Peak swap (MiB) | Max CPU/GPU °C | Usable, fresh | Usable, follow-up |")
        L.append(hdr); L.append("|" + "---|" * (len(ctxs) + 8))
        for tag in sorted({r.get("gpu") for r in lad}):
            for m in cfg["ladder"]["models"]:
                for e in ("ollama", "magnitude"):
                    rs = [r for r in lad if r.get("gpu") == tag and r.get("engine") == e and r.get("label") == m["label"]]
                    if not rs:
                        continue
                    okr = [r for r in rs if r.get("status") == "ok" and r.get("drafter") == "auto"]
                    if not okr:
                        L.append(f"| {tag} | {m['label']} | {e} | " + " | ".join("—" for _ in ctxs) + f" | — | — | — | ❌ {rs[-1]['status'][:60]} | ❌ |")
                        continue
                    cells, fresh_ok = [], False
                    for c in ctxs:
                        allc = [r for r in rs if r.get("target_ctx") == c and r.get("drafter") == "auto"]
                        cr = [r for r in okr if r.get("target_ctx") == c]
                        nfail = sum(1 for r in allc if r.get("status") != "ok")
                        if not cr:
                            cells.append(f"failed ({nfail}/{len(allc)})" if allc else "—")
                            continue
                        tt = [r["ttft_s"] for r in cr if r.get("ttft_s") is not None]
                        cold, warm = (max(tt), min(tt)) if tt else (None, None)
                        dec = med([r.get("decode_tps") for r in cr])
                        pt = med([r.get("prompt_tokens") for r in cr])
                        cells.append(f"{fmt(cold)} / {fmt(warm)} s, {fmt(dec, 1)}"
                                     + (f" ({pt:.0f} tok)" if pt else "")
                                     + (f", {nfail}/{len(allc)} failed" if nfail else ""))
                        if c == ctxs[0]:
                            fresh_ok = cold is not None and dec is not None and cold <= th["ttft_s"] and dec >= th["decode_tps"]
                    u = usable(rows, tag, e, m["label"], ctxs[0], th)
                    L.append(f"| {tag} | {m['label']} | {e} | " + " | ".join(cells) +
                             f" | {fmt(maxv(okr, 'peak_vram_mib'), 0)}/{fmt(maxv(okr, 'peak_gtt_mib'), 0)} | "
                             f"{fmt(maxv(okr, 'peak_swap_mib'), 0)} | "
                             f"{fmt(maxv(okr, 'peak_cpu_c'), 0)}/{fmt(maxv(okr, 'peak_gpu_c'), 0)} | "
                             f"{'✅' if fresh_ok else '❌'} | {'✅' if u else '❌'} |")
        dr = [r for r in lad if r.get("drafter") == "none" and r.get("status") == "ok"]
        if dr:
            L.append("\n**Drafter (speculative decoding) on vs off, Magnitude:**\n")
            L.append("| GPU | Model | Decode with drafter | Decode without | Gain |\n|---|---|---|---|---|")
            for tag in sorted({r.get("gpu") for r in dr}):
                for lbl in sorted({r["label"] for r in dr if r.get("gpu") == tag}):
                    on = med([r.get("decode_tps") for r in ok_rows(lad, gpu=tag, engine="magnitude", label=lbl, drafter="auto", target_ctx=ctxs[0])])
                    off = med([r.get("decode_tps") for r in ok_rows(lad, gpu=tag, engine="magnitude", label=lbl, drafter="none")])
                    L.append(f"| {tag} | {lbl} | {fmt(on, 1)} | {fmt(off, 1)} | {pct(on, off)} |")
        pulls = {k: v for k, v in meta.items() if k.startswith("pull_")}
        if pulls:
            L.append("\n**Download + tuning time:** " + "; ".join(f"`{k[5:]}` {v['seconds']} s" for k, v in pulls.items()))
        L.append("")

    # ---- quality
    qa = [r for r in rows if r.get("phase") == "quality" and r.get("task")]
    if qa:
        L.append("## Phase 4 — quality (coding tasks, hidden tests)\n")
        L.append(f"Basic set: {len(QUALITY_TASKS)} short functions. Hard set: {len(QUALITY_TASKS_HARD)} tasks with more edge cases (`--tasks hard`). One attempt per task, so a one-task difference is within noise.\n")
        L.append("| Model | Engine | Basic | Hard | Failed tasks |\n|---|---|---|---|---|")
        for m in cfg["ladder"]["models"]:
            for e in ("ollama", "magnitude"):
                rs = [r for r in qa if r.get("label") == m["label"] and r.get("engine") == e]
                if not rs:
                    continue
                def score(tset):
                    sub = [r for r in rs if r.get("set", "basic") == tset]
                    return f"**{sum(1 for r in sub if r.get('passed'))}/{len(sub)}**" if sub else "—"
                fails = ", ".join(f"{r['task']} ({(r.get('error') or '')[:40]})" for r in rs if not r.get("passed"))
                L.append(f"| {m['label']} | {e} | {score('basic')} | {score('hard')} | {fails or '—'} |")
        L.append("")

    # ---- soak
    so = [r for r in rows if r.get("phase") == "soak"]
    if so:
        L.append("## Phase 5 — real conditions\n")
        L.append("| Model | Engine | Cold start TTFT (s) | Idle CPU % | Idle RSS (MB) | Soak runs | Decode first→last 10% | RSS start→end (MB) | Max CPU/GPU °C | Errors | Docker restarts / OOM | Outbound conns |")
        L.append("|---|---|---|---|---|---|---|---|---|---|---|---|")
        for lbl in sorted({r["label"] for r in so}):
            for e in ("ollama", "magnitude"):
                rs = [r for r in so if r.get("label") == lbl and r.get("engine") == e]
                if not rs:
                    continue
                cold = [r for r in rs if r.get("test") == "coldstart" and r.get("status") == "ok"]
                idle = [r for r in rs if r.get("test") == "idle"]
                loop = [r for r in rs if r.get("test") == "loop"]
                okl = [r for r in loop if r.get("status") == "ok"]
                rss = [r for r in rs if r.get("test") == "rss"]
                health = [r for r in rs if r.get("test") == "health"]
                out = [r for r in rs if r.get("test") == "outbound"]
                n10 = max(1, len(okl) // 10)
                dec = f"{fmt(med([r.get('decode_tps') for r in okl[:n10]]), 1)} → {fmt(med([r.get('decode_tps') for r in okl[-n10:]]), 1)}" if okl else "—"
                rr = f"{rss[0]['rss_mb']:.0f} → {rss[-1]['rss_mb']:.0f}" if rss else "—"
                h = health[-1] if health else {}
                hstr = ("not checked" if h and not h.get("docker_checked") else
                        (f"{len(h.get('docker_changes', []))} restarts, {len(h.get('kernel_ooms', []))} OOM" if h else "—"))
                L.append(f"| {lbl} | {e} | {fmt(cold[-1]['ttft_s'] if cold else None)} | "
                         f"{fmt(idle[-1]['idle_cpu_pct'] if idle else None)} | {fmt(idle[-1]['idle_rss_mb'] if idle else None, 0)} | "
                         f"{len(loop)} | {dec} | {rr} | "
                         f"{fmt(maxv(okl, 'peak_cpu_c'), 0)}/{fmt(maxv(okl, 'peak_gpu_c'), 0)} | "
                         f"{len(loop) - len(okl)} | {hstr} | {len(out[-1]['connections']) if out else '—'} |")
        details = [r for r in so if r.get("test") in ("health", "outbound") and (r.get("docker_changes") or r.get("kernel_ooms") or r.get("connections"))]
        if details:
            L.append("\n<details><summary>Restarts, OOM lines and outbound connections</summary>\n\n```")
            for r in details:
                for k in ("docker_changes", "kernel_ooms", "connections"):
                    for line in r.get(k) or []:
                        L.append(f"[{r['engine']}] {k}: {line}")
            L.append("```\n</details>")
        L.append("")


    # ---- agent
    ag = [r for r in rows if r.get("phase") == "agent" and r.get("task")]
    if ag:
        L.append("## Phase 6 — coding agent (OpenCode)\n")
        L.append(f"_OpenCode: {meta.get('opencode_version', '?')}. Each attempt starts from a fresh copy of the task repo; "
                 "pass = the task's tests pass afterwards and the test file is untouched. Step TTFT comes from a local proxy "
                 "between OpenCode and the engine, so it's measured the same way for both._\n")
        L.append("| Model | Engine | Task | Passed | Median time (s) | Median steps | Step-1 TTFT (s) | Later-step TTFT (s) | Failures |")
        L.append("|---|---|---|---|---|---|---|---|---|")
        for lbl in sorted({r["label"] for r in ag}):
            for e in ("ollama", "magnitude"):
                for t in AGENT_TASKS:
                    rs = [r for r in ag if r["label"] == lbl and r["engine"] == e and r["task"] == t]
                    if not rs:
                        continue
                    p = sum(1 for r in rs if r.get("passed"))
                    s1 = med([(r.get("step_ttft") or [None])[0] for r in rs])
                    sl = med([x for r in rs for x in (r.get("step_ttft") or [])[1:]])
                    fails = "; ".join(sorted({(r.get("error") or "")[:50] for r in rs if not r.get("passed")})) or "—"
                    L.append(f"| {lbl} | {e} | {t} | **{p}/{len(rs)}** | {fmt(med([r.get('wall_s') for r in rs]), 0)} | "
                             f"{fmt(med([r.get('steps') for r in rs]), 0)} | {fmt(s1)} | {fmt(sl)} | {fails} |")
        L.append("\n**Totals:**\n")
        for lbl in sorted({r["label"] for r in ag}):
            for e in ("ollama", "magnitude"):
                rs = [r for r in ag if r["label"] == lbl and r["engine"] == e]
                if rs:
                    L.append(f"- {lbl} on **{e}**: {sum(1 for r in rs if r.get('passed'))}/{len(rs)} passed, "
                             f"median {fmt(med([r.get('wall_s') for r in rs]), 0)} s per attempt, "
                             f"median step TTFT {fmt(med([x for r in rs for x in (r.get('step_ttft') or [])]))} s")
        L.append("\n_Later-step TTFT much lower than step-1 TTFT means the engine is reusing the cached prompt prefix between agent steps. Logs: `agent-logs/`._\n")

    # ---- verdict
    if lad:
        L.append("## Verdict\n")
        L.append("_Only models that pass the usability check (decode and TTFT thresholds at the first ladder context) "
                 "are considered here; a model that scores higher but fails that check doesn't appear._\n")
        th, ctx0 = cfg["thresholds"], cfg["ladder"]["contexts"][0]
        winners = {}
        for e in ("ollama", "magnitude"):
            best = None
            for m in cfg["ladder"]["models"]:
                if not usable(rows, cfg["gpu"]["card"], e, m["label"], ctx0, th):
                    continue
                rs = [r for r in qa if r.get("label") == m["label"] and r.get("engine") == e]
                score = sum(1 for r in rs if r.get("passed")) if rs else None
                cand = (score if score is not None else -1, m["label"], len(rs))
                if best is None or cand[0] >= best[0]:
                    best = cand
            winners[e] = best
            if best:
                L.append(f"- **{e}:** {best[1]}" + (f" — {best[0]}/{best[2]} quality tasks" if best[0] >= 0 else " (no quality results yet; largest usable model)"))
            else:
                L.append(f"- **{e}:** no usable model")
        o, m = winners.get("ollama"), winners.get("magnitude")
        if o and m:
            better = m[0] > o[0] or (m[0] == o[0] and m[1] != o[1] and
                     [x["label"] for x in cfg["ladder"]["models"]].index(m[1]) > [x["label"] for x in cfg["ladder"]["models"]].index(o[1]))
            L.append(f"\n**{'Yes' if better else 'No'}** — Magnitude {'enabled a better model than tuned Ollama on this machine' if better else 'did not enable a better model than tuned Ollama on this machine'}.")
        L.append("")

    # ---- per-run detail
    L.append("<details><summary>All runs (from results.jsonl)</summary>\n")
    L.append("| Key | Status | TTFT | Decode | Server | Tokens | Prompt tok | Layers | VRAM | GTT | CPU °C | GPU °C |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for r in rows:
        if "ttft_s" in r or (r.get("status", "ok") != "ok" and "task" not in r):
            L.append(f"| {r['key']} | {r.get('status', '')[:50]} | {fmt(r.get('ttft_s'))} | {fmt(r.get('decode_tps'), 1)} | "
                     f"{fmt(r.get('server_eval_tps'), 1)} | {r.get('completion_tokens', '—')} | {r.get('prompt_tokens') or '—'} | "
                     f"{r.get('layers') or '—'} | {fmt(r.get('peak_vram_mib'), 0)} | {fmt(r.get('peak_gtt_mib'), 0)} | "
                     f"{fmt(r.get('peak_cpu_c'), 0)} | {fmt(r.get('peak_gpu_c'), 0)} |")
    L.append("\n</details>\n")
    vs = meta.get("versions_report") or versions()
    L.append(f"_Versions at report time: Ollama `{vs['ollama']}`, Magnitude `{vs['magnitude']}`, kernel `{vs['kernel']}`, `{vs['mesa']}`._")
    path = os.path.join(store.out, "report.md")
    with open(path, "w") as f:
        f.write("\n".join(L) + "\n")
    return path

# =============================================================== standard profile, submit, leaderboard
# A short, fixed profile so results from different machines can be compared. Bump "version"
# whenever models, contexts, runs or tasks change; the leaderboard only compares equal versions.
STANDARD_PROFILE = {
    "version": 1,
    "contexts": [1536, 8192],
    "runs": 2,  # run 1 is a fresh prompt, run 2 the same prompt again (cached)
    "idle_minutes": 2,
    "models": [
        {"label": "Qwen3.5 4B", "tier": "small", "size_gb": 1.95,
         "ollama_tag": "hf.co/unsloth/Qwen3.5-4B-GGUF:UD-IQ3_XXS",
         "magnitude_id": "hf:unsloth/Qwen3.5-4B-GGUF/Qwen3.5-4B-UD-IQ3_XXS.gguf"},
    ],
    "big": [
        {"label": "Qwen3.6 35B-A3B", "tier": "big", "size_gb": 12.4,
         "ollama_tag": "hf.co/unsloth/Qwen3.6-35B-A3B-GGUF:UD-IQ2_M",
         "magnitude_id": "hf:unsloth/Qwen3.6-35B-A3B-GGUF/Qwen3.6-35B-A3B-UD-IQ2_M.gguf"},
    ],
}
SUBMISSION_SCHEMA = 1
SAFE_TEXT = r"[\w .,:()+/-]{1,120}"

def clean_text(v):
    """Make a collected name fit SAFE_TEXT: 'Intel(R) Core(TM) i7 CPU @ 2.20GHz', '[Navi 48]', 'Pop!_OS'."""
    if not isinstance(v, str):
        return v
    return re.sub(r"\s+", " ", re.sub(r"[^\w .,:()+/-]", " ", v)).strip()[:120] or None

def clean_version(v):
    """The version number from an engine's --version output, which may include warnings on other lines."""
    if not isinstance(v, str):
        return v
    m = re.findall(r"\d+(?:\.\d+)+(?:[-+][\w.]+)?", v)
    return m[-1] if m else clean_text(v)
LAPTOP_CHASSIS = {"8", "9", "10", "14", "31", "32"}  # SMBIOS chassis types for portables

def hardware_info(card):
    """What the GPU, CPU and system are, without anything that identifies the person or machine."""
    hw = {"cpu": sh("grep -m1 'model name' /proc/cpuinfo | cut -d: -f2").strip() or platform.processor(),
          "ram_gb": round((meminfo().get("MemTotal", 0)) / 2**20, 1),
          "os": sh("grep PRETTY_NAME /etc/os-release | cut -d= -f2 | tr -d '\"'") or platform.system(),
          "kernel": platform.release(), "gpu": None, "gpu_pci_id": None, "vram_mb": None, "power_cap_w": None,
          "gpu_driver": None, "form_factor": None}
    chassis = sh("cat /sys/class/dmi/id/chassis_type 2>/dev/null")
    if chassis.isdigit():
        hw["form_factor"] = "laptop" if chassis in LAPTOP_CHASSIS else "desktop"
    if card:
        pci = os.path.basename(os.path.realpath(card))
        dev_id = sh(f"cat {card}/device 2>/dev/null").replace("0x", "")
        hw["gpu_pci_id"] = f"1002:{dev_id}" if dev_id else None
        # Vulkan's name is the most specific; the PCI database often lists a whole chip family.
        if have("vulkaninfo") and dev_id:
            for block in sh("vulkaninfo --summary 2>/dev/null", timeout=60).split("GPU")[1:]:
                if re.search(rf"deviceID\s*=\s*0x0*{dev_id}\b", block, re.I):
                    m = re.search(r"deviceName\s*=\s*(.+)", block)
                    hw["gpu"] = m.group(1).strip() if m else None
        if not hw["gpu"]:
            name = sh(f"lspci -s {pci} 2>/dev/null | cut -d: -f3-").strip() if have("lspci") else ""
            name = re.sub(r"^\s*Advanced Micro Devices, Inc\. \[AMD/ATI\]\s*", "", name)
            hw["gpu"] = re.sub(r"\s*\(rev \w+\)$", "", name) or pci
        vram = read_int(f"{card}/mem_info_vram_total")
        hw["vram_mb"] = round(vram / 2**20) if vram else None
        caps = glob.glob(f"{card}/hwmon/hwmon*/power1_cap")
        cap = read_int(caps[0]) if caps else None
        hw["power_cap_w"] = round(cap / 1e6) if cap else None
        hw["gpu_driver"] = sh("rpm -q mesa-vulkan-drivers 2>/dev/null | head -1") if have("rpm") else None
    elif have("nvidia-smi"):
        out = sh("nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader,nounits | head -1")
        parts = [p.strip() for p in out.split(",")]
        if len(parts) == 3:
            hw["gpu"], hw["gpu_driver"] = parts[0], "nvidia " + parts[2]
            hw["vram_mb"] = int(float(parts[1])) if parts[1].replace(".", "").isdigit() else None
    if not hw["gpu"] and have("lspci"):
        hw["gpu"] = sh("lspci | grep -iE 'vga|3d controller' | head -1 | cut -d: -f3-").strip() or None
    return hw

def phase_standard(cfg, args, store, ctxobj):
    prof = STANDARD_PROFILE
    c = copy.deepcopy(cfg)
    c["ladder"]["contexts"] = prof["contexts"]
    c["ladder"]["models"] = prof["models"] + (prof["big"] if args.big else [])
    c["ladder"]["ollama_options"] = {}
    store.meta("standard", {"profile": prof["version"], "big": bool(args.big),
                            "started": datetime.datetime.now().isoformat(timespec="seconds"),
                            "hardware": hardware_info(ctxobj["card"]), "versions": versions(),
                            "engines": [e for e, skip in (("ollama", args.skip_ollama), ("magnitude", args.skip_magnitude)) if not skip]})
    a = copy.copy(args)
    a.ladder_runs, a.no_stop, a.no_drafter_round, a.all_models, a.tasks = prof["runs"], True, True, True, "all"
    print(f"== Standard profile v{prof['version']}: models {[m['label'] for m in c['ladder']['models']]}, "
          f"contexts {prof['contexts']} ==")
    phase_ladder(c, a, store, ctxobj)
    phase_quality(c, a, store, ctxobj)
    for m in prof["models"]:  # cold start and idle cost, small model only (the big one is covered by the ladder)
        a.model, a.duration, a.idle_minutes = m["label"], 0, prof["idle_minutes"]
        phase_soak(c, a, store, ctxobj)
    print("\nDone. Next: python3 bench_engines.py submit   (shows the summary before writing anything)")

def standard_summary(store):
    """Condense a standard run into the submission format: medians and counts only."""
    meta = store.load_meta().get("standard")
    if not meta:
        raise SystemExit(f"No standard run found in {store.out}. Run: python3 bench_engines.py standard")
    rows = store.all()
    prof = STANDARD_PROFILE
    out = []
    models = prof["models"] + (prof["big"] if meta.get("big") else [])
    for m in models:
        for e in ("ollama", "magnitude"):
            lad = [r for r in rows if r.get("phase") == "ladder" and r.get("engine") == e and r.get("label") == m["label"]]
            qa = [r for r in rows if r.get("phase") == "quality" and r.get("engine") == e and r.get("label") == m["label"] and r.get("task")]
            if not lad and not qa:
                continue
            ent = {"engine": e, "model": m["label"], "tier": m["tier"], "contexts": {}}
            for ctx in prof["contexts"]:
                at = [r for r in lad if r.get("target_ctx") == ctx]
                ok = sorted((r for r in at if r.get("status") == "ok"), key=lambda r: r.get("run", 1))
                # The first run that succeeds read the prompt from scratch (a failed run caches nothing);
                # later successful runs reuse the prompt cache.
                fresh = [ok[0]["ttft_s"]] if ok and ok[0].get("ttft_s") is not None else []
                cached = [r["ttft_s"] for r in ok[1:] if r.get("ttft_s") is not None]
                dec = [r["decode_tps"] for r in ok if r.get("decode_tps")]
                rnd = lambda x, nd: None if x is None else round(x, nd)
                ent["contexts"][str(ctx)] = {"runs": len(at), "failed": len(at) - len(ok),
                                             "decode_tps": rnd(med(dec), 2), "ttft_fresh_s": rnd(med(fresh), 2),
                                             "ttft_cached_s": rnd(med(cached), 2)}
            load_fail = [r for r in lad if r.get("key", "").endswith("|load")]
            if load_fail:
                ent["load_error"] = load_fail[-1].get("status", "")[:200]
            for tset, tasks in QUALITY_SETS.items():
                sub = [r for r in qa if r.get("set", "basic") == tset]
                ent[f"quality_{tset}"] = {"passed": sum(1 for r in sub if r.get("passed")), "total": len(sub)}
            so = [r for r in rows if r.get("phase") == "soak" and r.get("engine") == e and r.get("label") == m["label"]]
            cold = [r for r in so if r.get("test") == "coldstart" and r.get("status") == "ok"]
            idle = [r for r in so if r.get("test") == "idle"]
            ent["cold_start_s"] = round(cold[-1]["ttft_s"], 2) if cold and cold[-1].get("ttft_s") is not None else None
            ent["idle_cpu_pct"] = idle[-1].get("idle_cpu_pct") if idle else None
            ent["reasoning_rows"] = sum(1 for r in lad if (r.get("reasoning_chunks") or 0) > 0)
            out.append(ent)
    vs = meta.get("versions", {})
    hw = {k: clean_text(v) for k, v in meta["hardware"].items()}
    return {"schema": SUBMISSION_SCHEMA, "profile": meta["profile"],
            "date": meta["started"][:10], "hardware": hw,
            "software": {"ollama": clean_version(vs.get("ollama")), "magnitude": clean_version(vs.get("magnitude")),
                         "kernel": clean_text(vs.get("kernel"))},
            "results": out}

def privacy_problems(text):
    """Anything in a submission that could identify the person or machine."""
    import getpass, socket
    found = []
    # On CI the username and hostname are the runner's, not the submitter's: skip those two checks there.
    local = [] if os.environ.get("GITHUB_ACTIONS") else [("username", getpass.getuser()), ("hostname", socket.gethostname().split(".")[0])]
    for label, needle in local:
        if needle and len(needle) > 2 and re.search(re.escape(needle), text, re.I):
            found.append(f"{label} '{needle}'")
    if re.search(r"/home/|/Users/|[A-Za-z]:\\\\Users", text):
        found.append("a home-directory path")
    octet = r"(?:25[0-5]|2[0-4]\d|1?\d?\d)"
    if re.search(rf"(?<![\w.-]){octet}(?:\.{octet}){{3}}(?![\w.-])", text):
        found.append("an IP address")
    if re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", text):
        found.append("an email address")
    return found

def phase_submit(args, store):
    s = standard_summary(store)
    if args.gpu_name:
        s["hardware"]["gpu"] = clean_text(args.gpu_name)[:80]
    if args.note:
        s["note"] = args.note[:500]
    text = json.dumps(s, indent=2)
    problems = privacy_problems(text)
    errors = validate_submission(s)
    print(text)
    if problems:
        raise SystemExit(f"\nNot written: the summary contains {', '.join(problems)}. Remove it (e.g. with --note) and retry.")
    if errors:
        raise SystemExit("\nNot written, the summary failed validation:\n  " + "\n  ".join(errors))
    gpu = re.sub(r"[^a-z0-9]+", "-", (s["hardware"].get("gpu") or "unknown-gpu").lower()).strip("-")[:60]
    os.makedirs(args.submissions, exist_ok=True)
    path = os.path.join(args.submissions, f"{gpu}-{s['date']}.json")
    n = 2
    while os.path.exists(path):
        path = os.path.join(args.submissions, f"{gpu}-{s['date']}-{n}.json"); n += 1
    with open(path, "w") as f:
        f.write(text + "\n")
    print(f"\nWrote {path}. Check it, then open a pull request that adds this one file.")

def validate_submission(s):
    """Schema and plausibility checks. Returns a list of problems (empty = valid)."""
    err = []
    def need(cond, msg):
        if not cond:
            err.append(msg)
        return cond
    def num(v):
        return v is None or (isinstance(v, (int, float)) and not isinstance(v, bool))
    if not need(isinstance(s, dict), "the file must contain a JSON object"):
        return err
    need(s.get("schema") == SUBMISSION_SCHEMA, f"schema must be {SUBMISSION_SCHEMA}")
    need(s.get("profile") == STANDARD_PROFILE["version"], f"profile must be {STANDARD_PROFILE['version']} (rerun `standard` with the current version)")
    need(re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(s.get("date", ""))) is not None, "date must be YYYY-MM-DD")
    hw = s.get("hardware")
    if not need(isinstance(hw, dict) and hw.get("gpu"), "hardware.gpu is missing"):
        hw = {}
    for k in ("vram_mb", "ram_gb", "power_cap_w"):
        v = hw.get(k)
        need(num(v) and (v is None or 0 < v < 10**6), f"hardware.{k} is implausible: {v!r}")
    # Fields shown in LEADERBOARD.md: plain names only, no Markdown or HTML. `submit` cleans them.
    sw = s.get("software")
    if not need(sw is None or isinstance(sw, dict), "software must be an object"):
        sw = {}
    shown = [("hardware.gpu", hw.get("gpu")), ("hardware.form_factor", hw.get("form_factor"))]
    shown += [(f"software.{k}", v) for k, v in (sw or {}).items()]
    for where, v in shown:
        need(v is None or (isinstance(v, str) and re.fullmatch(SAFE_TEXT, v)),
             f"{where} may only contain letters, digits, spaces and . , : ( ) + / _ - (max 120 characters): {v!r}")
    # The rest isn't shown, only stored: text of a sane length is enough.
    for k in ("cpu", "os", "kernel", "gpu_pci_id", "gpu_driver"):
        v = hw.get(k)
        need(v is None or (isinstance(v, str) and len(v) <= 200), f"hardware.{k} must be text of at most 200 characters")
    need(s.get("note") is None or (isinstance(s.get("note"), str) and len(s["note"]) <= 500 and not re.search(r"[|<>\[\]`]", s["note"])),
         "note must be text of at most 500 characters without | < > [ ] or `")
    res = s.get("results")
    if not need(isinstance(res, list) and res, "results is empty"):
        res = []
    known = {m["label"] for m in STANDARD_PROFILE["models"] + STANDARD_PROFILE["big"]}
    for i, r in enumerate(res):
        where = f"results[{i}]"
        if not need(isinstance(r, dict), f"{where} must be an object"):
            continue
        n_before, cs = len(err), r.get("contexts") or {}
        need(isinstance(cs, dict) and all(isinstance(c, dict) for c in cs.values()), f"{where}.contexts must map contexts to objects")
        for k in ("cold_start_s", "idle_cpu_pct"):
            need(num(r.get(k)), f"{where}.{k} must be a number")
        for tset in QUALITY_SETS:
            q = r.get(f"quality_{tset}") or {}
            need(isinstance(q, dict) and all(isinstance(q.get(k, 0), int) for k in ("passed", "total")),
                 f"{where}.quality_{tset} must hold whole numbers")
        if len(err) > n_before:
            continue
        need(r.get("engine") in ("ollama", "magnitude"), f"{where}.engine must be ollama or magnitude")
        need(r.get("model") in known, f"{where}.model is not part of the profile: {r.get('model')}")
        for ctx, c in cs.items():
            d, tf, tc = c.get("decode_tps"), c.get("ttft_fresh_s"), c.get("ttft_cached_s")
            if not need(all(num(x) for x in (d, tf, tc)) and all(isinstance(c.get(k) or 0, int) for k in ("runs", "failed")),
                        f"{where} @{ctx}: values must be numbers"):
                continue
            need(d is None or 0 < d < 1000, f"{where} @{ctx}: decode_tps {d} is implausible")
            need(tf is None or 0 <= tf < 7200, f"{where} @{ctx}: ttft_fresh_s {tf} is implausible")
            need(tc is None or 0 <= tc < 7200, f"{where} @{ctx}: ttft_cached_s {tc} is implausible")
            need(0 <= (c.get("failed") or 0) <= (c.get("runs") or 0), f"{where} @{ctx}: failed > runs")
        for tset, tasks in QUALITY_SETS.items():
            q = r.get(f"quality_{tset}") or {}
            need(0 <= q.get("passed", 0) <= q.get("total", 0) <= len(tasks), f"{where}.quality_{tset} is inconsistent: {q}")
    return err

def phase_leaderboard(args):
    files = sorted(glob.glob(os.path.join(args.submissions, "*.json")))
    good, bad = [], []
    for p in files:
        try:
            with open(p) as fh:
                s = json.load(fh)
        except (OSError, json.JSONDecodeError) as e:
            bad.append((p, [f"not valid JSON: {e}"])); continue
        try:
            problems = validate_submission(s) + [f"contains {x}" for x in privacy_problems(json.dumps(s))]
        except Exception as e:  # a shape the checks didn't anticipate: reject, don't crash the rebuild
            problems = [f"could not be checked ({type(e).__name__}: {e})"]
        (bad if problems else good).append((p, problems if problems else s))
    L = ["# Leaderboard", "",
         f"Standard profile v{STANDARD_PROFILE['version']}: {', '.join(m['label'] for m in STANDARD_PROFILE['models'])} "
         f"(and optionally {', '.join(m['label'] for m in STANDARD_PROFILE['big'])}), contexts "
         f"{' / '.join(str(c) for c in STANDARD_PROFILE['contexts'])} tokens, thinking off, temperature 0. "
         "Generated by `python3 bench_engines.py leaderboard`; don't edit by hand.", "",
         "Fresh = time to first token for a new prompt; it's what you wait for when you paste something in.", "",
         "| GPU | VRAM | Form | Cap | Engine | Model | Decode 1.5k / 8k (tok/s) | Fresh 1.5k / 8k (s) | Failed runs | Coding basic / hard | Versions | File |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    def f(x, nd=1):
        return "—" if x is None else f"{x:.{nd}f}"
    def cell(x):
        return str(x).replace("|", "\\|").replace("<", "&lt;")
    lines = []
    for p, s in good:
        hw, sw = s["hardware"], s.get("software", {})
        for r in s["results"]:
            cs = r.get("contexts", {})
            c1, c8 = cs.get("1536", {}), cs.get("8192", {})
            qb, qh = r.get("quality_basic", {}), r.get("quality_hard", {})
            ver = re.sub(r"^.*?version is\s*", "", str(sw.get(r["engine"]) or "?"))
            fails = sum((c.get("failed") or 0) for c in cs.values())
            lines.append((-(c1.get("decode_tps") or 0),
                          f"| {cell(hw.get('gpu'))} | {f((hw.get('vram_mb') or 0) / 1024, 0) + ' GB' if hw.get('vram_mb') else '—'} | "
                          f"{cell(hw.get('form_factor') or '—')} | {str(hw['power_cap_w']) + ' W' if hw.get('power_cap_w') else '—'} | "
                          f"{r['engine']} | {r['model']} | {f(c1.get('decode_tps'))} / {f(c8.get('decode_tps'))} | "
                          f"{f(c1.get('ttft_fresh_s'), 0)} / {f(c8.get('ttft_fresh_s'), 0)} | {fails} | "
                          f"{qb.get('passed', 0)}/{qb.get('total', 0)}, {qh.get('passed', 0)}/{qh.get('total', 0)} | "
                          f"{cell(ver[:40])} | [{os.path.basename(p)}]({os.path.relpath(p, os.path.dirname(os.path.abspath(args.leaderboard_out)))}) |"))
    L += [x for _, x in sorted(lines)] or ["| _no submissions yet_ |||||||||||| "]
    if bad:
        L += ["", "## Rejected", ""] + [f"- `{os.path.basename(p)}`: {'; '.join(e)}" for p, e in bad]
    with open(args.leaderboard_out, "w") as fh:
        fh.write("\n".join(L) + "\n")
    print(f"{len(good)} valid, {len(bad)} rejected -> {args.leaderboard_out}")
    for p, e in bad:
        print(f"  rejected {p}: {'; '.join(e)}")
    if bad and args.strict:
        raise SystemExit(1)

# =============================================================== main
def load_config(path):
    if not os.path.exists(path):
        raise SystemExit(f"{path} not found. Run: python3 {sys.argv[0]} init")
    with open(path) as f:
        return json.load(f)

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["init", "setup", "baseline", "quick", "ladder", "quality", "soak", "agent", "report",
                                        "standard", "submit", "leaderboard"])
    ap.add_argument("--config", default=CONFIG_FILE)
    ap.add_argument("--out", help="results folder (default: out_dir in config)")
    ap.add_argument("--resume", action="store_true", help="skip cases already in results.jsonl")
    ap.add_argument("--pull", action="store_true", help="allow downloading models (timed as tuning time)")
    ap.add_argument("--skip-ollama", action="store_true")
    ap.add_argument("--skip-magnitude", action="store_true")
    ap.add_argument("--timeout", type=int, default=900, help="seconds per request")
    ap.add_argument("--fit-target", type=int, help="baseline: Ollama was restarted with LLAMA_ARG_FIT_TARGET=N")
    ap.add_argument("--gpu", choices=["dgpu", "igpu"], help="ladder: override gpu.card (pin both engines to that GPU yourself)")
    ap.add_argument("--ladder-runs", type=int, default=3)
    ap.add_argument("--no-stop", action="store_true", help="ladder: keep going after a model fails the gate")
    ap.add_argument("--no-drafter-round", action="store_true")
    ap.add_argument("--all-models", action="store_true", help="quality: test every model, not just usable ones")
    ap.add_argument("--tasks", choices=["basic", "hard", "all"], default="basic", help="quality: task set (basic = the original 10, hard = 6 harder ones)")
    ap.add_argument("--model", help="soak: ladder model label")
    ap.add_argument("--duration", type=float, default=60, help="soak minutes (0 = skip loop)")
    ap.add_argument("--idle-minutes", type=float, default=5)
    ap.add_argument("--self-check", action="store_true", help="agent: verify the scratch tasks fail before / pass after a reference fix (no engines needed)")
    ap.add_argument("--force", action="store_true", help="agent: run even without a Phase 2 GO")
    ap.add_argument("--task", choices=list(AGENT_TASKS), help="agent: run only this task")
    ap.add_argument("--attempts", type=int, help="agent: attempts per task (default from config)")
    ap.add_argument("--agent-timeout", type=float, help="agent: minutes per attempt (default from config)")
    ap.add_argument("--ttft", type=float, help="override usable TTFT threshold (s)")
    ap.add_argument("--decode", type=float, help="override usable decode threshold (tok/s)")
    ap.add_argument("--big", action="store_true", help="standard: also run the 35B MoE model (needs ~11 GB of free RAM)")
    ap.add_argument("--gpu-name", help="submit: the GPU's name as you'd write it, e.g. 'Radeon RX 560X (laptop)'")
    ap.add_argument("--note", help="submit: a short free-text note to include (e.g. 'Docker stopped', 'stock power limit')")
    ap.add_argument("--submissions", default="submissions", help="submit/leaderboard: folder with submission files")
    ap.add_argument("--leaderboard-out", default="LEADERBOARD.md")
    ap.add_argument("--strict", action="store_true", help="leaderboard: exit 1 if any submission is rejected (for CI)")
    ap.add_argument("--cool-c", type=float); ap.add_argument("--cool-max-s", type=float); ap.add_argument("--abort-c", type=float)
    a = ap.parse_args()

    if a.command == "init":
        if os.path.exists(a.config):
            raise SystemExit(f"{a.config} already exists; edit it or delete it first.")
        with open(a.config, "w") as f:
            json.dump(DEFAULT_CONFIG, f, indent=2)
        print(f"Wrote {a.config}. Fill in REPLACE_ME model IDs (magnitude models search <name>, ollama list).")
        return

    if a.command == "leaderboard":
        phase_leaderboard(a)
        return
    if a.command in ("standard", "submit") and not os.path.exists(a.config):
        cfg = copy.deepcopy(DEFAULT_CONFIG)  # the standard profile brings its own models
    else:
        cfg = load_config(a.config)
    th = dict(cfg["thresholds"])
    for k, v in (("ttft_s", a.ttft), ("decode_tps", a.decode), ("cool_c", a.cool_c), ("cool_max_s", a.cool_max_s), ("abort_c", a.abort_c)):
        if v is not None:
            th[k] = v
    cfg["thresholds"] = th
    if a.gpu:
        cfg["gpu"]["card"] = a.gpu
    if a.command in ("standard", "submit"):
        store = Store(a.out or os.path.join(cfg.get("out_dir", "bench-results"), "standard"), a.resume or a.command == "standard")
    else:
        store = Store(a.out or cfg.get("out_dir", "bench-results"), a.resume)
    card = pick_card(cfg["gpu"]["card"])
    ctxobj = {"th": th, "card": card}
    global COOL_CARD
    COOL_CARD = card

    if a.command == "submit":
        phase_submit(a, store)
        return
    if a.command == "report":
        store.meta("versions_report", versions())
        print(f"Report: {build_report(cfg, store)}")
        return
    if a.command == "agent" and a.self_check:
        phase_agent(cfg, a, store, ctxobj)
        return
    if a.command == "setup":
        phase_setup(cfg, a, store)
        print(f"\nReport: {build_report(cfg, store)}")
        return

    if not card:
        print("note: no amdgpu sysfs card found; GPU memory/temperature columns will be empty")
    ol, mg = OllamaEngine(cfg, 10), MagnitudeEngine(cfg, 10)
    if a.command == "standard":  # use whichever engines are running
        if not a.skip_ollama and not ol.healthy():
            print(f"note: Ollama not reachable at {ol.url}, skipping it"); a.skip_ollama = True
        if not a.skip_magnitude and not mg.healthy():
            print(f"note: Magnitude not reachable at {mg.url}, skipping it"); a.skip_magnitude = True
        if a.skip_ollama and a.skip_magnitude:
            raise SystemExit("Neither engine is reachable. Start Ollama (or Magnitude) first.")
    if not a.skip_ollama and not ol.healthy():
        raise SystemExit(f"Ollama not reachable at {ol.url} (or pass --skip-ollama)")
    if not a.skip_magnitude and not mg.healthy():
        raise SystemExit(f"Magnitude not reachable at {mg.url}/health (start `magnitude serve`, or pass --skip-magnitude)")

    phase_versions(store, a.command, "before")
    try:
        {"baseline": phase_baseline, "quick": phase_quick, "ladder": phase_ladder,
         "quality": phase_quality, "soak": phase_soak, "agent": phase_agent,
         "standard": phase_standard}[a.command](cfg, a, store, ctxobj)
    except KeyboardInterrupt:
        print("\ninterrupted - results so far are saved; rerun with --resume")
    finally:
        phase_versions(store, a.command, "after")
        drift = check_version_drift(store.load_meta(), a.command)
        if drift:
            print("WARNING: versions changed during this phase:", drift)
        store.meta("versions_report", versions())
        print(f"\nReport: {build_report(cfg, store)}")

if __name__ == "__main__":
    main()
