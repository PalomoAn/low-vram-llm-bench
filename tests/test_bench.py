"""Tests for the benchmark harness itself (no GPU or engine needed).

    python3 -m unittest discover -s tests -v
"""
import copy, glob, http.server, importlib.util, json, os, socket, sys, tempfile, threading, time, types, unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("bench_engines", os.path.join(ROOT, "bench_engines.py"))
b = importlib.util.module_from_spec(spec)
spec.loader.exec_module(b)

SUBMISSION = sorted(glob.glob(os.path.join(ROOT, "submissions", "*.json")))[0]


def load_submission():
    with open(SUBMISSION) as f:
        return json.load(f)


# ------------------------------------------------------------------ text cleaning
class CleanText(unittest.TestCase):
    def test_real_hardware_names_become_safe(self):
        for raw, want in [("Intel(R) Core(TM) i7-8750H CPU @ 2.20GHz", "Intel(R) Core(TM) i7-8750H CPU 2.20GHz"),
                          ("Radeon RX 9070 XT [Navi 48]", "Radeon RX 9070 XT Navi 48"),
                          ("Pop!_OS 22.04 LTS", "Pop _OS 22.04 LTS"),
                          ("AMD Ryzen 5 2500U with Radeon Vega Mobile Gfx", "AMD Ryzen 5 2500U with Radeon Vega Mobile Gfx")]:
            got = b.clean_text(raw)
            self.assertEqual(got, want)
            self.assertRegex(got, "^" + b.SAFE_TEXT + "$")

    def test_markdown_is_removed(self):
        self.assertNotIn("|", b.clean_text("X | ![x](https://e.org/p.png)"))
        self.assertNotIn("[", b.clean_text("X | ![x](https://e.org/p.png)"))

    def test_empty_and_non_text(self):
        self.assertIsNone(b.clean_text("@@@"))
        self.assertIsNone(b.clean_text(None))
        self.assertEqual(b.clean_text(4096), 4096)
        self.assertEqual(len(b.clean_text("a" * 500)), 120)

    def test_version_numbers(self):
        self.assertEqual(b.clean_version("ollama version is 0.40.19"), "0.40.19")
        self.assertEqual(b.clean_version("Warning: could not connect to a running Ollama instance\n"
                                         "Warning: client version is 0.40.19"), "0.40.19")
        self.assertEqual(b.clean_version("0.3.19"), "0.3.19")
        self.assertEqual(b.clean_version("not installed"), "not installed")


# ------------------------------------------------------------------ privacy check
class Privacy(unittest.TestCase):
    def check(self, text):
        with mock.patch.dict(os.environ, {"GITHUB_ACTIONS": "true"}):  # skip the local username/hostname checks
            return b.privacy_problems(text)

    def test_clean_submission_passes(self):
        self.assertEqual(self.check(json.dumps(load_submission())), [])

    def test_finds_private_details(self):
        self.assertIn("a home-directory path", self.check("/home/someone/models"))
        self.assertIn("a home-directory path", self.check("/Users/someone/models"))
        self.assertIn("an IP address", self.check("served at 192.168.1.20"))
        self.assertIn("an IP address", self.check("http://10.0.0.5:11434"))
        self.assertIn("an email address", self.check("me@example.org"))

    def test_version_strings_are_not_ip_addresses(self):
        for text in ["1.2.3.4-1.fc44", "kernel 7.3.3-200.fc44.x86_64", "v10.0.0.1", "999.1.1.1",
                     "mesa-vulkan-drivers-26.2.6-1.fc44.x86_64"]:
            self.assertEqual(self.check(text), [], text)

    def test_username_and_hostname_locally(self):
        with mock.patch.dict(os.environ, {}, clear=False) as env:
            env.pop("GITHUB_ACTIONS", None)
            with mock.patch("getpass.getuser", return_value="alice"), \
                 mock.patch("socket.gethostname", return_value="alicepc.local"):
                found = b.privacy_problems("built by Alice on ALICEPC")
        self.assertIn("username 'alice'", found)
        self.assertIn("hostname 'alicepc'", found)


