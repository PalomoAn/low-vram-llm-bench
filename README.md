# low-vram-llm-bench

[![Tests](https://github.com/PalomoAn/low-vram-llm-bench/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/PalomoAn/low-vram-llm-bench/actions/workflows/tests.yml)

Can a newer inference engine get more out of an old 4 GB laptop GPU? This repo benchmarks
**[Ollama](https://ollama.com)** against **[Magnitude](https://github.com/magnitudedev/magnitude)**
on a Radeon RX 560X, from raw token speed and code quality up to a coding agent fixing real bugs.

![Decode speed by model and engine](docs/decode-speed.svg)

The question:

> Does Magnitude let this machine run a *smarter* model at a *usable* speed than Ollama can?

"Usable" here means at least 8 tokens/s of decode at a 1.5k-token context, and a time to first
token of at most 5 s (no model reaches that on a fresh prompt on this card; see below).

> **Answer: no.** Ollama was the better engine for every model both can run, including the one
> Magnitude was expected to win. **Qwen3.6 35B-A3B** (a 12.4 GB MoE model) runs on Ollama at
> **~9 tok/s up to 8k context** and solved **16/16** coding tasks. On Magnitude it ran at 6–8 tok/s,
> solved 14/16, and hung at a 4k-token prompt.
>
> The useful surprise: **a 35B model runs at a usable decode speed on a 4 GB laptop GPU with plain
> Ollama**, and it's the only model here that solves the harder coding tasks.

### At a glance

| | Qwen3.5 4B, Ollama | Qwen3.5 4B, Magnitude | **Qwen3.6 35B, Ollama** | Qwen3.6 35B, Magnitude |
|---|---|---|---|---|
| Decode (1.5k context) | 18.0 tok/s | 12.9 tok/s | **9.6 tok/s** | 5.8 tok/s |
| Fresh 1.5k-token prompt, first token | 20 s | 75 s | **47 s** | 90 s |
| Largest context that worked | 8k | 8k, but unreliable from 4k (see below) | **8k** | 1.5k (hangs at 4k) |
| Coding tasks, basic (10) | 9 | 8 | **10** | 10 |
| Coding tasks, hard (6) | 1 | 1 | **6** | 4 |
| Coding agent (12 attempts) | 8 | 0 | not tested | not tested |
| 20–60 min continuous load | 0 errors | 0 errors | **0 errors** | 0 errors |
| Cold start / idle CPU | 10 s / 0.0 % | 57 s / 8.3 % | **22 s / 0.0 %** | 105 s / 9.9 % |

> **Magnitude columns are from 0.3.19.** The 4k hang and the long-prompt failures have been fixed
> since 0.3.23–0.3.33; see [Update: Magnitude 0.3.35](#update-magnitude-0335). A full rerun on a
> current version is on the list.

The numbers above come from the full suite. The shorter standard-profile run of the same
machine in [LEADERBOARD.md](LEADERBOARD.md) differs in places: Magnitude failed both of its 8k
runs there (1 of 3 in the full suite), and Ollama's cold start was 4 s and Magnitude's idle CPU
16.7 %, with Docker services running. Long-prompt
failures on Magnitude are intermittent, so a short run can land on either side.

Use the 4B for everyday work and agents; switch to the 35B for hard questions you can wait a
minute for.

## Hardware and software

| | |
|---|---|
| CPU / RAM | Ryzen 5 2500U, 16 GB DDR4 (shared with the iGPU) |
| GPU under test | Radeon RX 560X 4 GB (Polaris 11), Vulkan via RADV |
| Other GPU | Vega 8 iGPU, not used by either engine (checked in Ollama's log and `magnitude hardware`) |
| OS | Fedora 44, kernel 7.3.3, Mesa 26.2.6 |
| Engines | Ollama 0.40.19 (llama.cpp, Vulkan), Magnitude 0.3.19 (latest at the time, auto-update off) |
| Agent | OpenCode 1.19.6 |

## What it measures

`bench_engines.py` is a single Python file using only the standard library. Each phase is a
subcommand:

| Phase | Question |
|---|---|
| `baseline` | Does Ollama reproduce my earlier numbers ([ollama/ollama#20114](https://github.com/ollama/ollama/issues/20114))? How fast are both engines on the same GGUF? |
| `quick` | Prompt-cache speedup, parallel requests, deterministic output → GO / NO-GO for Magnitude |
| `ladder` | The largest model each engine runs at a usable speed, at 1.5k / 4k / 8k context |
| `quality` | Coding tasks with hidden tests: 10 basic ones, and 6 harder ones (`--tasks hard`) |
| `soak` | Idle cost, cold start, a continuous run (60 min for the 4B, 20 min for the 35B), outbound connections |
| `agent` | OpenCode fixing 4 small broken repos (3 attempts each, 15 min limit) |
| `report` | Rebuilds `report.md` from the raw results |

Every measurement is appended to `bench-results/results.jsonl` as soon as it finishes, so a
crash loses nothing, and `--resume` skips finished cases. Nothing is downloaded unless `--pull`
is given, and no system settings are changed by the script.

## Method: making the numbers trustworthy

Most of the work went into removing things that quietly distorted the results.

**1. Heat.** At the stock 60 W power limit the RX 560X goes from ~55 °C to 90 °C in under
30 seconds of full load, where the firmware starts throttling. Runs were either aborted by the
script's 90 °C guard or measured on a GPU with wandering clocks. `heat-test.sh` (three
1024-token generations back to back) was used to pick a power cap:

| Power cap | Peak temp | Core clock | Speed | vs stock |
|---|---|---|---|---|
| 60 W (stock) | 90 °C, throttling | 1060–1182 MHz, unstable | ~21 tok/s, dropping | |
| 40 W | 84 °C, still rising | 1060 MHz | 20.1 tok/s | −5 % |
| **35 W** | **78 °C, flat** | 958 MHz | 18.5 tok/s | −13 % |

All results are measured at **35 W**. Run-to-run variance dropped to under 1 %. Absolute numbers
are therefore a bit lower than in #20114, which was measured at 60 W. Both engines run under the
same cap, so the comparison between them is fair.

```bash
# not persistent, resets on reboot
echo 35000000 | sudo tee /sys/class/drm/card1/device/hwmon/hwmon*/power1_cap
```

**2. Hidden reasoning tokens.** Qwen3.5 and LFM2.5 are "thinking" models. With thinking on,
the model spent its whole 256-token budget on hidden reasoning, the visible answer was empty,
and the measured decode speed came out about **2× too high** (35 tok/s reported vs 18.4 tok/s
actual). The suite now disables thinking on both engines (`think: false` for Ollama,
`reasoning_effort: "none"` for Magnitude) and starts the decode timer at the first token of any
kind. Every row records `reasoning_chunks`; anything above 0 is flagged in the report. With
thinking off, each engine returns the same answer on every run at temperature 0. The two
engines' answers differ from each other, which is expected: they use different kernels and
sampling code even on the same GGUF.

**3. Cool-down between runs.** Each run waits until CPU and GPU are below 60 °C (up to 5 min),
so a run never starts on a GPU still hot from the previous one.

**4. Suspend.** Closing the lid suspended the laptop mid-run, and after resume the GPU stayed
stuck at 603 / 300 MHz (core / memory) until a reboot, halving decode speed. The run script now
holds a `systemd-inhibit` lock for the duration of each phase.

**5. Placement and layer counts** come from Ollama's own load log (`offloaded N/M layers`),
read from the journal for each run.

**6. One engine at a time, same file.** Before each test the other engine's model is unloaded,
otherwise both share the 4 GB of VRAM and the second one spills to the CPU. For the 35B, Ollama
uses the exact GGUF Magnitude downloaded (`ollama create` with `FROM <path>`), so both engines
read identical weights. Docker services were stopped for the 35B runs to free RAM.

**7. A total time limit per request.** Magnitude keeps a stuck stream open with keep-alive
messages, so a socket timeout never fires. `--timeout` now caps the whole request.

**8. Checked failures, not just counted them.** The quality phase stores every answer. Failed
answers were read to rule out harness problems: they were real (wrong logic, invalid
indentation, or an answer cut off at the token limit, which the report now names).

## Findings

- **The 35B MoE runs well on Ollama with 4 GB of VRAM.** Ollama keeps the shared layers on the GPU
  and the experts in system RAM: ~3 GB of VRAM, ~11 GB of RAM, 9–10 tok/s, steady over a
  20-minute run and up to 8k context. A fresh prompt is read at ~35–45 tok/s, so a 1.5k-token
  prompt takes 47 s and an 8k one about 3 minutes; follow-ups in the same conversation start in
  under a second.
- **On Magnitude the same file hangs at a 4k-token prompt.** The log shows
  `radv/amdgpu: Not enough memory for command submission`, then nothing: the GPU idles, no error
  is returned, and the stream stays open until the client gives up. Up to 1.5k tokens it works
  at 6–8 tok/s. Reported as [magnitudedev/magnitude#396](https://github.com/magnitudedev/magnitude/issues/396);
  still hangs in 0.3.20. Since 0.3.23 it no longer hangs; the first request after loading then
  often aborted instead, which is fixed since 0.3.33 (see [Update: Magnitude 0.3.35](#update-magnitude-0335)).
- **The hard tasks separate the models; the basic ones don't.** Every model scored 7–10 on the
  basic set. On the hard set the small models solved 0–2 of 6, the 35B 6 of 6 on Ollama and 4 of
  6 on Magnitude (same weights; one answer had a broken indent, one a logic error).
- **Ollama reproduces my earlier numbers** with the default offload (7B Q3_K_M, 23/29 layers on
  the GPU, 8.8 tok/s at 2k context). Full offload (`num_gpu 99`) gives 10.5 tok/s at 35 W.
- **Magnitude fails intermittently on prompts longer than about 2k tokens** on this GPU
  (1 in 3 attempts for the 4B at 4k and 8k; the 35B hangs at 4k) with
  `sampling distribution is nonfinite`, sometimes `device lost`. The kernel logs
  `amdgpu: ring gfx timeout, but soft recovered` during every long prefill, and only while
  Magnitude runs: its GPU jobs take longer than the driver allows on this slow card. This is
  independent of temperature. A minimal reproduction is in `magnitude-repro.py`; reported as
  [magnitudedev/magnitude#395](https://github.com/magnitudedev/magnitude/issues/395).
  Fixed in 0.3.27, per the maintainers (see [Update: Magnitude 0.3.23 and 0.3.28](#update-magnitude-0323-and-0328)
  and [Update: Magnitude 0.3.35](#update-magnitude-0335)).
- **Prefill on Magnitude is slow** on this card: 16–22 tokens/s for Qwen3.5 4B, against 78–94
  tokens/s for Ollama on the same GGUF (prompt tokens divided by the time to first token).
- **Magnitude has no Qwen2.5 kernels** in 0.3.19, so Qwen3.5 4B (same GGUF on both engines) is
  the head-to-head model.
- **Ollama's prompt cache works for Qwen3.5**: a 4,100-token prompt took 47.8 s the first time
  and 3.8 s the second.
- **Magnitude checks for updates every hour**, even with `autoDownloadUpdates` off (the setting
  only stops the download). One such HTTPS connection to its update host showed up during a later
  idle measurement; no other outbound traffic was seen from either engine.
- **Ollama serves one request at a time** here: total throughput stays flat for 1, 2 and 3
  parallel requests.

## Results

All at a 35 W GPU cap, thinking off. Full tables: `results/report.md`.

### Head-to-head: Qwen3.5 4B UD-IQ3_XXS, same GGUF on both engines

| | Ollama | Magnitude |
|---|---|---|
| Decode, short prompt | **18.4 tok/s** | 13.0 tok/s |
| Time to first token, short prompt | **0.25 s** | 4.3 s |
| Fresh prompt, 1.5k / 4k / 8k tokens | **20 / 49 / 89 s** | 75 / 260 / 518 s, and 1 of 3 attempts failed at 4k and 8k |
| Cached follow-up turn | 0.2–0.3 s | 0.1–0.2 s |
| Parallel requests (1 / 2 / 3) | 15.7 / 16.1 / 16.1 tok/s total | 7.3 / 8.3 / 7.9 tok/s total |
| Coding tasks (10, hidden tests) | **9/10** | 8/10 |
| OpenCode agent (4 tasks × 3 attempts) | **8/12** | 0/12 (backend errors on ~7k-token prompts) |
| 60-minute soak | 497 runs, 0 errors, 18.5 → 18.4 tok/s | 369 runs, 0 errors, 13.0 → 13.1 tok/s |
| Cold start (load + first answer) | **10–11 s** | 56–59 s |
| Idle CPU (no requests) | **0.0 %** | 8.3 % |
| Idle RAM | **0.7 GB** | 1.2–1.3 GB |
| Outbound connections | 0 | 0 during the measurements; an hourly update check (see below) |

### Qwen3.6 35B-A3B UD-IQ2_M, same GGUF on both engines

| | Ollama | Magnitude |
|---|---|---|
| Decode at 1.5k / 4k / 8k | **9.6 / 8.9 / 9.0 tok/s** | 5.8 tok/s / hangs / not run |
| Fresh prompt, 1.5k / 4k / 8k tokens | **47 / 100 / 187 s** | 90 s / hangs / not run |
| Cached follow-up turn | 0.5 s | 0.3 s |
| Coding tasks, basic / hard | **10/10, 6/6** | 10/10, 4/6 |
| 20-minute soak | **47 runs, 0 errors, 9.5 → 10.1 tok/s** | 31 runs, 0 errors, 8.0 → 7.9 tok/s |
| Cold start | **22 s** | 105 s (first load after install: ~5 min) |
| Idle CPU | **0.02 %** | 9.9 % |
| Memory | ~3 GB VRAM, ~11 GB RAM (mostly the mapped file) | ~3.8 GB VRAM, RAM tight (~4 GB left free) |

Docker services were stopped for these runs; with ~1.7 GB of containers running it may still
fit, but that's untested.

### Model ladder

| Model | Engine | Decode at 1.5k / 4k / 8k | Coding tasks, basic / hard |
|---|---|---|---|
| Qwen2.5-Coder 3B | Ollama | 25.7 / 24.5 / 22.7 tok/s | 7/10, 0/6 |
| **Qwen3.5 4B** | Ollama | **18.0 / 17.5 / 16.8 tok/s** | **9/10**, 1/6 |
| Qwen3.5 4B | Magnitude | 12.9 / 12.3 / 11.6 tok/s | 8/10, 1/6 |
| Qwen2.5-Coder 7B Q4_K_M | Ollama | 7.7 / 5.4 / 3.3 tok/s (spills to CPU) | not tested, 0/6 |
| LFM2.5 8B-A1B (MoE) | Magnitude | 18.8 / 17.6 tok/s / fails at 8k | 8/10, 2/6 |
| **Qwen3.6 35B-A3B (MoE)** | Ollama | **9.6 / 8.9 / 9.0 tok/s** | **10/10, 6/6** |
| Qwen3.6 35B-A3B (MoE) | Magnitude | 5.8 tok/s / hangs at 4k | 10/10, 4/6 |

The hard set: an arithmetic parser without `eval`, a topological sort with cycle detection,
word wrapping with long words, a CSV line parser without the `csv` module, a sliding-window
rate limiter, and Semantic Versioning sort. Each test was checked against a correct and a
typical wrong solution. One attempt per task, so a one-task difference is within noise.

No model on this GPU answers a *fresh* 1.5k-token prompt within 5 s on either engine (Ollama
16–47 s, Magnitude 43–90 s). Within one conversation, follow-up turns are fast thanks to the
prompt cache. LFM2.5 can't turn its reasoning off on Magnitude, so its decode numbers include
reasoning tokens.

### Agent detail (Ollama, Qwen3.5 4B)

| Task | Solved | Median time |
|---|---|---|
| off_by_one | 3/3 | 56 s |
| rename_across_files | 3/3 | 73 s |
| parser_bug | 2/3 | 54 s |
| missing_function | 0/3 | 658 s (loops for 80–110 steps) |

The first agent step takes ~10–80 s to read OpenCode's ~7k-token prompt; later steps start in
~4–6 s because the prompt prefix is cached.

### Ollama vs my earlier numbers (#20114, measured at 60 W)

| Qwen2.5-Coder 7B Q3_K_M | 2k ctx | 4k ctx | 8k ctx |
|---|---|---|---|
| default offload, now / before | 8.9 / 8.9 | 8.7 / 8.5 | 7.6 / 8.0 |
| `num_gpu 99`, now / before | 10.5 / 13.3 | 10.5 / 13.1 | 10.5 / 13.0 |

Partial offload matches; full offload is ~20 % lower because of the 35 W cap.

### Reference: llama.cpp's own benchmark

For comparison with the [llama.cpp Vulkan scoreboard](https://github.com/ggml-org/llama.cpp/discussions/10879)
(Llama 2 7B Q4_0, all layers on the GPU, release b13046, 35 W):

| Flash attention | Prompt processing (pp512) | Generation (tg128) |
|---|---|---|
| off | 61.4 tok/s | 14.0 tok/s |
| on | 54.1 tok/s | 14.8 tok/s |

That places this laptop card between the RX 550 (53 / 10.2) and the RX 570 (226 / 37.4) on the
scoreboard. Generation scales with the hardware; prompt processing is the weak spot, as in
every test here.

### llama.cpp MoE cache on a 4 GB Vulkan GPU

llama.cpp added a GPU cache for MoE experts kept in system memory
([#29887](https://github.com/ggml-org/llama.cpp/pull/29887),
[#33698](https://github.com/ggml-org/llama.cpp/pull/33698),
[docs](https://llama.app/docs/moe-cache)): with `-cmoe` the experts stay
in RAM, and `--moe-cache-mib N` keeps the most used ones in VRAM for decoding. It isn't CUDA-only;
it runs on Vulkan. Same 35B GGUF, `llama-server` at commit `0a59041`, 35 W, 8k context, 3 runs per
cell, fresh (uncached) prompts, 128 output tokens. Setup, commands and cache statistics:
[results/moe-cache-setup.md](results/moe-cache-setup.md); raw data:
[results/moe-cache.jsonl](results/moe-cache.jsonl).

| | llama-server args | Decode 1.5k / 4k | First token 1.5k / 4k | VRAM | Cache hit rate |
|---|---|---|---|---|---|
| Ollama 0.40.19, same session | | 10.3 / 10.2 tok/s | 29 / 84 s | 3.0 GB | |
| Ollama, main run (12-06/07) | | 9.6 / 8.9 tok/s | 47 / 100 s | ~3 GB | |
| A | default (`--fit`) | 8.0 / 7.7 tok/s | 30 / 86 s | 3.0 GB | |
| B | `-cmoe` | 8.7 / 8.5 tok/s | 30 / 88 s | 1.8 GB | |
| C | `-cmoe --moe-cache-mib 400 --moe-cache-cpu-share 1` | 8.2 / 8.3 tok/s | 30 / 88 s | 2.2 GB | 9 % |
| D | `-cmoe --moe-cache-mib 600 --moe-cache-cpu-share 1` | 8.3 / 8.4 tok/s | 30 / 88 s | 2.4 GB | 13 % |
| E | `-cmoe --moe-cache-mib 400 --moe-cache-cpu-share 0` | 5.1 / 5.2 tok/s | 30 / 89 s | 2.2 GB | 43 % |
| **F** | **`-cmoe --moe-cache-mib 1728 --moe-cache-cpu-share 0.8`** | **10.8 / 10.8 tok/s** | **30 / 87 s** | 3.5 GB | 77 % |
| G | `-cmoe --moe-cache-mib 1728 --moe-cache-cpu-share 0.95` | 10.5 / 11.6 tok/s | 29 / 85 s | 3.5 GB | 75 % |

F is what llama.cpp's `scripts/moe-cache-tune.py` recommends on this machine (it predicted 10.5 tok/s);
G is its fastest measured run. No errors, no thinking tokens, peak 76 °C.

The "same session" Ollama row was measured afterwards on the same day, under the same conditions
(35 W, GPU kept awake, Docker stopped, 8k context, the same fresh prompts, thinking off, 3 runs)
with [ollama-same-session.py](ollama-same-session.py); raw data:
[results/ollama-same-session.jsonl](results/ollama-same-session.jsonl). Ollama has no
`ignore_eos`, so its answers stopped after 61–78 tokens instead of 128, which if anything favours
Ollama slightly. It is faster than in the main run, especially to the first token, probably because the
power cap could silently reset during the main run (see [results/moe-cache-setup.md](results/moe-cache-setup.md)).
The comparisons below use the same-session row.

- **A small cache doesn't help.** 400–600 MiB hold 4–6 % of the 9.3 GB of experts. With
  `--moe-cache-cpu-share 1` (C, D) the cache fills once and never changes, hits 9–13 % of the time,
  and ends up slightly slower than plain `-cmoe`. With share 0 (E) every miss is uploaded over
  PCIe: the hit rate rises to 43 %, but 127 GB crossed the bus during the test and decode drops by 40 %.
- **A cache that fills the free VRAM does.** 1.7 GB (19 % of the experts) with share 0.8–0.95 hits
  75–77 % of the time: **10.8 tok/s, 25 % faster than `-cmoe` and 35–40 % faster than llama.cpp's
  default**, and about 5 % above Ollama's 10.3 / 10.2 tok/s. F and G are within the run-to-run spread of each
  other; the first request after loading is slower while the cache warms up.
- **Default `--fit` is a poor use of the VRAM here.** It puts the experts of 5 layers on the GPU
  permanently (A); using that VRAM, plus 0.5 GB more, as a cache (F) is 35–40 % faster.
- **The cache doesn't speed up prompts.** Prompt processing stays at ~50 tok/s in every
  configuration (large batches upload the experts they need either way). The first token takes
  as long on Ollama as on llama.cpp (29 vs 30 s at 1.5k, 84 vs 87 s at 4k).

Conclusion: on a 4 GB card the MoE cache only pays off when it gets almost all of the VRAM left
after the dense weights, and with most misses still computed on the CPU (share 0.8–0.95). Then
`llama-server -cmoe --moe-cache-mib 1728 --moe-cache-cpu-share 0.8` is the fastest way found so far
to run this 35B on this laptop, but only by about 5 % over Ollama, which needs no tuning at all,
and with no gain for the first token. llama.cpp's own default is 20–25 % slower than Ollama here.
The cache leaves only ~0.5 GB of VRAM free, so nothing else can share the GPU. For most people
Ollama is the simpler choice; if you want the last few percent, run `moe-cache-tune.py` on your
own machine rather than copying the numbers: the right size depends on the free VRAM and the context.

### Update: Magnitude 0.3.20

Magnitude 0.3.20 (released 2026-12-08) lists fixes for spurious `device_lost` errors on Vulkan and
for decode deadlocks with streamed MoE experts. I re-ran `magnitude-repro.py` the same day, at 35 W,
two attempts per size (the second attempt reuses the cached prompt):

| | 1k | 2k | 4k |
|---|---|---|---|
| Qwen3.5 4B, 0.3.19 | ok | intermittent `nonfinite` | intermittent `nonfinite` / `device lost` |
| **Qwen3.5 4B, 0.3.20** | **ok, 11.7–12.6 tok/s** | **ok, 12.4 tok/s** | **ok, 11.9–12.0 tok/s** |
| Qwen3.6 35B, 0.3.19 | ok (1.5k) | not run | hangs |
| Qwen3.6 35B, 0.3.20 | ok | ok, 4.8–5.9 tok/s | **hangs** after the first token |

- **[#395](https://github.com/magnitudedev/magnitude/issues/395) looks fixed**: 6 of 6 requests up to 4k tokens on the 4B, and the kernel logged ring
  timeouts only during the first request after loading. Prefill is still slow (16–19 tok/s).
- **[#396](https://github.com/magnitudedev/magnitude/issues/396) isn't**: the 35B returns its first token at 4k after 270 s, then stops. The GPU idles while
  one CPU thread spins, waiting for expert data that the threads meant to deliver it never send
  (stack samples are in the issue). The old `Not enough memory for command submission` message no
  longer appears.
- Speed on the 35B is unchanged: about 5–6 tok/s, half of Ollama's.
- After an update, Magnitude recompiles and re-measures each model for several minutes; requests
  in that window fail with `HTTP 409 memory_shortage`. Wait until `magnitude models list` shows
  `Ready`.

### Update: Magnitude 0.3.23 and 0.3.28

Retested after the maintainers shipped fixes for both issues, at 35 W, with the model reloaded
between rounds so the prompt cache doesn't help. The 0.3.28 runs used Mesa 26.2.8 (the main run
above used 26.2.6), so at the time it wasn't clear whether Magnitude or the driver update fixed
[#395](https://github.com/magnitudedev/magnitude/issues/395). The maintainers later closed it as
fixed in 0.3.27.

| | 0.3.23 (2026-12-09) | 0.3.28 (2026-12-11) |
|---|---|---|
| Qwen3.5 4B, 1k / 2k / 4k | 6 of 6 ok, ~12 tok/s | 12 of 12 ok, 11.7–12.7 tok/s (only fits at 12K context) |
| Qwen3.6 35B, failures | 4k aborted in 2 of 4 rounds; one `nonfinite` at 2k | first request after load aborted in 5 of 8 rounds; every later request ok (8 of 8) |
| Qwen3.6 35B, speed when it works | 1.8–4.6 tok/s | 3.2–4.9 tok/s |
| Ring timeouts during chat | 0 | 0 |

- **[#395](https://github.com/magnitudedev/magnitude/issues/395) looks fixed for chat:** no `nonfinite`, no `device lost` and no ring timeouts in any chat
  request on 0.3.28. The ring timeout did come back once outside chat: while 0.3.28 was
  re-measuring the models right after the update, it hit two of them and a `device lost`. After a
  restart the measuring finished cleanly.
- **[#396](https://github.com/magnitudedev/magnitude/issues/396)'s hang is gone, but it left an abort behind,** reported as
  [magnitudedev/magnitude#527](https://github.com/magnitudedev/magnitude/issues/527). The first
  request after loading the 35B stalls a few decode steps in, waiting for expert data, and the
  engine's watchdog kills the worker after ~16 s (`worker_exited`). The request after it has
  worked every time, so a throwaway request after loading was a workaround (fixed since 0.3.33, see
  [Update: Magnitude 0.3.35](#update-magnitude-0335)). It happens with a 2k or
  a 4k prompt first, with no ring timeouts and no memory pressure.
- **The 4B no longer fits at 32K context** on the 4 GB card in 0.3.28 (it needs ~245 MB more);
  12K and below fit. 0.3.27 fixed a memory-limit bug for Vulkan on Linux, which may explain it.
- Speed is unchanged: ~12 tok/s for the 4B, 3–5 tok/s for the 35B.

### Update: Magnitude 0.3.35

Magnitude 0.3.33 fixed the panic behind [#527](https://github.com/magnitudedev/magnitude/issues/527)
(streamed experts were adopted after their host memory had been freed). I retested on 0.3.35
on 2026-12-16 with Qwen3.6 35B, 8 rounds with the model reloaded each time, in both prompt orders
(2k first and 4k first):

| | 0.3.30 (2026-12-14) | 0.3.35 (2026-12-16) |
|---|---|---|
| First request after load | 5 of 8 ok (3 panics) | **8 of 8 ok** |
| All requests | — | **16 of 16 ok**, no panics or aborts |

- **All three issues are closed now:** [#395](https://github.com/magnitudedev/magnitude/issues/395)
  (fixed in 0.3.27), [#396](https://github.com/magnitudedev/magnitude/issues/396) (0.3.23) and
  [#527](https://github.com/magnitudedev/magnitude/issues/527) (0.3.33). The throwaway request after
  loading is no longer needed.
- This retest only checked pass/fail, so there are no new speed numbers; the last ones are in the
  0.3.28 update above.
- What I learned about running Magnitude on this card went into its docs:
  [magnitudedev/magnitude#652](https://github.com/magnitudedev/magnitude/pull/652) (merged
  2026-12-17) adds an AMD-on-Linux section (RADV check) and troubleshooting for `nonfinite` and
  `device lost` errors.

## How this differs from other benchmarks

- **[LocalScore](https://github.com/cjpais/LocalScore)** and the llama.cpp scoreboards
  ([Vulkan #10879](https://github.com/ggml-org/llama.cpp/discussions/10879)) compare *hardware*
  on one engine and one fixed model. They're the place to look for raw GPU speed.
- This repo compares *engines* on the same hardware and the same files, and asks whether the
  result is useful: code quality, failures at long contexts, a coding agent, idle cost, heat.
- Magnitude's own comparisons with Ollama were measured on Apple Silicon and an NVIDIA DGX Spark.
  These numbers are from one old AMD laptop GPU and shouldn't be read as a verdict on Magnitude
  in general.

## Running it

Requirements: Python 3 (standard library only), Ollama and/or Magnitude running locally, OpenCode for the agent
phase, and preferably bubblewrap (`bwrap`) to sandbox model-written code (see below). Both engines must use the same GPU. `setup` lists the device Ollama used, read from its
log; on a machine with two GPUs, pin them with `GGML_VK_VISIBLE_DEVICES` (Ollama) and
`MESA_VK_DEVICE_SELECT` (Magnitude). In the run described here, Ollama picked the RX 560X on its
own and wasn't pinned.

```bash
python3 bench_engines.py init        # writes bench_config.json, edit the model IDs
python3 bench_engines.py setup       # read-only checks: GPUs, versions, health
python3 bench_engines.py baseline --cool-max-s 300
python3 bench_engines.py quick
python3 bench_engines.py ladder --no-stop --timeout 600
python3 bench_engines.py quality
python3 bench_engines.py quality --tasks hard --all-models
python3 bench_engines.py soak --model "Qwen3.5 4B"
python3 bench_engines.py agent
python3 bench_engines.py report      # writes bench-results/report.md
```

Or all phases in one go, with a suspend lock and an optional power-cap check:

```bash
EXPECTED_CAP_W=35 CFG=bench_config.json ./run-all.sh
```

## Add your results

Have a different GPU? A short, fixed profile makes results comparable across machines:

```bash
python3 bench_engines.py standard --pull     # ~30-45 min: Qwen3.5 4B on every engine that's running
python3 bench_engines.py standard --big      # optional: also the 35B MoE (needs ~11 GB free RAM, a 12 GB download)
python3 bench_engines.py submit --gpu-name "Radeon RX 560X (laptop)" --note "35 W power cap"
```

`standard` runs the 4B at 1.5k and 8k context (a fresh and a cached run each), all 16 coding
tasks, and a cold start plus 2 minutes of idle. `submit` prints a summary of medians and counts,
refuses to write it if it contains your username, hostname, a home path, an IP or an email
address, and saves it to `submissions/`. Check the file, then open a pull request that adds only
that file.

The coding tasks run the model's Python code on your machine, inside the strongest sandbox
available. With [bubblewrap](https://github.com/containers/bubblewrap) installed (`bwrap`, packaged
by most distributions), the code sees a read-only system and an empty home folder, can write only
to its temporary folder, and has no network. Without it, `unshare` still removes the network.
Every level limits memory (2 GB), CPU time and file size, and kills leftover processes on
timeout. The script prints which level it used; `BENCH_SANDBOX=bwrap|unshare|none` forces one.
The agent phase is different: OpenCode runs the model's shell commands itself, outside this
sandbox, so run that phase in a VM or container if that concerns you. On native Windows there is
no sandbox, only the timeout; use WSL2 (below).

A GitHub Action checks the pull request: the file must be new, named
`submissions/<name>.json`, pass the same privacy check and have plausible values and plain-text names; the check's
summary shows the leaderboard with your entry. After the merge, the action rebuilds
[LEADERBOARD.md](LEADERBOARD.md), so don't edit it yourself.

Temperature and power readings currently work on AMD GPUs under Linux only, so on other GPUs
there is no 90 °C safety stop. Speed and coding results work on any Linux machine with Ollama or
Magnitude, including WSL2.

### On Windows: use WSL2

The script reads hardware details from Linux (`/proc`, `/sys`) and doesn't run natively on
Windows yet: `submit` would refuse to write the file. Under WSL2 it works unchanged, and NVIDIA
GPUs are available there.

1. In PowerShell: `wsl --install` (installs Ubuntu; restart if asked), then open Ubuntu.
2. Check the GPU is visible: `nvidia-smi` should list your card. If it doesn't, update the
   Windows NVIDIA driver; don't install a Linux driver inside WSL.
3. **Quit Ollama for Windows** if you have it (tray icon > Quit). Otherwise two Ollama servers
   compete for port 11434 and the GPU.
4. Install Ollama inside Ubuntu: `curl -fsSL https://ollama.com/install.sh | sh`. Optionally
   Magnitude too (`curl -fsSL https://magnitude.dev/install.sh | sh`, then `magnitude serve`);
   it supports Linux with NVIDIA, though it hasn't been tested under WSL2 here. Without it, add
   `--skip-magnitude`.
5. Get the repo inside Ubuntu (not under `/mnt/c`, which is much slower), then run the
   standard profile:

```bash
sudo apt install -y git bubblewrap     # bubblewrap sandboxes the model-written code
git clone https://github.com/PalomoAn/low-vram-llm-bench && cd low-vram-llm-bench
python3 bench_engines.py standard --pull --big    # --big: the 35B too; ~15 GB of downloads in total
python3 bench_engines.py submit --gpu-name "RTX 4090"   # your card's exact model
```

Using a coding agent? Point it at [AGENTS.md](AGENTS.md): it lists the preflight checks, what
to ask before touching the system, and which failures are expected.

## Files

| File | Purpose |
|---|---|
| `bench_engines.py` | The benchmark suite |
| `bench_config.json` | Models, prior numbers, thresholds |
| `bench_config.nodl.json` | Same, limited to the models used here (including the 35B) |
| `bench_config.35b.json` | Only the 35B, for running it on its own |
| `run-all.sh` | Runs all phases with a suspend lock and an optional power-cap check |
| `heat-test.sh` | Full-load heat test used to choose the power cap |
| `lib-gpu.sh` | Finds the discrete AMD GPU (override with `GPU_CARD=cardN`) |
| `opencode-run` | Wrapper that gives OpenCode a clean, reproducible environment |
| `magnitude-repro.py` | Minimal reproduction of the Magnitude long-prompt failures |
| `moe-cache-bench.py` | llama-server configurations (MoE cache test): fresh prompts, speed, VRAM, RAM, temperature |
| `ollama-same-session.py` | The same prompts and measurements against Ollama, for a same-session comparison |
| `tests/` | Tests for the harness (no GPU needed): `python3 -m unittest discover -s tests` |
| `make_chart.py` | Draws `docs/decode-speed.svg` from a `results.jsonl` |
| `GUIDE.md` | Practical guide for 4 GB AMD laptop GPUs |
| `AGENTS.md` | Step-by-step instructions for reproducing the run with a coding agent |
| `submissions/`, `LEADERBOARD.md` | Results from other machines, and the table built from them |
| `.github/workflows/submissions.yml` | Checks submission pull requests; rebuilds the leaderboard after a merge |
| `.github/workflows/tests.yml` | Runs the tests on pull requests and pushes |
| `results/` | Report, raw data (including every coding answer) and metadata of the run described here |
| `LICENSE` | MIT |

## Lessons learned

- **Stabilize the conditions before measuring.** Until the heat problem was solved with a power
  cap, every engine comparison was noise.
- **Prefill and decode are different numbers.** On this card the real bottleneck is reading long
  prompts, not generating. Reporting only tokens per second hides it.
- **Look at the output, not just the numbers.** The thinking-token bug showed up as empty answers
  and an implausible gap between two speed figures.
- **Caches flatter results.** Repeating a prompt makes time to first token look tiny; the cold run
  has to be reported separately.
- **Question the first explanation.** Magnitude's failures looked like heat; the kernel log
  showed driver timeouts, even at 78 °C and even during successful requests.
- **Failures are results** when they're reproducible and explained. They became two bug reports ([#395](https://github.com/magnitudedev/magnitude/issues/395), [#396](https://github.com/magnitudedev/magnitude/issues/396)).
- **Test the assumption, not just the hypothesis.** I assumed Ollama couldn't run the 35B on
  4 GB and almost wrote that down as a finding. Running it anyway turned the conclusion around.
- **Easy tests hide differences.** Three models scored 8–10 on the basic tasks; the hard set was
  needed to show what the bigger model is for.
- **A timeout on silence isn't a timeout.** A stuck request with keep-alive messages hung for
  22 minutes until the whole request got a time limit.
- **Make restarts cheap.** Append-only results, `--resume` and a backup before every cleanup
  made five attempts in one day survivable.

## Limitations

- One machine, one GPU. Polaris is old, and newer cards may behave very differently on Magnitude.
- One attempt per coding task, 16 tasks in total. Small differences are noise.
- The 35B runs at 2-bit (UD-IQ2_M), the only size that fits in this machine's RAM. Larger
  quantizations would likely do better on both engines.
- The coding agent wasn't tested with the 35B; OpenCode's ~7k-token prompts would take minutes
  per step on this card.
- Measured at a 35 W power cap; see the method section.

## Next

- llama.cpp's `llama-server` with the MoE cache as a full third engine (quality, soak, agent);
  so far it was only measured for speed.
- LM Studio, if there's interest.