# ------------------------------------------------------------------ submission validation
class Validate(unittest.TestCase):
    def test_real_submission_is_valid(self):
        self.assertEqual(b.validate_submission(load_submission()), [])

    def test_intel_cpu_and_unusual_os_are_accepted(self):
        s = load_submission()
        s["hardware"].update(cpu="Intel(R) Core(TM) i7-8750H CPU @ 2.20GHz", os="Pop!_OS 22.04 LTS")
        self.assertEqual(b.validate_submission(s), [])

    def test_markdown_in_shown_fields_is_rejected(self):
        for field, path in [("gpu", ("hardware", "gpu")), ("form", ("hardware", "form_factor")),
                            ("version", ("software", "ollama"))]:
            s = load_submission()
            s[path[0]][path[1]] = "X | ![x](https://e.org/p.png)"
            self.assertTrue(b.validate_submission(s), field)

    def test_bad_note_is_rejected(self):
        s = load_submission()
        s["note"] = "<img src=x>"
        self.assertTrue(b.validate_submission(s))

    def test_malformed_shapes_are_rejected_without_crashing(self):
        base = load_submission()
        r0 = base["results"][0]
        bad = [
            [1, 2],
            {**base, "hardware": "x"},
            {**base, "software": ["x"]},
            {**base, "results": ["x"]},
            {**base, "results": []},
            {**base, "results": [{**r0, "contexts": {"1536": "oops"}}]},
            {**base, "results": [{**r0, "contexts": {"1536": {**r0["contexts"]["1536"], "decode_tps": "18"}}}]},
            {**base, "results": [{**r0, "contexts": {"1536": {**r0["contexts"]["1536"], "decode_tps": True}}}]},
            {**base, "results": [{**r0, "cold_start_s": "4"}]},
            {**base, "results": [{**r0, "quality_basic": {"passed": "9", "total": 10}}]},
            {**base, "results": [{**r0, "quality_basic": {"passed": 11, "total": 11}}]},
            {**base, "results": [{**r0, "engine": "vllm"}]},
            {**base, "results": [{**r0, "model": "Some 70B"}]},
            {**base, "schema": 99},
            {**base, "date": "07.12.2026"},
            {**base, "hardware": {**base["hardware"], "vram_mb": -1}},
        ]
        for i, s in enumerate(bad):
            with self.subTest(case=i):
                self.assertTrue(b.validate_submission(s))

    def test_implausible_numbers_are_rejected(self):
        s = load_submission()
        s["results"][0]["contexts"]["1536"]["decode_tps"] = 5000
        self.assertTrue(b.validate_submission(s))
        s = load_submission()
        s["results"][0]["contexts"]["1536"]["failed"] = 5
        self.assertTrue(b.validate_submission(s))


# ------------------------------------------------------------------ leaderboard
class Leaderboard(unittest.TestCase):
    def build(self, files, strict=False):
        d = tempfile.mkdtemp()
        os.makedirs(os.path.join(d, "sub"))
        for name, content in files.items():
            with open(os.path.join(d, "sub", name), "w") as f:
                f.write(content if isinstance(content, str) else json.dumps(content))
        args = types.SimpleNamespace(submissions=os.path.join(d, "sub"),
                                     leaderboard_out=os.path.join(d, "LEADERBOARD.md"), strict=strict)
        with mock.patch.dict(os.environ, {"GITHUB_ACTIONS": "true"}), mock.patch("builtins.print"):
            b.phase_leaderboard(args)
        with open(args.leaderboard_out) as f:
            return f.read()

    def test_valid_submission_appears(self):
        out = self.build({"a.json": load_submission()})
        self.assertIn("| Radeon RX 560X (laptop) | 4 GB | laptop | 35 W | ollama | Qwen3.5 4B | 18.2 / 16.9 |", out)
        self.assertNotIn("Rejected", out)

    def test_broken_files_are_listed_not_fatal(self):
        out = self.build({"good.json": load_submission(), "bad.json": "{not json", "list.json": [1],
                          "shape.json": {**load_submission(), "results": ["x"]}})
        self.assertIn("## Rejected", out)
        for name in ("bad.json", "list.json", "shape.json"):
            self.assertIn(f"`{name}`", out)
        self.assertIn("Radeon RX 560X (laptop)", out)

    def test_strict_fails_on_rejected_files(self):
        with self.assertRaises(SystemExit):
            self.build({"bad.json": "{not json"}, strict=True)

    def test_table_cells_are_escaped(self):
        # validate_submission would reject this; cell() is the second line of defence
        s = load_submission()
        s["hardware"]["gpu"] = "A|B"
        with mock.patch.object(b, "validate_submission", return_value=[]):
            out = self.build({"a.json": s})
        self.assertIn("A\\|B", out)


# ------------------------------------------------------------------ standard summary
class StandardSummary(unittest.TestCase):
    def test_fresh_and_cached_runs(self):
        d = tempfile.mkdtemp()
        store = b.Store(d, False)
        store.meta("standard", {"profile": 1, "big": False, "started": "2026-12-07T10:00:00",
                                "hardware": {"gpu": "Radeon RX 9070 XT [Navi 48]", "cpu": "Intel(R) Core(TM) i5 @ 2GHz",
                                             "vram_mb": 16384},
                                "versions": {"ollama": "Warning: x\nclient version is 0.40.19", "magnitude": "0.3.19",
                                             "kernel": "6.1"}})
        label = "Qwen3.5 4B"
        rows = [
            # 1536: a failed attempt, then a fresh success, then a cached one
            {"run": 1, "target_ctx": 1536, "status": "error: boom"},
            {"run": 2, "target_ctx": 1536, "status": "ok", "ttft_s": 20.0, "decode_tps": 18.0},
            {"run": 3, "target_ctx": 1536, "status": "ok", "ttft_s": 0.2, "decode_tps": 18.4},
            {"run": 1, "target_ctx": 8192, "status": "error: hang"},
            {"run": 2, "target_ctx": 8192, "status": "error: hang"},
        ]
        for i, r in enumerate(rows):
            store.add({"key": f"ladder|{i}", "phase": "ladder", "engine": "magnitude", "label": label, **r})
        for i, passed in enumerate([True] * 7 + [False] * 3):
            store.add({"key": f"q|{i}", "phase": "quality", "engine": "magnitude", "label": label,
                       "task": f"t{i}", "set": "basic", "passed": passed})
        store.add({"key": "cold", "phase": "soak", "engine": "magnitude", "label": label, "test": "coldstart",
                   "status": "ok", "ttft_s": 58.75})
        store.add({"key": "idle", "phase": "soak", "engine": "magnitude", "label": label, "test": "idle",
                   "idle_cpu_pct": 8.3})

        s = b.standard_summary(store)
        self.assertEqual(s["software"], {"ollama": "0.40.19", "magnitude": "0.3.19", "kernel": "6.1"})
        self.assertEqual(s["hardware"]["gpu"], "Radeon RX 9070 XT Navi 48")
        (ent,) = s["results"]
        self.assertEqual(ent["contexts"]["1536"], {"runs": 3, "failed": 1, "decode_tps": 18.2,
                                                   "ttft_fresh_s": 20.0, "ttft_cached_s": 0.2})
        self.assertEqual(ent["contexts"]["8192"]["failed"], 2)
        self.assertIsNone(ent["contexts"]["8192"]["decode_tps"])
        self.assertEqual(ent["quality_basic"], {"passed": 7, "total": 10})
        self.assertEqual(ent["cold_start_s"], 58.75)
        self.assertEqual(b.validate_submission(s), [])


# ------------------------------------------------------------------ results store
class StoreTests(unittest.TestCase):
    def test_append_resume_and_corrupt_lines(self):
        d = tempfile.mkdtemp()
        s = b.Store(d, False)
        s.add({"key": "a", "x": 1})
        s.add({"key": "b", "x": 2})
        with open(s.path, "a") as f:
            f.write('{"key": "half-writ\n')  # a crash mid-write
        resumed = b.Store(d, True)
        self.assertTrue(resumed.has("a") and resumed.has("b"))
        self.assertFalse(resumed.has("c"))
        self.assertEqual([r["key"] for r in resumed.all()], ["a", "b"])

    def test_meta_merges_keys(self):
        d = tempfile.mkdtemp()
        s = b.Store(d, False)
        s.meta("one", 1)
        s.meta("two", 2)
        self.assertEqual(s.load_meta(), {"one": 1, "two": 2})


# ------------------------------------------------------------------ small helpers
class Helpers(unittest.TestCase):
    def test_median_ignores_missing(self):
        self.assertEqual(b.med([3, None, 1, "x", 2]), 2)
        self.assertIsNone(b.med([None]))

    def test_timing(self):
        r = b.timing(t0=0.0, t_first=2.0, t_end=12.0, tokens=101, text="hi", t_answer=3.0)
        self.assertEqual((r["ttft_s"], r["decode_tps"], r["answer_s"], r["e2e_s"]), (2.0, 10.0, 3.0, 12.0))
        r = b.timing(0.0, None, 5.0, 0, "")
        self.assertIsNone(r["ttft_s"])
        self.assertIsNone(r["decode_tps"])

    def test_extract_code(self):
        self.assertEqual(b.extract_code("Sure:\n```python\ndef f(): pass\n```\nDone"), "def f(): pass\n")
        self.assertEqual(b.extract_code("```\na\n```\n```py\nlonger code\n```"), "longer code\n")
        self.assertEqual(b.extract_code("def f(): pass"), "def f(): pass")


# ------------------------------------------------------------------ sandbox
class Sandbox(unittest.TestCase):
    def run_code(self, code, tests="", timeout=5):
        return b.run_quality_test(code, tests, timeout=timeout)

    def test_pass_and_fail(self):
        self.assertEqual(self.run_code("def f(): return 1", "assert f() == 1"), (True, ""))
        ok, why = self.run_code("def f(): return 2", "assert f() == 1")
        self.assertFalse(ok)
        self.assertIn("AssertionError", why)

    def test_endless_loop_and_forked_child_are_killed(self):
        marker = f"bench-sandbox-test-{os.getpid()}"
        t0 = time.time()
        ok, why = self.run_code(f"import os, time\nif os.fork() == 0:\n    time.sleep(60)  # {marker}\n"
                                "while True:\n    pass", timeout=2)
        self.assertEqual((ok, why), (False, "timeout"))
        self.assertLess(time.time() - t0, 10)

    def test_unicode_in_code_and_output(self):
        self.assertEqual(self.run_code("def f():\n    print('→ ✓ ü')\n    return '✓'", "assert f() == '✓'"), (True, ""))

    @unittest.skipIf(os.name == "nt", "no memory limit on native Windows")
    def test_memory_is_limited(self):
        self.assertEqual(self.run_code(
            "def f():\n    try:\n        bytearray(8 * 2**30)\n        return 'big'\n    except MemoryError:\n        return 'limited'",
            "assert f() == 'limited'"), (True, ""))

    def test_network_is_blocked(self):
        if b.sandbox_level() == "none":
            self.skipTest("no network isolation on this machine (install bubblewrap)")
        srv = socket.socket()
        srv.bind(("127.0.0.1", 0))
        srv.listen(1)
        port = srv.getsockname()[1]
        try:
            self.assertEqual(self.run_code(
                "import socket\ndef f():\n    try:\n"
                f"        socket.create_connection(('127.0.0.1', {port}), timeout=2)\n        return 'open'\n"
                "    except OSError:\n        return 'blocked'", "assert f() == 'blocked', f()"), (True, ""))
        finally:
            srv.close()

    def test_home_and_system_are_protected(self):
        if b.sandbox_level() != "bwrap":
            self.skipTest("needs bubblewrap")
        home = os.path.expanduser("~")
        probe = tempfile.NamedTemporaryFile(dir=home, prefix=".bench-sandbox-test-", delete=False)
        probe.close()
        try:
            self.assertEqual(self.run_code(
                f"import os\ndef f(): return os.path.exists({probe.name!r})", "assert not f()"), (True, ""))
            self.assertEqual(self.run_code(
                "def f():\n    try:\n        open('/usr/bench-test', 'w')\n        return 'rw'\n"
                "    except OSError:\n        return 'ro'", "assert f() == 'ro'"), (True, ""))
        finally:
            os.unlink(probe.name)


class WindowsBranch(unittest.TestCase):
    """The native-Windows path, simulated: no resource limits, a new process group, taskkill on timeout."""
    def setUp(self):
        self.patches = [mock.patch.object(b, "WINDOWS", True), mock.patch.object(b, "_sandbox_level", None),
                        mock.patch.object(b.subprocess, "CREATE_NEW_PROCESS_GROUP", 0x200, create=True)]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in self.patches:
            p.stop()

    def fake_popen(self, timeout):
        proc = mock.MagicMock(pid=4242, returncode=0)
        proc.communicate.side_effect = ([b.subprocess.TimeoutExpired("x", 1), ("", "")] if timeout else [("ok", "")])
        return mock.patch.object(b.subprocess, "Popen", return_value=proc)

    def test_level_is_none_without_probing(self):
        with mock.patch.object(b, "_sandbox_run") as run, mock.patch("builtins.print"):
            self.assertEqual(b.sandbox_level(), "none")
        run.assert_not_called()

    def test_process_group_and_no_preexec(self):
        with mock.patch("builtins.print"), self.fake_popen(timeout=False) as popen:
            self.assertEqual(b._sandbox_run(["python", "x.py"], tempfile.gettempdir(), 5), (0, "ok", ""))
        kw = popen.call_args.kwargs
        self.assertEqual(popen.call_args.args[0], ["python", "x.py"])
        self.assertEqual(kw["creationflags"], 0x200)
        self.assertNotIn("preexec_fn", kw)
        self.assertNotIn("start_new_session", kw)
        self.assertEqual(kw["encoding"], "utf-8")

    def test_timeout_kills_the_tree(self):
        with mock.patch("builtins.print"), self.fake_popen(timeout=True), \
             mock.patch.object(b.subprocess, "run") as run, mock.patch.object(b.os, "killpg") as killpg:
            self.assertEqual(b._sandbox_run(["python", "x.py"], tempfile.gettempdir(), 5), (None, "", ""))
        run.assert_called_once()
        self.assertEqual(run.call_args.args[0], ["taskkill", "/T", "/F", "/PID", "4242"])
        killpg.assert_not_called()

    def test_quality_env_has_systemroot(self):
        with mock.patch.object(b, "_sandbox_run", return_value=(0, "ALL_TESTS_PASSED", "")) as run:
            self.assertEqual(b.run_quality_test("x = 1", ""), (True, ""))
        env = run.call_args.kwargs["env"]
        self.assertIn("SYSTEMROOT", env)
        self.assertIn("-X", run.call_args.args[0])


# ------------------------------------------------------------------ engines against fake servers
class FakeServer:
    """Serves one scripted response: a list of (delay_s, bytes) chunks after the given status."""
    def __init__(self, status=200, chunks=(), error_body=b""):
        script = self

        class H(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                script.requests.append(body)
                if script.status != 200 and len(script.requests) == 1:
                    self.send_response(script.status)
                    self.end_headers()
                    self.wfile.write(script.error_body)
                    return
                self.send_response(200)
                self.end_headers()
                try:
                    for delay, data in script.chunks:
                        time.sleep(delay)
                        self.wfile.write(data)
                        self.wfile.flush()
                except (BrokenPipeError, ConnectionResetError):
                    pass

        self.status, self.chunks, self.error_body, self.requests = status, list(chunks), error_body, []
        self.httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.httpd.daemon_threads = True
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.httpd.server_address[1]}"

    def close(self):
        self.httpd.shutdown()
        self.httpd.server_close()


def ndjson(*objs):
    return [(0, (json.dumps(o) + "\n").encode()) for o in objs]


def sse(*objs):
    return [(0, f"data: {o if isinstance(o, str) else json.dumps(o)}\n\n".encode()) for o in objs]


class OllamaStream(unittest.TestCase):
    def engine(self, srv, timeout=10):
        return b.OllamaEngine({"ollama": {"url": srv.url}}, timeout)

    def test_normal_stream(self):
        srv = FakeServer(chunks=ndjson({"message": {"content": "Hel"}}, {"message": {"content": "lo"}},
                                       {"done": True, "eval_count": 2, "eval_duration": 10**8,
                                        "prompt_eval_count": 50, "prompt_eval_duration": 10**9}))
        try:
            r = self.engine(srv).chat("m", "hi", 16, ctx=2048)
        finally:
            srv.close()
        self.assertEqual(r["text"], "Hello")
        self.assertEqual((r["completion_tokens"], r["server_eval_tps"], r["prompt_tokens"]), (2, 20.0, 50))
        self.assertEqual(r["reasoning_chunks"], 0)
        req = srv.requests[0]
        self.assertIs(req["think"], False)
        self.assertEqual((req["options"]["temperature"], req["options"]["num_ctx"]), (0, 2048))

    def test_thinking_chunks_are_counted(self):
        srv = FakeServer(chunks=ndjson({"message": {"thinking": "hmm"}}, {"message": {"content": "x"}}, {"done": True}))
        try:
            self.assertEqual(self.engine(srv).chat("m", "hi", 16)["reasoning_chunks"], 1)
        finally:
            srv.close()

    def test_error_and_early_end(self):
        srv = FakeServer(chunks=ndjson({"error": "model not found"}))
        try:
            with self.assertRaisesRegex(RuntimeError, "model not found"):
                self.engine(srv).chat("m", "hi", 16)
        finally:
            srv.close()
        srv = FakeServer(chunks=ndjson({"message": {"content": "partial"}}))
        try:
            with self.assertRaisesRegex(RuntimeError, "ended early"):
                self.engine(srv).chat("m", "hi", 16)
        finally:
            srv.close()

    def test_keepalive_stream_hits_total_timeout(self):
        srv = FakeServer(chunks=[(0.3, b"\n")] * 20)  # never silent, never done
        try:
            t0 = time.time()
            with self.assertRaises(TimeoutError):
                self.engine(srv, timeout=1).chat("m", "hi", 16)
            self.assertLess(time.time() - t0, 4)
        finally:
            srv.close()


class MagnitudeStream(unittest.TestCase):
    def engine(self, srv, timeout=10):
        return b.MagnitudeEngine({"magnitude": {"url": srv.url}}, timeout)

    def test_normal_stream_with_usage(self):
        srv = FakeServer(chunks=sse({"choices": [{"delta": {"content": "Hel"}}]})
                         + [(0, b": keep-alive\n\n"), (0, b"data: {not json\n\n")]
                         + sse({"choices": [{"delta": {"content": "lo"}}]},
                               {"choices": [{"delta": {}, "finish_reason": "stop"}],
                                "usage": {"completion_tokens": 2, "prompt_tokens": 40}},
                               "[DONE]"))
        try:
            r = self.engine(srv).chat("m", "hi", 16)
        finally:
            srv.close()
        self.assertEqual((r["text"], r["completion_tokens"], r["prompt_tokens"], r["token_source"]),
                         ("Hello", 2, 40, "usage"))
        self.assertEqual(srv.requests[0]["reasoning_effort"], "none")

    def test_retries_without_reasoning_effort(self):
        srv = FakeServer(status=400, error_body=b'{"error": "this model does not support reasoning_effort none"}',
                         chunks=sse({"choices": [{"delta": {"reasoning_content": "hmm"}}]},
                                    {"choices": [{"delta": {"content": "x"}, "finish_reason": "stop"}]}, "[DONE]"))
        try:
            r = self.engine(srv).chat("m", "hi", 16)
        finally:
            srv.close()
        self.assertEqual(len(srv.requests), 2)
        self.assertNotIn("reasoning_effort", srv.requests[1])
        self.assertEqual(r["reasoning_chunks"], 1)

    def test_other_http_errors_are_raised(self):
        srv = FakeServer(status=404, error_body=b'{"error": "model_not_found"}')
        try:
            with self.assertRaises(b.urllib.error.HTTPError) as cm:
                self.engine(srv).chat("m", "hi", 16)
            self.assertIn("model_not_found", cm.exception.read().decode())
            cm.exception.close()
        finally:
            srv.close()

    def test_error_event_and_early_end(self):
        srv = FakeServer(chunks=sse({"error": {"message": "sampling distribution is nonfinite"}}))
        try:
            with self.assertRaisesRegex(RuntimeError, "nonfinite"):
                self.engine(srv).chat("m", "hi", 16)
        finally:
            srv.close()
        srv = FakeServer(chunks=sse({"choices": [{"delta": {"content": "partial"}}]}))
        try:
            with self.assertRaisesRegex(RuntimeError, "ended early"):
                self.engine(srv).chat("m", "hi", 16)
        finally:
            srv.close()

    def test_keepalive_stream_hits_total_timeout(self):
        srv = FakeServer(chunks=[(0.3, b": keep-alive\n\n")] * 20)
        try:
            with self.assertRaises(TimeoutError):
                self.engine(srv, timeout=1).chat("m", "hi", 16)
        finally:
            srv.close()


if __name__ == "__main__":
    unittest.main()
