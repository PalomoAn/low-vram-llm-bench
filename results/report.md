# Magnitude vs Ollama — benchmark report

_Generated 2026-12-07 14:42. GPU target: RX 560X 4 GB (`dgpu`)._

## Measurement conditions

| | |
|---|---|
| recorded | 2026-12-06T18:50:10 |
| gpu_power_cap_w | 35 |
| gpu_power_cap_default_w | 60 |
| why_cap | stock 60 W reaches the 90 C abort threshold within ~30 s of full load; 35 W peaks ~78 C |
| thinking | off (Ollama think=false, Magnitude reasoning_effort=none; LFM2.5 on Magnitude cannot disable it, flagged via reasoning_chunks) |
| downloads | none; models not on disk removed via bench_config.nodl.json |
| note | absolute numbers are not directly comparable with ollama/ollama#20114 (measured at 60 W) |
| rows where the model reasoned anyway | 9 (decode includes reasoning tokens): `ladder|dgpu|magnitude|LFM2.5 8B-A1B|1536|1`, `ladder|dgpu|magnitude|LFM2.5 8B-A1B|1536|2`, `ladder|dgpu|magnitude|LFM2.5 8B-A1B|1536|3`, `ladder|dgpu|magnitude|LFM2.5 8B-A1B|4096|1`, `ladder|dgpu|magnitude|LFM2.5 8B-A1B|4096|2`, `ladder|dgpu|magnitude|LFM2.5 8B-A1B|4096|3`, `ladder|dgpu|magnitude|LFM2.5 8B-A1B|1536|nodrafter|1`, `ladder|dgpu|magnitude|LFM2.5 8B-A1B|1536|nodrafter|2` … |

## Setup

| | |
|---|---|
| OS | Fedora Linux 44 (Workstation Edition) |
| kernel | 7.3.3-200.fc44.x86_64 |
| CPU | AMD Ryzen 5 2500U with Radeon Vega Mobile Gfx |
| RAM | 14Gi |
| AMD GPU 0000:01:00.0 | Advanced Micro Devices, Inc. [AMD/ATI] Baffin [Radeon RX 460/560D / Pro 450/455/460/555/555X/560/560X] (rev c0) / VRAM 4096 MiB / /sys/class/drm/card1/device |
| AMD GPU 0000:04:00.0 | Advanced Micro Devices, Inc. [AMD/ATI] Raven Ridge [Radeon Vega Series / Radeon Vega Mobile Series] (rev c4) / VRAM 1024 MiB / /sys/class/drm/card2/device |
| sampling card | /sys/class/drm/card1/device (gpu.card = 'dgpu') |
| vulkaninfo | missing -> sudo dnf install vulkan-tools mesa-vulkan-drivers |
| version ollama | ollama version is 0.40.19 |
| version magnitude | 0.3.19 |
| version kernel | 7.3.3-200.fc44.x86_64 |
| version mesa | mesa-vulkan-drivers-26.2.6-1.fc44.x86_64<br>mesa-vulkan-drivers-26.2.6-1.fc44.i686 |
| ollama API | up |
| magnitude API | up |
| ollama service env | Environment=PATH=(redacted) |
| ollama GPU pinning | not pinned in the unit env (see the device Ollama actually used below) |
| ollama devices used (log) | Vulkan0 (AMD Radeon RX Graphics (RADV POLARIS11)) |
| journal readable | yes |
| magnitude config | mentions update setting: autoDownloadUpdates |
| magnitude hardware | AMD Ryzen 5 2500U with Radeon Vega Mobile Gfx<br>  Linux · x86-64 · CPU inference on 4 cores, 8 logical CPUs<br>  15 GB system memory<br><br>AMD Radeon RX Graphics (RADV POLARIS11)<br>  3.8 GB VRAM · Vulkan acceleration · in use<br><br>Memory<br>  System memory<br>  6.1 GB / 15 GB used<br>  Free          8.4 GB<br>  AMD Radeon RX Graphics (RADV POLARIS11) · GPU 1<br>  Current memory usage is unavailable.<br><br>Current model<br>  None |
| opencode | 1.19.6 |
| docker | readable |

## Phase 1 — baseline (reproducing previous PR results)

| Model / quant | ctx | Engine / config | Layers on GPU | Server tok/s | Client decode tok/s | TTFT (s) | Peak VRAM (MiB) | Previous tok/s | Δ vs previous | Check |
|---|---|---|---|---|---|---|---|---|---|---|
| qwen2.5-coder 7B Q3_K_M | 2048 | ollama / default | 23/29 (was 23/29) | 8.9 | 8.9 | 0.12 | 3056 | 8.9 | +0.3% | PASS |
| qwen2.5-coder 7B Q3_K_M | 2048 | ollama / num_gpu99 | 29/29 (was 29/29) | 10.5 | 10.5 | 0.09 | 3684 | 13.3 | -20.8% | WARN |
| qwen2.5-coder 7B Q3_K_M | 4096 | ollama / default | 22/29 (was 22/29) | 8.8 | 8.7 | 0.13 | 3036 | 8.5 | +2.9% | PASS |
| qwen2.5-coder 7B Q3_K_M | 4096 | ollama / num_gpu99 | 29/29 (was 29/29) | 10.5 | 10.4 | 0.09 | 3799 | 13.1 | -19.9% | WARN |
| qwen2.5-coder 7B Q3_K_M | 8192 | ollama / default | 21/29 (was 21/29) | 7.7 | 7.6 | 0.15 | 3071 | 8.0 | -4.2% | PASS |
| qwen2.5-coder 7B Q3_K_M | 8192 | ollama / num_gpu99 | 29/29 (was 29/29) | 10.5 | 10.4 | 0.09 | 4027 | 13.0 | -19.3% | WARN |
| qwen2.5-coder 7B Q3_K_M | auto | **magnitude** | see placement | — | — | — | — | — | — | FAILED: HTTP 404 {"error":{"message":"Qwen/Qwen2.5-Coder-7B-Instruct-GGUF:Q3_K_M |
| qwen2.5-coder 7B Q4_K_M | 2048 | ollama / default | 18/29 (was 18/29) | 8.2 | 8.2 | 0.13 | 2972 | 7.9 | +4.4% | PASS |
| qwen2.5-coder 7B Q4_K_M | 2048 | ollama / num_gpu99 | 29/29 | 6.5 | 6.5 | 0.24 | 4019 | — | — | — |
| qwen2.5-coder 7B Q4_K_M | auto | **magnitude** | see placement | — | — | — | — | — | — | FAILED: HTTP 404 {"error":{"message":"Qwen/Qwen2.5-Coder-7B-Instruct-GGUF:Q4_K_M |
| Qwen3.5 4B UD-IQ3_XXS | 2048 | ollama / default | 33/33 | 18.6 | 18.4 | 0.25 | 2938 | — | — | — |
| Qwen3.5 4B UD-IQ3_XXS | 2048 | ollama / num_gpu99 | 33/33 | 18.6 | 18.4 | 0.25 | 2938 | — | — | — |
| Qwen3.5 4B UD-IQ3_XXS | 4096 | ollama / default | 33/33 | 18.6 | 18.4 | 0.25 | 3004 | — | — | — |
| Qwen3.5 4B UD-IQ3_XXS | 4096 | ollama / num_gpu99 | 33/33 | 18.5 | 18.4 | 0.25 | 3004 | — | — | — |
| Qwen3.5 4B UD-IQ3_XXS | 8192 | ollama / default | 33/33 | 18.6 | 18.4 | 0.21 | 3223 | — | — | — |
| Qwen3.5 4B UD-IQ3_XXS | 8192 | ollama / num_gpu99 | 33/33 | 18.5 | 18.4 | 0.25 | 3223 | — | — | — |
| Qwen3.5 4B UD-IQ3_XXS | auto | **magnitude** | see placement | — | 13.0 | 4.27 | 2465 | — | — |  |
| | | **Magnitude vs best Ollama (num_gpu99 @ ctx 2048)** | | | **0.70x** | | | | | |

_Server tok/s = Ollama eval_count / eval_duration (same metric as `ollama run --verbose`). Client decode = (tokens − 1) / time after first token; it's the only metric Magnitude exposes. Check = PASS if within ±5% of the previously posted number._

<details><summary>Device placement</summary>

`ollama_qwen2.5-coder 7B Q3_K_M`
```
NAME                                ID              SIZE      PROCESSOR          CONTEXT    RUNNER      UNTIL              
qwen2.5-coder:7b-instruct-q3_K_M    bb739a02927e    4.5 GB    29%/71% CPU/GPU    8192       llamacpp    4 minutes from now
```
`ollama_qwen2.5-coder 7B Q4_K_M`
```
NAME                                ID              SIZE      PROCESSOR    CONTEXT    RUNNER      UNTIL              
qwen2.5-coder:7b-instruct-q4_K_M    dae161e27b0e    4.6 GB    100% GPU     2048       llamacpp    4 minutes from now
```
`ollama_Qwen3.5 4B UD-IQ3_XXS`
```
NAME                                        ID              SIZE      PROCESSOR    CONTEXT    RUNNER      UNTIL              
hf.co/unsloth/Qwen3.5-4B-GGUF:UD-IQ3_XXS    7969197ed7d7    2.7 GB    100% GPU     8192       llamacpp    4 minutes from now
```
`magnitude_Qwen3.5 4B UD-IQ3_XXS`
```
Magnitude service
  Runtime         Ready
  Owner           Headless
  Version         0.3.19
  Address         127.0.0.1:10100
  Active model    Qwen3.5 4B (UD-IQ3_XXS)

  On this computer:   http://127.0.0.1:10100
  Only this computer can reach it. To use it from other devices, turn on network access in the browser app
  (http://127.0.0.1:10100, Settings → Network), or set "network": { "enabled": true } in ~/.magnitude/config.json and restart.
  Or reach it through an SSH tunnel: ssh -N -L 10100:127.0.0.1:10100 <you>@<this machine>

Qwen3.5 4B (UD-IQ3_XXS)
  Model ID             hf:unsloth/Qwen3.5-4B-GGUF/Qwen3.5-4B-UD-IQ3_XXS.gguf
  Quant                3-bit unsloth UD-IQ3_XXS
  Size                 2.62 GB
  Source               Hugging Face · unsloth/Qwen3.5-4B-GGUF
  Variant of           Qwen3.5 4B (hf:unsloth/Qwen3.5-4B-MTP-GGUF/Qwen3.5-4B-UD-Q4_K_XL.gguf)
  Drafter              Off - this model fits this computer only without it
  License              apache-2.0
  Installation         Installed
  Runtime              Ready
  Prompt group places  1 of 1
  Memory               5.2 GB
  Speed                ~10 tok/s
  Breakdown            Weights 2.7 GB · 32K context 852.3 MB · Overhead 1.6 GB (full 256K doesn’t fit)
  Context              32K of 256K

Placement - Fits in GPU
  GPU  2.6 GB

Estimated decode speed
  25K context           ~11 tok/s
  32K context (served)  ~10 tok/s

DRAFTER                            SIZE    VERDICT         NOTE                    USE
  Magnitude DFlash for Qwen3.5 4B  685 MB  Works · DFlash  Trained for Qwen3.5 4B  magnitudedev/Qwen3.5-4B-DFlash-GGUF/Qwen3.5-4B-DFlash-Q8_0.gguf
* None                             —       —               Run without a drafter   none

Change: magnitude models drafter hf:unsloth/Qwen3.5-4B-GGUF/Qwen3.5-4B-UD-IQ3_XXS.gguf <auto | none | drafter>
```
</details>

## Phase 2 — quick wins

| Engine | Prefix 1st TTFT (s) | Prefix 2nd TTFT (s) | Cache speedup | Deterministic (3 runs) | x1 tok/s | x2 total tok/s | x3 total tok/s |
|---|---|---|---|---|---|---|---|
| ollama | 42.06 | 0.27 | 155.80x | yes | 15.7 | 16.1 | 16.1 |
| magnitude | — | — | —x | yes | 7.3 | 8.3 | 7.9 |

Magnitude vs Ollama output at temperature 0: **different** (expected: even with the same GGUF, the engines use different kernels and sampling code, so only each engine's own runs should match; check output quality in Phase 4)

**NO-GO** — Magnitude vs Ollama: single-request speed: -54%, 3-request throughput: -51%. (GO = ≥15% better on at least one.)

## Phase 3 — model ladder (usable = TTFT ≤ 5.0 s and decode ≥ 8.0 tok/s at 1536 ctx)

_Each cell: TTFT for a fresh prompt (cold) / TTFT when the same prompt was already processed (cached) / decode tok/s. Runs repeat the same prompt, so only the first successful run per context pays the full prefill. **Usable, fresh** judges the cold TTFT (a new question); **usable, follow-up** judges the cached TTFT (a later turn in the same conversation). Phase 4 picked its models with the follow-up verdict._

| GPU | Model | Engine | cold / cached TTFT, decode @1536 | cold / cached TTFT, decode @4096 | cold / cached TTFT, decode @8192 | Peak VRAM/GTT (MiB) | Peak swap (MiB) | Max CPU/GPU °C | Usable, fresh | Usable, follow-up |
|---|---|---|---|---|---|---|---|---|---|---|
| dgpu | Qwen2.5-Coder 3B | ollama | 16.06 / 0.10 s, 25.7 (1473 tok) | 41.25 / 0.13 s, 24.5 (3921 tok) | 84.84 / 0.20 s, 22.7 (7684 tok) | 2430/306 | 2465 | 68/77 | ❌ | ✅ |
| dgpu | Qwen3.5 4B | ollama | 20.31 / 0.23 s, 18.0 (1588 tok) | 48.95 / 0.27 s, 17.5 (4257 tok) | 89.01 / 0.31 s, 16.8 (8358 tok) | 3257/477 | 2440 | 65/77 | ❌ | ✅ |
| dgpu | Qwen3.5 4B | magnitude | 75.31 / 0.10 s, 12.9 (1588 tok) | 259.63 / 0.13 s, 12.3 (4257 tok), 1/3 failed | 518.02 / 0.16 s, 11.6 (8358 tok), 1/3 failed | 2667/151 | 2595 | 71/77 | ❌ | ✅ |
| dgpu | Qwen2.5-Coder 7B Q4_K_M | ollama | 37.82 / 0.18 s, 7.7 (1473 tok) | 89.32 / 0.28 s, 5.4 (3921 tok) | 189.38 / 0.45 s, 3.3 (7684 tok) | 3091/474 | 2698 | 77/74 | ❌ | ❌ |
| dgpu | LFM2.5 8B-A1B | magnitude | 42.86 / 0.36 s, 18.8 (1507 tok) | 113.89 / 0.37 s, 17.6 (3955 tok) | failed (3/3) | 3798/5483 | 2329 | 68/75 | ❌ | ✅ |
| dgpu | Qwen3.6 35B-A3B | ollama | 47.24 / 0.47 s, 9.6 (1588 tok) | 100.38 / 0.50 s, 8.9 (4257 tok) | 187.27 / 0.51 s, 9.0 (8358 tok) | 3052/333 | 1523 | 79/75 | ❌ | ✅ |
| dgpu | Qwen3.6 35B-A3B | magnitude | 91.05 / 0.28 s, 5.8 (1588 tok) | failed (1/1) | — | 3831/7418 | 1340 | 72/74 | ❌ | ❌ |

**Drafter (speculative decoding) on vs off, Magnitude:**

| GPU | Model | Decode with drafter | Decode without | Gain |
|---|---|---|---|---|
| dgpu | LFM2.5 8B-A1B | 18.8 | 17.5 | +7.4% |
| dgpu | Qwen3.5 4B | 12.9 | 13.0 | -0.4% |

## Phase 4 — quality (coding tasks, hidden tests)

Basic set: 10 short functions. Hard set: 6 tasks with more edge cases (`--tasks hard`). One attempt per task, so a one-task difference is within noise.

| Model | Engine | Basic | Hard | Failed tasks |
|---|---|---|---|---|
| Qwen2.5-Coder 3B | ollama | **7/10** | **0/6** | parse_duration (ValueError: invalid literal for int() wi), is_balanced (SyntaxError: closing parenthesis ']' doe), top_k_words (AssertionError), eval_expr (IndexError: pop from empty list), topo_sort (KeyError: 'a'), wrap_text (AssertionError), parse_csv_line (timeout), RateLimiter (AssertionError), semver_sort (AssertionError) |
| Qwen3.5 4B | ollama | **9/10** | **1/6** | parse_duration (AssertionError), eval_expr (SyntaxError: invalid syntax), wrap_text (AssertionError), parse_csv_line (AssertionError), RateLimiter (AssertionError), semver_sort (AssertionError) |
| Qwen3.5 4B | magnitude | **8/10** | **1/6** | parse_duration (ValueError: invalid literal for int() wi), roman_to_int (AssertionError), eval_expr (SyntaxError: invalid syntax), wrap_text (AssertionError), parse_csv_line (AssertionError), RateLimiter (AssertionError), semver_sort (AssertionError) |
| Qwen2.5-Coder 7B Q4_K_M | ollama | — | **0/6** | eval_expr (AssertionError), topo_sort (KeyError: 'a'), wrap_text (AssertionError), parse_csv_line (AssertionError), RateLimiter (AssertionError), semver_sort (TypeError: sort() got an unexpected keyw) |
| LFM2.5 8B-A1B | magnitude | **8/10** | **2/6** | top_k_words (NameError: name 'Counter' is not defined), LRUCache (NameError: name 'LRUCache' is not define), eval_expr (NameError: name 'eval_expr' is not defin), wrap_text (AssertionError), parse_csv_line (NameError: name 'parse_csv_line' is not ), semver_sort (NameError: name 'semver_sort' is not def) |
| Qwen3.6 35B-A3B | ollama | **10/10** | **6/6** | — |
| Qwen3.6 35B-A3B | magnitude | **10/10** | **4/6** | eval_expr (IndentationError: unexpected indent), semver_sort (TypeError: '<' not supported between ins) |

## Phase 5 — real conditions

| Model | Engine | Cold start TTFT (s) | Idle CPU % | Idle RSS (MB) | Soak runs | Decode first→last 10% | RSS start→end (MB) | Max CPU/GPU °C | Errors | Docker restarts / OOM | Outbound conns |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Qwen3.5 4B | ollama | 9.74 | 0.01 | 732 | 497 | 18.5 → 18.4 | 732 → 838 | 68/80 | 0 | 0 restarts, 0 OOM | 0 |
| Qwen3.5 4B | magnitude | 56.44 | 8.25 | 1178 | 369 | 13.0 → 13.1 | 1319 → 1314 | 62/75 | 0 | 0 restarts, 0 OOM | 0 |
| Qwen3.6 35B-A3B | ollama | 22.24 | 0.02 | 10942 | 47 | 9.5 → 10.1 | 10935 → 10434 | 78/76 | 0 | 0 restarts, 0 OOM | 0 |
| Qwen3.6 35B-A3B | magnitude | 105.41 | 9.86 | 1250 | 31 | 8.0 → 7.9 | 1275 → 1292 | 70/73 | 0 | 0 restarts, 0 OOM | 0 |

## Phase 6 — coding agent (OpenCode)

_OpenCode: 1.19.6 (config schema v1). Each attempt starts from a fresh copy of the task repo; pass = the task's tests pass afterwards and the test file is untouched. Step TTFT comes from a local proxy between OpenCode and the engine, so it's measured the same way for both._

| Model | Engine | Task | Passed | Median time (s) | Median steps | Step-1 TTFT (s) | Later-step TTFT (s) | Failures |
|---|---|---|---|---|---|---|---|---|
| Qwen3.5 4B | ollama | off_by_one | **3/3** | 56 | 7 | 12.11 | 4.09 | — |
| Qwen3.5 4B | ollama | missing_function | **0/3** | 658 | 103 | 11.91 | 5.87 | AssertionError; ImportError: cannot import name 'title_case' from ; NotImplementedError |
| Qwen3.5 4B | ollama | rename_across_files | **3/3** | 73 | 11 | 11.07 | 4.95 | — |
| Qwen3.5 4B | ollama | parser_bug | **2/3** | 54 | 7 | 10.52 | 13.97 | AssertionError |
| Qwen3.5 4B | magnitude | off_by_one | **0/3** | 403 | 6 | 382.13 | — | AssertionError |
| Qwen3.5 4B | magnitude | missing_function | **0/3** | 91 | 6 | — | — | NotImplementedError |
| Qwen3.5 4B | magnitude | rename_across_files | **0/3** | 91 | 6 | — | — | AssertionError: old name still exists |
| Qwen3.5 4B | magnitude | parser_bug | **0/3** | 95 | 6 | — | — | ValueError: not enough values to unpack (expected  |

**Totals:**

- Qwen3.5 4B on **ollama**: 8/12 passed, median 99 s per attempt, median step TTFT 5.90 s
- Qwen3.5 4B on **magnitude**: 0/12 passed, median 94 s per attempt, median step TTFT 382.13 s

_Later-step TTFT much lower than step-1 TTFT means the engine is reusing the cached prompt prefix between agent steps. Logs: `agent-logs/`._

## Verdict

_Only models that pass the usability check (decode and TTFT thresholds at the first ladder context) are considered here; a model that scores higher but fails that check doesn't appear._

- **ollama:** Qwen3.6 35B-A3B — 16/16 quality tasks
- **magnitude:** LFM2.5 8B-A1B — 10/16 quality tasks

**No** — Magnitude did not enable a better model than tuned Ollama on this machine.

<details><summary>All runs (from results.jsonl)</summary>

| Key | Status | TTFT | Decode | Server | Tokens | Prompt tok | Layers | VRAM | GTT | CPU °C | GPU °C |
|---|---|---|---|---|---|---|---|---|---|---|---|
| baseline|magnitude|qwen2.5-coder 7B Q3_K_M|auto|default|1 | failed: HTTP 404 {"error":{"message":"Qwen/Qwen2.5 | — | — | — | — | — | — | — | — | — | — |
| baseline|magnitude|qwen2.5-coder 7B Q4_K_M|auto|default|1 | failed: HTTP 404 {"error":{"message":"Qwen/Qwen2.5 | — | — | — | — | — | — | — | — | — | — |
| baseline|ollama|qwen2.5-coder 7B Q3_K_M|2048|num_gpu99|1 | ok | 0.09 | 10.6 | 10.6 | 253 | 57 | 29/29 | 3684 | 466 | 55 | 75 |
| baseline|ollama|qwen2.5-coder 7B Q3_K_M|2048|num_gpu99|2 | ok | 0.12 | 10.5 | 10.5 | 253 | 57 | 29/29 | 3684 | 466 | 51 | 76 |
| baseline|ollama|qwen2.5-coder 7B Q3_K_M|2048|num_gpu99|3 | ok | 0.09 | 10.5 | 10.6 | 253 | 57 | 29/29 | 3684 | 466 | 57 | 77 |
| baseline|ollama|qwen2.5-coder 7B Q3_K_M|2048|num_gpu99|4 | ok | 0.09 | 10.5 | 10.5 | 253 | 57 | 29/29 | 3684 | 466 | 54 | 78 |
| baseline|ollama|qwen2.5-coder 7B Q3_K_M|2048|num_gpu99|5 | ok | 0.09 | 10.5 | 10.5 | 253 | 57 | 29/29 | 3684 | 466 | 51 | 78 |
| baseline|ollama|qwen2.5-coder 7B Q3_K_M|4096|num_gpu99|1 | ok | 0.09 | 10.5 | 10.5 | 253 | 57 | 29/29 | 3799 | 468 | 65 | 79 |
| baseline|ollama|qwen2.5-coder 7B Q3_K_M|4096|num_gpu99|2 | ok | 0.12 | 10.4 | 10.5 | 253 | 57 | 29/29 | 3799 | 468 | 59 | 79 |
| baseline|ollama|qwen2.5-coder 7B Q3_K_M|4096|num_gpu99|3 | ok | 0.09 | 10.5 | 10.5 | 253 | 57 | 29/29 | 3799 | 468 | 54 | 78 |
| baseline|ollama|qwen2.5-coder 7B Q3_K_M|4096|num_gpu99|4 | ok | 0.09 | 10.4 | 10.5 | 253 | 57 | 29/29 | 3799 | 468 | 51 | 79 |
| baseline|ollama|qwen2.5-coder 7B Q3_K_M|4096|num_gpu99|5 | ok | 0.09 | 10.4 | 10.5 | 253 | 57 | 29/29 | 3799 | 468 | 52 | 79 |
| baseline|ollama|qwen2.5-coder 7B Q3_K_M|8192|num_gpu99|1 | ok | 0.09 | 10.4 | 10.5 | 253 | 57 | 29/29 | 4027 | 472 | 60 | 79 |
| baseline|ollama|qwen2.5-coder 7B Q3_K_M|8192|num_gpu99|2 | ok | 0.12 | 10.4 | 10.5 | 253 | 57 | 29/29 | 4027 | 472 | 60 | 79 |
| baseline|ollama|qwen2.5-coder 7B Q3_K_M|8192|num_gpu99|3 | ok | 0.09 | 10.4 | 10.5 | 253 | 57 | 29/29 | 4027 | 472 | 52 | 79 |
| baseline|ollama|qwen2.5-coder 7B Q3_K_M|8192|num_gpu99|4 | ok | 0.09 | 10.4 | 10.5 | 253 | 57 | 29/29 | 4027 | 472 | 59 | 79 |
| baseline|ollama|qwen2.5-coder 7B Q3_K_M|8192|num_gpu99|5 | ok | 0.09 | 10.4 | 10.5 | 253 | 57 | 29/29 | 4027 | 472 | 60 | 79 |
| baseline|magnitude|qwen2.5-coder 7B Q3_K_M|auto|default|1 | failed: HTTP 404 {"error":{"message":"Qwen/Qwen2.5 | — | — | — | — | — | — | — | — | — | — |
| baseline|ollama|qwen2.5-coder 7B Q4_K_M|2048|num_gpu99|2 | ok | 0.28 | 6.5 | 6.6 | 248 | 57 | 29/29 | 4019 | 898 | 52 | 78 |
| baseline|ollama|qwen2.5-coder 7B Q4_K_M|2048|num_gpu99|4 | ok | 0.17 | 6.5 | 6.5 | 248 | 57 | 29/29 | 4019 | 898 | 61 | 78 |
| baseline|magnitude|qwen2.5-coder 7B Q4_K_M|auto|default|1 | failed: HTTP 404 {"error":{"message":"Qwen/Qwen2.5 | — | — | — | — | — | — | — | — | — | — |
| baseline|ollama|qwen2.5-coder 7B Q3_K_M|2048|default|1 | ok | 0.12 | 8.8 | 8.9 | 253 | 57 | 23/29 | 3056 | 466 | 73 | 72 |
| baseline|ollama|qwen2.5-coder 7B Q3_K_M|2048|default|2 | ok | 0.15 | 8.8 | 8.8 | 253 | 57 | 23/29 | 3056 | 466 | 75 | 73 |
| baseline|ollama|qwen2.5-coder 7B Q3_K_M|2048|default|3 | ok | 0.12 | 8.9 | 8.9 | 253 | 57 | 23/29 | 3056 | 466 | 75 | 74 |
| baseline|ollama|qwen2.5-coder 7B Q3_K_M|2048|default|4 | ok | 0.12 | 9.0 | 9.0 | 253 | 57 | 23/29 | 3056 | 466 | 75 | 74 |
| baseline|ollama|qwen2.5-coder 7B Q3_K_M|2048|default|5 | ok | 0.12 | 9.0 | 9.0 | 253 | 57 | 23/29 | 3056 | 466 | 78 | 74 |
| baseline|ollama|qwen2.5-coder 7B Q3_K_M|4096|default|1 | ok | 0.12 | 8.7 | 8.8 | 248 | 57 | 22/29 | 3036 | 468 | 75 | 75 |
| baseline|ollama|qwen2.5-coder 7B Q3_K_M|4096|default|2 | ok | 0.15 | 8.9 | 8.9 | 248 | 57 | 22/29 | 3036 | 468 | 77 | 75 |
| baseline|ollama|qwen2.5-coder 7B Q3_K_M|4096|default|3 | ok | 0.12 | 9.0 | 9.0 | 248 | 57 | 22/29 | 3036 | 468 | 76 | 75 |
| baseline|ollama|qwen2.5-coder 7B Q3_K_M|4096|default|4 | ok | 0.13 | 8.6 | 8.7 | 248 | 57 | 22/29 | 3036 | 468 | 74 | 75 |
| baseline|ollama|qwen2.5-coder 7B Q3_K_M|4096|default|5 | ok | 0.14 | 8.2 | 8.2 | 248 | 57 | 22/29 | 3036 | 468 | 74 | 75 |
| baseline|ollama|qwen2.5-coder 7B Q3_K_M|8192|default|1 | ok | 0.12 | 8.7 | 8.7 | 248 | 57 | 21/29 | 3071 | 472 | 76 | 75 |
| baseline|ollama|qwen2.5-coder 7B Q3_K_M|8192|default|2 | ok | 0.15 | 8.1 | 8.1 | 248 | 57 | 21/29 | 3071 | 472 | 74 | 75 |
| baseline|ollama|qwen2.5-coder 7B Q3_K_M|8192|default|3 | ok | 0.17 | 7.3 | 7.3 | 248 | 57 | 21/29 | 3071 | 472 | 57 | 74 |
| baseline|ollama|qwen2.5-coder 7B Q3_K_M|8192|default|4 | ok | 0.16 | 7.5 | 7.5 | 248 | 57 | 21/29 | 3071 | 472 | 56 | 74 |
| baseline|ollama|qwen2.5-coder 7B Q3_K_M|8192|default|5 | ok | 0.14 | 7.6 | 7.7 | 248 | 57 | 21/29 | 3071 | 472 | 56 | 74 |
| baseline|magnitude|qwen2.5-coder 7B Q3_K_M|auto|default|1 | failed: HTTP 404 {"error":{"message":"Qwen/Qwen2.5 | — | — | — | — | — | — | — | — | — | — |
| baseline|ollama|qwen2.5-coder 7B Q4_K_M|2048|default|1 | ok | 0.13 | 8.4 | 8.4 | 248 | 57 | 18/29 | 2972 | 466 | 78 | 74 |
| baseline|ollama|qwen2.5-coder 7B Q4_K_M|2048|default|2 | ok | 0.16 | 8.2 | 8.2 | 248 | 57 | 18/29 | 2972 | 466 | 80 | 74 |
| baseline|ollama|qwen2.5-coder 7B Q4_K_M|2048|default|3 | ok | 0.13 | 8.0 | 8.1 | 248 | 57 | 18/29 | 2972 | 466 | 81 | 75 |
| baseline|ollama|qwen2.5-coder 7B Q4_K_M|2048|default|4 | ok | 0.13 | 8.4 | 8.5 | 248 | 57 | 18/29 | 2972 | 466 | 78 | 74 |
| baseline|ollama|qwen2.5-coder 7B Q4_K_M|2048|default|5 | ok | 0.13 | 8.2 | 8.2 | 248 | 57 | 18/29 | 2972 | 466 | 77 | 75 |
| baseline|ollama|qwen2.5-coder 7B Q4_K_M|2048|num_gpu99|1 | ok | 0.23 | 6.5 | 6.5 | 248 | 57 | 29/29 | 4019 | 898 | 60 | 77 |
| baseline|ollama|qwen2.5-coder 7B Q4_K_M|2048|num_gpu99|3 | ok | 0.28 | 6.7 | 6.8 | 248 | 57 | 29/29 | 4019 | 898 | 62 | 77 |
| baseline|ollama|qwen2.5-coder 7B Q4_K_M|2048|num_gpu99|5 | ok | 0.24 | 6.2 | 6.2 | 248 | 57 | 29/29 | 4019 | 898 | 52 | 77 |
| baseline|magnitude|qwen2.5-coder 7B Q4_K_M|auto|default|1 | failed: HTTP 404 {"error":{"message":"Qwen/Qwen2.5 | — | — | — | — | — | — | — | — | — | — |
| baseline|ollama|Qwen3.5 4B UD-IQ3_XXS|2048|default|1 | ok | 0.25 | 18.4 | 18.6 | 111 | 40 | 33/33 | 2938 | 449 | 48 | 74 |
| baseline|ollama|Qwen3.5 4B UD-IQ3_XXS|2048|default|2 | ok | 0.26 | 18.5 | 18.6 | 111 | 40 | 33/33 | 2938 | 449 | 50 | 75 |
| baseline|ollama|Qwen3.5 4B UD-IQ3_XXS|2048|default|3 | ok | 0.20 | 18.3 | 18.5 | 111 | 40 | 33/33 | 2938 | 449 | 60 | 76 |
| baseline|ollama|Qwen3.5 4B UD-IQ3_XXS|2048|default|4 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 2938 | 449 | 52 | 77 |
| baseline|ollama|Qwen3.5 4B UD-IQ3_XXS|2048|default|5 | ok | 0.25 | 18.4 | 18.6 | 111 | 40 | 33/33 | 2938 | 449 | 51 | 76 |
| baseline|ollama|Qwen3.5 4B UD-IQ3_XXS|2048|num_gpu99|1 | ok | 0.25 | 18.3 | 18.5 | 111 | 40 | 33/33 | 2938 | 449 | 50 | 76 |
| baseline|ollama|Qwen3.5 4B UD-IQ3_XXS|2048|num_gpu99|2 | ok | 0.26 | 18.4 | 18.6 | 111 | 40 | 33/33 | 2938 | 449 | 61 | 77 |
| baseline|ollama|Qwen3.5 4B UD-IQ3_XXS|2048|num_gpu99|3 | ok | 0.24 | 18.4 | 18.6 | 111 | 40 | 33/33 | 2938 | 449 | 58 | 78 |
| baseline|ollama|Qwen3.5 4B UD-IQ3_XXS|2048|num_gpu99|4 | ok | 0.25 | 18.3 | 18.5 | 111 | 40 | 33/33 | 2938 | 449 | 51 | 77 |
| baseline|ollama|Qwen3.5 4B UD-IQ3_XXS|2048|num_gpu99|5 | ok | 0.21 | 18.5 | 18.6 | 111 | 40 | 33/33 | 2938 | 449 | 52 | 76 |
| baseline|ollama|Qwen3.5 4B UD-IQ3_XXS|4096|default|1 | ok | 0.26 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 61 | 76 |
| baseline|ollama|Qwen3.5 4B UD-IQ3_XXS|4096|default|2 | ok | 0.26 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 62 | 77 |
| baseline|ollama|Qwen3.5 4B UD-IQ3_XXS|4096|default|3 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 78 |
| baseline|ollama|Qwen3.5 4B UD-IQ3_XXS|4096|default|4 | ok | 0.25 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 55 | 77 |
| baseline|ollama|Qwen3.5 4B UD-IQ3_XXS|4096|default|5 | ok | 0.21 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 52 | 76 |
| baseline|ollama|Qwen3.5 4B UD-IQ3_XXS|4096|num_gpu99|1 | ok | 0.25 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 51 | 76 |
| baseline|ollama|Qwen3.5 4B UD-IQ3_XXS|4096|num_gpu99|2 | ok | 0.26 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 52 | 77 |
| baseline|ollama|Qwen3.5 4B UD-IQ3_XXS|4096|num_gpu99|3 | ok | 0.25 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 51 | 76 |
| baseline|ollama|Qwen3.5 4B UD-IQ3_XXS|4096|num_gpu99|4 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 52 | 77 |
| baseline|ollama|Qwen3.5 4B UD-IQ3_XXS|4096|num_gpu99|5 | ok | 0.22 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 52 | 78 |
| baseline|ollama|Qwen3.5 4B UD-IQ3_XXS|8192|default|1 | ok | 0.21 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3223 | 483 | 61 | 76 |
| baseline|ollama|Qwen3.5 4B UD-IQ3_XXS|8192|default|2 | ok | 0.26 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3223 | 483 | 62 | 77 |
| baseline|ollama|Qwen3.5 4B UD-IQ3_XXS|8192|default|3 | ok | 0.21 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3223 | 483 | 56 | 78 |
| baseline|ollama|Qwen3.5 4B UD-IQ3_XXS|8192|default|4 | ok | 0.25 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3223 | 483 | 52 | 76 |
| baseline|ollama|Qwen3.5 4B UD-IQ3_XXS|8192|default|5 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3223 | 483 | 52 | 77 |
| baseline|ollama|Qwen3.5 4B UD-IQ3_XXS|8192|num_gpu99|1 | ok | 0.25 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3223 | 483 | 50 | 76 |
| baseline|ollama|Qwen3.5 4B UD-IQ3_XXS|8192|num_gpu99|2 | ok | 0.28 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3223 | 483 | 61 | 77 |
| baseline|ollama|Qwen3.5 4B UD-IQ3_XXS|8192|num_gpu99|3 | ok | 0.25 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3223 | 483 | 53 | 76 |
| baseline|ollama|Qwen3.5 4B UD-IQ3_XXS|8192|num_gpu99|4 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3223 | 483 | 51 | 76 |
| baseline|ollama|Qwen3.5 4B UD-IQ3_XXS|8192|num_gpu99|5 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3223 | 483 | 61 | 77 |
| baseline|magnitude|Qwen3.5 4B UD-IQ3_XXS|auto|default|1 | ok | 4.26 | 13.1 | — | 70 | 40 | — | 2404 | 149 | 59 | 74 |
| baseline|magnitude|Qwen3.5 4B UD-IQ3_XXS|auto|default|2 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 58 | 74 |
| baseline|magnitude|Qwen3.5 4B UD-IQ3_XXS|auto|default|3 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 59 | 73 |
| baseline|magnitude|Qwen3.5 4B UD-IQ3_XXS|auto|default|4 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 58 | 74 |
| baseline|magnitude|Qwen3.5 4B UD-IQ3_XXS|auto|default|5 | ok | 4.26 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 58 | 74 |
| quick|ollama|prefix|1 | ok | 42.06 | 17.3 | 17.6 | 64 | 4113 | 33/33 | 3264 | 483 | 53 | 75 |
| quick|ollama|prefix|2 | ok | 0.27 | 17.6 | 17.9 | 64 | 4113 | 33/33 | 3264 | 483 | 52 | 75 |
| quick|ollama|determinism|1 | ok | 0.46 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3264 | 483 | 52 | 76 |
| quick|ollama|determinism|2 | ok | 0.30 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3264 | 483 | 51 | 76 |
| quick|ollama|determinism|3 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3264 | 483 | 52 | 77 |
| quick|magnitude|prefix|1 | failed: RuntimeError: {'message': 'internal engine | — | — | — | — | — | — | 2499 | 150 | 61 | 71 |
| quick|magnitude|prefix|2 | failed: RuntimeError: {'message': 'internal engine | — | — | — | — | — | — | 2499 | 149 | 47 | 51 |
| quick|magnitude|determinism|1 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2599 | 149 | 48 | 72 |
| quick|magnitude|determinism|2 | ok | 4.26 | 13.1 | — | 70 | 40 | — | 2660 | 149 | 49 | 73 |
| quick|magnitude|determinism|3 | ok | 4.26 | 13.1 | — | 70 | 40 | — | 2660 | 149 | 58 | 73 |
| ladder|dgpu|ollama|Qwen2.5-Coder 3B|1536|1 | ok | 16.06 | 25.7 | 25.8 | 256 | 1473 | 37/37 | 2073 | 272 | 66 | 75 |
| ladder|dgpu|ollama|Qwen2.5-Coder 3B|1536|2 | ok | 0.10 | 25.8 | 25.9 | 256 | 1473 | 37/37 | 2073 | 272 | 51 | 76 |
| ladder|dgpu|ollama|Qwen2.5-Coder 3B|1536|3 | ok | 0.10 | 25.7 | 25.8 | 256 | 1473 | 37/37 | 2073 | 272 | 52 | 77 |
| ladder|dgpu|ollama|Qwen2.5-Coder 3B|4096|1 | ok | 41.25 | 24.5 | 24.6 | 256 | 3921 | 37/37 | 2236 | 296 | 63 | 76 |
| ladder|dgpu|ollama|Qwen2.5-Coder 3B|4096|2 | ok | 0.15 | 24.4 | 24.5 | 256 | 3921 | 37/37 | 2236 | 296 | 51 | 76 |
| ladder|dgpu|ollama|Qwen2.5-Coder 3B|4096|3 | ok | 0.13 | 24.5 | 24.6 | 256 | 3921 | 37/37 | 2236 | 296 | 51 | 77 |
| ladder|dgpu|ollama|Qwen2.5-Coder 3B|8192|1 | ok | 84.84 | 22.7 | 22.8 | 256 | 7684 | 37/37 | 2430 | 306 | 68 | 76 |
| ladder|dgpu|ollama|Qwen2.5-Coder 3B|8192|2 | ok | 0.21 | 22.8 | 22.9 | 256 | 7684 | 37/37 | 2430 | 306 | 50 | 76 |
| ladder|dgpu|ollama|Qwen2.5-Coder 3B|8192|3 | ok | 0.20 | 22.7 | 22.8 | 256 | 7684 | 37/37 | 2430 | 306 | 51 | 76 |
| ladder|dgpu|ollama|Qwen3.5 4B|1536|1 | ok | 20.31 | 18.0 | 18.1 | 160 | 1588 | 33/33 | 2999 | 450 | 60 | 76 |
| ladder|dgpu|ollama|Qwen3.5 4B|1536|2 | ok | 0.23 | 18.0 | 18.1 | 160 | 1588 | 33/33 | 2999 | 450 | 52 | 77 |
| ladder|dgpu|ollama|Qwen3.5 4B|1536|3 | ok | 0.27 | 18.0 | 18.1 | 160 | 1588 | 33/33 | 2999 | 450 | 60 | 76 |
| ladder|dgpu|ollama|Qwen3.5 4B|4096|1 | ok | 48.95 | 17.5 | 17.6 | 174 | 4257 | 33/33 | 3160 | 477 | 63 | 76 |
| ladder|dgpu|ollama|Qwen3.5 4B|4096|2 | ok | 0.27 | 17.6 | 17.7 | 174 | 4257 | 33/33 | 3160 | 477 | 51 | 76 |
| ladder|dgpu|ollama|Qwen3.5 4B|4096|3 | ok | 0.27 | 17.5 | 17.6 | 174 | 4257 | 33/33 | 3160 | 477 | 51 | 76 |
| ladder|dgpu|ollama|Qwen3.5 4B|8192|1 | ok | 89.01 | 16.8 | 16.9 | 174 | 8358 | 33/33 | 3257 | 477 | 65 | 75 |
| ladder|dgpu|ollama|Qwen3.5 4B|8192|2 | ok | 0.32 | 16.9 | 16.9 | 174 | 8358 | 33/33 | 3257 | 457 | 60 | 76 |
| ladder|dgpu|ollama|Qwen3.5 4B|8192|3 | ok | 0.31 | 16.7 | 16.8 | 174 | 8358 | 33/33 | 3257 | 457 | 58 | 76 |
| ladder|dgpu|ollama|Qwen2.5-Coder 7B Q4_K_M|1536|1 | ok | 37.82 | 7.7 | 7.8 | 189 | 1473 | 18/29 | 3012 | 468 | 77 | 73 |
| ladder|dgpu|ollama|Qwen2.5-Coder 7B Q4_K_M|1536|2 | ok | 0.19 | 7.9 | 7.9 | 189 | 1473 | 18/29 | 3012 | 468 | 76 | 72 |
| ladder|dgpu|ollama|Qwen2.5-Coder 7B Q4_K_M|1536|3 | ok | 0.18 | 7.7 | 7.7 | 189 | 1473 | 18/29 | 3012 | 468 | 76 | 73 |
| ladder|dgpu|ollama|Qwen2.5-Coder 7B Q4_K_M|4096|1 | ok | 89.32 | 5.4 | 5.4 | 186 | 3921 | 18/29 | 3091 | 470 | 76 | 74 |
| ladder|dgpu|ollama|Qwen2.5-Coder 7B Q4_K_M|4096|2 | ok | 0.29 | 5.4 | 5.4 | 186 | 3921 | 18/29 | 3091 | 470 | 75 | 71 |
| ladder|dgpu|ollama|Qwen2.5-Coder 7B Q4_K_M|4096|3 | ok | 0.28 | 5.4 | 5.4 | 186 | 3921 | 18/29 | 3091 | 470 | 76 | 72 |
| ladder|dgpu|ollama|Qwen2.5-Coder 7B Q4_K_M|8192|1 | ok | 189.38 | 3.2 | 3.3 | 198 | 7684 | 16/29 | 3091 | 474 | 76 | 73 |
| ladder|dgpu|ollama|Qwen2.5-Coder 7B Q4_K_M|8192|2 | ok | 0.45 | 3.3 | 3.3 | 188 | 7684 | 16/29 | 2999 | 474 | 76 | 69 |
| ladder|dgpu|ollama|Qwen2.5-Coder 7B Q4_K_M|8192|3 | ok | 0.47 | 3.3 | 3.3 | 188 | 7684 | 16/29 | 2999 | 474 | 74 | 69 |
| ladder|dgpu|magnitude|Qwen3.5 4B|1536|1 | ok | 75.31 | 12.9 | — | 171 | 1588 | — | 2548 | 150 | 62 | 77 |
| ladder|dgpu|magnitude|Qwen3.5 4B|1536|2 | ok | 0.11 | 12.9 | — | 171 | 1588 | — | 2609 | 149 | 51 | 76 |
| ladder|dgpu|magnitude|Qwen3.5 4B|1536|3 | ok | 0.10 | 13.0 | — | 171 | 1588 | — | 2609 | 149 | 52 | 76 |
| ladder|dgpu|magnitude|Qwen3.5 4B|4096|1 | failed: RuntimeError: {'message': 'device lost: de | — | — | — | — | — | — | 2675 | 149 | 62 | 71 |
| ladder|dgpu|magnitude|Qwen3.5 4B|4096|2 | ok | 259.63 | 12.3 | — | 174 | 4257 | — | 2538 | 151 | 71 | 75 |
| ladder|dgpu|magnitude|Qwen3.5 4B|4096|3 | ok | 0.13 | 12.3 | — | 174 | 4257 | — | 2588 | 149 | 57 | 74 |
| ladder|dgpu|magnitude|Qwen3.5 4B|8192|1 | failed: RuntimeError: {'message': 'device lost: de | — | — | — | — | — | — | 2706 | 150 | 62 | 71 |
| ladder|dgpu|magnitude|Qwen3.5 4B|8192|2 | ok | 518.02 | 11.6 | — | 150 | 8358 | — | 2596 | 151 | 70 | 77 |
| ladder|dgpu|magnitude|Qwen3.5 4B|8192|3 | ok | 0.16 | 11.6 | — | 150 | 8358 | — | 2667 | 149 | 57 | 74 |
| ladder|dgpu|magnitude|Qwen3.5 4B|1536|nodrafter|1 | ok | 70.64 | 13.0 | — | 256 | 1588 | — | 2831 | 150 | 62 | 77 |
| ladder|dgpu|magnitude|Qwen3.5 4B|1536|nodrafter|2 | ok | 0.11 | 13.0 | — | 256 | 1588 | — | 2891 | 149 | 60 | 76 |
| ladder|dgpu|magnitude|Qwen3.5 4B|1536|nodrafter|3 | ok | 0.11 | 13.0 | — | 256 | 1588 | — | 2891 | 149 | 67 | 76 |
| ladder|dgpu|magnitude|LFM2.5 8B-A1B|1536|1 | ok | 42.86 | 18.2 | — | 256 | 1507 | — | 3798 | 5483 | 60 | 75 |
| ladder|dgpu|magnitude|LFM2.5 8B-A1B|1536|2 | ok | 0.38 | 18.8 | — | 256 | 1507 | — | 3414 | 4956 | 67 | 75 |
| ladder|dgpu|magnitude|LFM2.5 8B-A1B|1536|3 | ok | 0.36 | 20.6 | — | 256 | 1507 | — | 3425 | 4956 | 67 | 75 |
| ladder|dgpu|magnitude|LFM2.5 8B-A1B|4096|1 | ok | 113.89 | 17.6 | — | 256 | 3955 | — | 3751 | 4980 | 68 | 73 |
| ladder|dgpu|magnitude|LFM2.5 8B-A1B|4096|2 | ok | 0.38 | 20.6 | — | 256 | 3955 | — | 3468 | 4960 | 63 | 72 |
| ladder|dgpu|magnitude|LFM2.5 8B-A1B|4096|3 | ok | 0.37 | 16.0 | — | 256 | 3955 | — | 3480 | 4960 | 63 | 73 |
| ladder|dgpu|magnitude|LFM2.5 8B-A1B|8192|1 | failed: RuntimeError: {'message': 'internal engine | — | — | — | — | — | — | 3822 | 5009 | 61 | 72 |
| ladder|dgpu|magnitude|LFM2.5 8B-A1B|8192|2 | failed: RuntimeError: {'message': 'internal engine | — | — | — | — | — | — | 3441 | 4973 | 46 | 50 |
| ladder|dgpu|magnitude|LFM2.5 8B-A1B|8192|3 | failed: RuntimeError: {'message': 'internal engine | — | — | — | — | — | — | 3441 | 4973 | 47 | 55 |
| ladder|dgpu|magnitude|LFM2.5 8B-A1B|1536|nodrafter|1 | ok | 49.30 | 15.6 | — | 256 | 1507 | — | 3755 | 5492 | 60 | 75 |
| ladder|dgpu|magnitude|LFM2.5 8B-A1B|1536|nodrafter|2 | ok | 42.26 | 17.5 | — | 256 | 1507 | — | 3776 | 4982 | 62 | 76 |
| ladder|dgpu|magnitude|LFM2.5 8B-A1B|1536|nodrafter|3 | ok | 0.37 | 19.5 | — | 256 | 1507 | — | 3422 | 4972 | 67 | 74 |
| soak|ollama|Qwen3.5 4B|coldstart|1796611626 | ok | 11.37 | 18.4 | 18.8 | 64 | 40 | 33/33 | 3004 | 451 | 60 | 71 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|1 | ok | 4.01 | 18.6 | 18.8 | 111 | 40 | 33/33 | 3004 | 451 | 48 | 65 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|2 | ok | 0.26 | 18.6 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 43 | 67 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|3 | ok | 0.21 | 18.6 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 52 | 68 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|4 | ok | 0.21 | 18.6 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 45 | 69 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|5 | ok | 0.22 | 18.6 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 46 | 70 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|6 | ok | 0.21 | 18.6 | 18.8 | 111 | 40 | 33/33 | 3004 | 451 | 47 | 71 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|7 | ok | 0.21 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 58 | 72 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|8 | ok | 0.21 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 49 | 73 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|9 | ok | 0.21 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 49 | 73 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|10 | ok | 0.21 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 50 | 73 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|11 | ok | 0.21 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 50 | 73 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|12 | ok | 0.21 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 50 | 74 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|13 | ok | 0.20 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 49 | 73 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|14 | ok | 0.21 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 49 | 74 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|15 | ok | 0.21 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 58 | 74 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|16 | ok | 0.21 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 53 | 74 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|17 | ok | 0.21 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 49 | 74 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|18 | ok | 0.20 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 49 | 74 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|19 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 59 | 74 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|20 | ok | 0.21 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 50 | 74 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|21 | ok | 0.21 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 59 | 74 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|22 | ok | 0.21 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 52 | 74 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|23 | ok | 0.21 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 49 | 75 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|24 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 49 | 74 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|25 | ok | 0.22 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 49 | 75 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|26 | ok | 0.22 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 49 | 75 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|27 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 49 | 75 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|28 | ok | 0.22 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 50 | 75 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|29 | ok | 0.22 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 50 | 75 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|30 | ok | 0.21 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 62 | 76 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|31 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 56 | 76 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|32 | ok | 0.26 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 50 | 76 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|33 | ok | 0.20 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 51 | 77 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|34 | ok | 0.22 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 51 | 77 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|35 | ok | 0.22 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 51 | 77 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|36 | ok | 0.21 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 51 | 77 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|37 | ok | 0.23 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 60 | 76 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|38 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 61 | 76 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|39 | ok | 0.22 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 60 | 76 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|40 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 55 | 76 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|41 | ok | 0.22 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 51 | 77 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|42 | ok | 0.25 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 51 | 77 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|43 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 61 | 77 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|44 | ok | 0.22 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 55 | 77 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|45 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 52 | 77 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|46 | ok | 0.23 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 52 | 77 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|47 | ok | 0.21 | 18.6 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 52 | 77 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|48 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 52 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|49 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 52 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|50 | ok | 0.22 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 52 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|51 | ok | 0.22 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 52 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|52 | ok | 0.22 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 52 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|53 | ok | 0.22 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 52 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|54 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 52 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|55 | ok | 0.22 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 51 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|56 | ok | 0.24 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 51 | 77 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|57 | ok | 0.20 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 52 | 77 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|58 | ok | 0.23 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 51 | 77 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|59 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 52 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|60 | ok | 0.21 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 60 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|61 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 59 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|62 | ok | 0.22 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 52 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|63 | ok | 0.22 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 52 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|64 | ok | 0.22 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 52 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|65 | ok | 0.22 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 52 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|66 | ok | 0.22 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 61 | 77 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|67 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|68 | ok | 0.22 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 52 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|69 | ok | 0.21 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 52 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|70 | ok | 0.22 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 63 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|71 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 64 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|72 | ok | 0.23 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 65 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|73 | ok | 0.20 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 56 | 80 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|74 | ok | 0.22 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 64 | 80 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|75 | ok | 0.22 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 61 | 80 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|76 | ok | 0.23 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 80 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|77 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 55 | 80 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|78 | ok | 0.22 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 80 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|79 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 63 | 80 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|80 | ok | 0.23 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|81 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|82 | ok | 0.22 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 63 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|83 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 60 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|84 | ok | 0.22 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 53 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|85 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|86 | ok | 0.22 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 53 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|87 | ok | 0.19 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 80 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|88 | ok | 0.26 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 53 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|89 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 80 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|90 | ok | 0.20 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 80 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|91 | ok | 0.22 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 80 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|92 | ok | 0.22 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 80 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|93 | ok | 0.22 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|94 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|95 | ok | 0.21 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 53 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|96 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 53 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|97 | ok | 0.21 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 53 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|98 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 53 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|99 | ok | 0.22 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 52 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|100 | ok | 0.25 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 52 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|101 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 52 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|102 | ok | 0.23 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 52 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|103 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 52 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|104 | ok | 0.21 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 52 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|105 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 62 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|106 | ok | 0.22 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 52 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|107 | ok | 0.24 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 52 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|108 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 52 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|109 | ok | 0.21 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 62 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|110 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 58 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|111 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 53 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|112 | ok | 0.22 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 52 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|113 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 53 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|114 | ok | 0.20 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 53 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|115 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 80 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|116 | ok | 0.22 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|117 | ok | 0.25 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 53 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|118 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|119 | ok | 0.21 | 18.4 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|120 | ok | 0.22 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 53 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|121 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|122 | ok | 0.22 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 62 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|123 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 59 | 80 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|124 | ok | 0.22 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|125 | ok | 0.21 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 53 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|126 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|127 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|128 | ok | 0.22 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 53 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|129 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|130 | ok | 0.20 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 53 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|131 | ok | 0.19 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 80 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|132 | ok | 0.22 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 53 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|133 | ok | 0.21 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 53 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|134 | ok | 0.22 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 53 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|135 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|136 | ok | 0.20 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 63 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|137 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 55 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|138 | ok | 0.22 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 53 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|139 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|140 | ok | 0.25 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 53 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|141 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|142 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 53 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|143 | ok | 0.21 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 64 | 80 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|144 | ok | 0.22 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 62 | 80 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|145 | ok | 0.22 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 80 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|146 | ok | 0.22 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|147 | ok | 0.21 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 53 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|148 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|149 | ok | 0.22 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 52 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|150 | ok | 0.21 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 52 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|151 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 53 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|152 | ok | 0.22 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 52 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|153 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 63 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|154 | ok | 0.21 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|155 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 53 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|156 | ok | 0.22 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 52 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|157 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 62 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|158 | ok | 0.21 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 53 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|159 | ok | 0.22 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 53 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|160 | ok | 0.22 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 53 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|161 | ok | 0.22 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 53 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|162 | ok | 0.21 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 53 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|163 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 53 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|164 | ok | 0.22 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 52 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|165 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 53 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|166 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 52 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|167 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 53 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|168 | ok | 0.22 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 53 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|169 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|170 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 64 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|171 | ok | 0.24 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 55 | 80 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|172 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 64 | 80 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|173 | ok | 0.22 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 60 | 80 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|174 | ok | 0.22 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 80 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|175 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 80 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|176 | ok | 0.21 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 63 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|177 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 60 | 80 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|178 | ok | 0.22 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 64 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|179 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 62 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|180 | ok | 0.21 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|181 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|182 | ok | 0.25 | 18.6 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 53 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|183 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 63 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|184 | ok | 0.21 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|185 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|186 | ok | 0.25 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 63 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|187 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 61 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|188 | ok | 0.22 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|189 | ok | 0.21 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|190 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|191 | ok | 0.21 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|192 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|193 | ok | 0.22 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|194 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 80 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|195 | ok | 0.22 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 64 | 80 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|196 | ok | 0.21 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 60 | 80 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|197 | ok | 0.21 | 18.3 | 18.4 | 111 | 40 | 33/33 | 3004 | 451 | 56 | 80 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|198 | ok | 0.25 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 55 | 80 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|199 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 55 | 80 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|200 | ok | 0.22 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 80 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|201 | ok | 0.22 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|202 | ok | 0.22 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|203 | ok | 0.21 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 53 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|204 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|205 | ok | 0.21 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 53 | 77 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|206 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 53 | 77 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|207 | ok | 0.24 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 62 | 77 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|208 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 56 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|209 | ok | 0.22 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 52 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|210 | ok | 0.22 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 52 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|211 | ok | 0.22 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 52 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|212 | ok | 0.22 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 52 | 77 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|213 | ok | 0.22 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 61 | 77 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|214 | ok | 0.21 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 56 | 77 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|215 | ok | 0.21 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 52 | 76 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|216 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 61 | 77 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|217 | ok | 0.21 | 18.6 | 18.8 | 111 | 40 | 33/33 | 3004 | 451 | 52 | 77 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|218 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 52 | 77 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|219 | ok | 0.21 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 52 | 77 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|220 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 53 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|221 | ok | 0.24 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 53 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|222 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 55 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|223 | ok | 0.23 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|224 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 63 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|225 | ok | 0.22 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 55 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|226 | ok | 0.22 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|227 | ok | 0.22 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 53 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|228 | ok | 0.26 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 52 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|229 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 53 | 77 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|230 | ok | 0.21 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 53 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|231 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 53 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|232 | ok | 0.21 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 62 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|233 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 58 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|234 | ok | 0.21 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 53 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|235 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|236 | ok | 0.21 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 53 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|237 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|238 | ok | 0.24 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|239 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 55 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|240 | ok | 0.25 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 80 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|241 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 56 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|242 | ok | 0.25 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|243 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 56 | 80 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|244 | ok | 0.22 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 55 | 80 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|245 | ok | 0.26 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 64 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|246 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 59 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|247 | ok | 0.25 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|248 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 55 | 80 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|249 | ok | 0.22 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 64 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|250 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 56 | 80 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|251 | ok | 0.22 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 80 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|252 | ok | 0.26 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|253 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 55 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|254 | ok | 0.21 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 64 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|255 | ok | 0.25 | 18.2 | 18.3 | 111 | 40 | 33/33 | 3004 | 451 | 64 | 80 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|256 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 56 | 80 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|257 | ok | 0.25 | 18.1 | 18.3 | 111 | 40 | 33/33 | 3004 | 451 | 56 | 80 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|258 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 55 | 80 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|259 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 56 | 80 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|260 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|261 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 56 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|262 | ok | 0.22 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 64 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|263 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 58 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|264 | ok | 0.21 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|265 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 55 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|266 | ok | 0.21 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|267 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|268 | ok | 0.21 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 53 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|269 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|270 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 64 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|271 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 56 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|272 | ok | 0.21 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|273 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 55 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|274 | ok | 0.21 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 64 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|275 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 61 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|276 | ok | 0.21 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|277 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|278 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 63 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|279 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 57 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|280 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 63 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|281 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 57 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|282 | ok | 0.22 | 18.2 | 18.4 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|283 | ok | 0.24 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|284 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 55 | 80 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|285 | ok | 0.21 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|286 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 55 | 80 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|287 | ok | 0.20 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 55 | 80 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|288 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 56 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|289 | ok | 0.21 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 55 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|290 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 56 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|291 | ok | 0.21 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|292 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 55 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|293 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|294 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 55 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|295 | ok | 0.22 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|296 | ok | 0.21 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 62 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|297 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 60 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|298 | ok | 0.20 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 63 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|299 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 55 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|300 | ok | 0.21 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|301 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 55 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|302 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 63 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|303 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 58 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|304 | ok | 0.22 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 53 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|305 | ok | 0.21 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|306 | ok | 0.20 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|307 | ok | 0.22 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 62 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|308 | ok | 0.25 | 18.2 | 18.3 | 111 | 40 | 33/33 | 3004 | 451 | 57 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|309 | ok | 0.21 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|310 | ok | 0.25 | 18.2 | 18.4 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|311 | ok | 0.21 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|312 | ok | 0.25 | 18.2 | 18.3 | 111 | 40 | 33/33 | 3004 | 451 | 55 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|313 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 64 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|314 | ok | 0.25 | 18.1 | 18.3 | 111 | 40 | 33/33 | 3004 | 451 | 56 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|315 | ok | 0.22 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|316 | ok | 0.25 | 18.3 | 18.4 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|317 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|318 | ok | 0.25 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 63 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|319 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 68 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|320 | ok | 0.26 | 18.3 | 18.4 | 111 | 40 | 33/33 | 3004 | 451 | 56 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|321 | ok | 0.21 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|322 | ok | 0.25 | 18.2 | 18.4 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|323 | ok | 0.20 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 62 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|324 | ok | 0.25 | 18.2 | 18.4 | 111 | 40 | 33/33 | 3004 | 451 | 58 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|325 | ok | 0.22 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 53 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|326 | ok | 0.25 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|327 | ok | 0.20 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 64 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|328 | ok | 0.25 | 18.3 | 18.4 | 111 | 40 | 33/33 | 3004 | 451 | 58 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|329 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 64 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|330 | ok | 0.26 | 18.3 | 18.4 | 111 | 40 | 33/33 | 3004 | 451 | 56 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|331 | ok | 0.20 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 63 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|332 | ok | 0.25 | 18.1 | 18.3 | 111 | 40 | 33/33 | 3004 | 451 | 59 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|333 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 63 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|334 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 59 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|335 | ok | 0.22 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|336 | ok | 0.25 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|337 | ok | 0.20 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 55 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|338 | ok | 0.25 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 62 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|339 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 55 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|340 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|341 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 55 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|342 | ok | 0.22 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|343 | ok | 0.21 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|344 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|345 | ok | 0.21 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 62 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|346 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 59 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|347 | ok | 0.21 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|348 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 55 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|349 | ok | 0.22 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|350 | ok | 0.21 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 53 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|351 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|352 | ok | 0.21 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 53 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|353 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|354 | ok | 0.22 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 62 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|355 | ok | 0.25 | 18.1 | 18.3 | 111 | 40 | 33/33 | 3004 | 451 | 55 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|356 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|357 | ok | 0.20 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 64 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|358 | ok | 0.21 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 64 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|359 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 62 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|360 | ok | 0.24 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|361 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 55 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|362 | ok | 0.21 | 18.3 | 18.4 | 111 | 40 | 33/33 | 3004 | 451 | 64 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|363 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 57 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|364 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 56 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|365 | ok | 0.26 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|366 | ok | 0.20 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 64 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|367 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 60 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|368 | ok | 0.22 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|369 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|370 | ok | 0.22 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 65 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|371 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 57 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|372 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 64 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|373 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 56 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|374 | ok | 0.21 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 63 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|375 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 60 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|376 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 63 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|377 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 56 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|378 | ok | 0.22 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|379 | ok | 0.21 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|380 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|381 | ok | 0.21 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|382 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|383 | ok | 0.21 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 63 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|384 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 60 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|385 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|386 | ok | 0.22 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 64 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|387 | ok | 0.22 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|388 | ok | 0.21 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 62 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|389 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 56 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|390 | ok | 0.22 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|391 | ok | 0.22 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|392 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 55 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|393 | ok | 0.21 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 55 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|394 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 55 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|395 | ok | 0.21 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|396 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 55 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|397 | ok | 0.21 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|398 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 55 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|399 | ok | 0.21 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|400 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 63 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|401 | ok | 0.21 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|402 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 65 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|403 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|404 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 63 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|405 | ok | 0.21 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 55 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|406 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 56 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|407 | ok | 0.21 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|408 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 63 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|409 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|410 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|411 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 56 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|412 | ok | 0.22 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|413 | ok | 0.21 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 55 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|414 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 56 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|415 | ok | 0.21 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 63 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|416 | ok | 0.21 | 18.3 | 18.4 | 111 | 40 | 33/33 | 3004 | 451 | 61 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|417 | ok | 0.22 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 64 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|418 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 60 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|419 | ok | 0.21 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 64 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|420 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 61 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|421 | ok | 0.22 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|422 | ok | 0.21 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 64 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|423 | ok | 0.21 | 18.2 | 18.4 | 111 | 40 | 33/33 | 3004 | 451 | 57 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|424 | ok | 0.21 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|425 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 55 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|426 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 55 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|427 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 64 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|428 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 59 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|429 | ok | 0.22 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|430 | ok | 0.21 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 55 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|431 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 64 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|432 | ok | 0.21 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 59 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|433 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 64 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|434 | ok | 0.22 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 56 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|435 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 64 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|436 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 58 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|437 | ok | 0.21 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 64 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|438 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 60 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|439 | ok | 0.23 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|440 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 55 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|441 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 55 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|442 | ok | 0.21 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|443 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 63 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|444 | ok | 0.21 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 55 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|445 | ok | 0.21 | 18.3 | 18.4 | 111 | 40 | 33/33 | 3004 | 451 | 64 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|446 | ok | 0.22 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 57 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|447 | ok | 0.22 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 55 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|448 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 55 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|449 | ok | 0.21 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|450 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 56 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|451 | ok | 0.21 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 64 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|452 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 56 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|453 | ok | 0.22 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|454 | ok | 0.21 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 55 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|455 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 64 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|456 | ok | 0.21 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 63 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|457 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 58 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|458 | ok | 0.21 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|459 | ok | 0.22 | 18.3 | 18.4 | 111 | 40 | 33/33 | 3004 | 451 | 56 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|460 | ok | 0.25 | 18.3 | 18.4 | 111 | 40 | 33/33 | 3004 | 451 | 55 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|461 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 62 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|462 | ok | 0.25 | 18.2 | 18.4 | 111 | 40 | 33/33 | 3004 | 451 | 63 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|463 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 60 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|464 | ok | 0.22 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 55 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|465 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 56 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|466 | ok | 0.21 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 55 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|467 | ok | 0.21 | 18.2 | 18.4 | 111 | 40 | 33/33 | 3004 | 451 | 56 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|468 | ok | 0.22 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 54 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|469 | ok | 0.25 | 18.3 | 18.4 | 111 | 40 | 33/33 | 3004 | 451 | 55 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|470 | ok | 0.21 | 18.3 | 18.4 | 111 | 40 | 33/33 | 3004 | 451 | 56 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|471 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 55 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|472 | ok | 0.20 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 64 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|473 | ok | 0.21 | 18.6 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 63 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|474 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 59 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|475 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 63 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|476 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 65 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|477 | ok | 0.21 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 57 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|478 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 64 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|479 | ok | 0.21 | 18.5 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 64 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|480 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 61 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|481 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 64 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|482 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 59 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|483 | ok | 0.22 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 55 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|484 | ok | 0.22 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 57 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|485 | ok | 0.22 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 55 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|486 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 56 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|487 | ok | 0.25 | 18.2 | 18.3 | 111 | 40 | 33/33 | 3004 | 451 | 56 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|488 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 55 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|489 | ok | 0.25 | 18.2 | 18.4 | 111 | 40 | 33/33 | 3004 | 451 | 63 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|490 | ok | 0.21 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 57 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|491 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 55 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|492 | ok | 0.21 | 18.4 | 18.6 | 111 | 40 | 33/33 | 3004 | 451 | 55 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|493 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 56 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|494 | ok | 0.21 | 18.3 | 18.4 | 111 | 40 | 33/33 | 3004 | 451 | 55 | 78 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|495 | ok | 0.21 | 18.4 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 62 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|496 | ok | 0.21 | 18.5 | 18.7 | 111 | 40 | 33/33 | 3004 | 451 | 56 | 79 |
| soak|ollama|Qwen3.5 4B|loop|1796611963|497 | ok | 0.21 | 18.3 | 18.5 | 111 | 40 | 33/33 | 3004 | 451 | 65 | 79 |
| soak|magnitude|Qwen3.5 4B|coldstart|1796615573 | ok | 58.90 | 12.9 | — | 64 | 40 | — | 2410 | 150 | 64 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|1 | ok | 4.25 | 13.1 | — | 70 | 40 | — | 2404 | 149 | 42 | 64 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|2 | ok | 4.26 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 44 | 66 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|3 | ok | 4.26 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 45 | 68 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|4 | ok | 4.26 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 46 | 69 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|5 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 47 | 70 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|6 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 56 | 71 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|7 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 49 | 72 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|8 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 50 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|9 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 50 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|10 | ok | 4.28 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 50 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|11 | ok | 4.28 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 50 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|12 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 50 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|13 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 50 | 72 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|14 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 49 | 72 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|15 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 58 | 72 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|16 | ok | 4.26 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 57 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|17 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 50 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|18 | ok | 4.28 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 60 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|19 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 55 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|20 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 50 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|21 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 50 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|22 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 49 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|23 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 59 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|24 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 58 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|25 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 50 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|26 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 59 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|27 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 57 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|28 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 49 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|29 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 58 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|30 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 57 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|31 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 49 | 72 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|32 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 49 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|33 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 50 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|34 | ok | 4.28 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 50 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|35 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 50 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|36 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 50 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|37 | ok | 4.26 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 50 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|38 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 49 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|39 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 58 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|40 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 49 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|41 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|42 | ok | 4.26 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 49 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|43 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|44 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|45 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 49 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|46 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 50 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|47 | ok | 4.28 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 50 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|48 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 59 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|49 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 59 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|50 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 50 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|51 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 49 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|52 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 49 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|53 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 50 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|54 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 50 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|55 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 50 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|56 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 50 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|57 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 49 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|58 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 49 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|59 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 49 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|60 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 49 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|61 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 49 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|62 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 49 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|63 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|64 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 57 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|65 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 50 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|66 | ok | 4.27 | 12.9 | — | 70 | 40 | — | 2465 | 149 | 51 | 75 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|67 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 52 | 75 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|68 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 51 | 75 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|69 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 51 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|70 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 50 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|71 | ok | 4.28 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 50 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|72 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 49 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|73 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 50 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|74 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 50 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|75 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 50 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|76 | ok | 4.28 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 50 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|77 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 50 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|78 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 50 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|79 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 50 | 75 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|80 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 50 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|81 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 59 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|82 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 60 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|83 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 51 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|84 | ok | 4.26 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 49 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|85 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 50 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|86 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 60 | 75 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|87 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 50 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|88 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 50 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|89 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 50 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|90 | ok | 4.27 | 12.1 | — | 70 | 40 | — | 2465 | 149 | 50 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|91 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 49 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|92 | ok | 4.28 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 49 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|93 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 49 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|94 | ok | 4.26 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 49 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|95 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|96 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|97 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 58 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|98 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 60 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|99 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 56 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|100 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 50 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|101 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 60 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|102 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 61 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|103 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 55 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|104 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 50 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|105 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 49 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|106 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 49 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|107 | ok | 4.28 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 58 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|108 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 50 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|109 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 50 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|110 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 59 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|111 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 50 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|112 | ok | 4.26 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 60 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|113 | ok | 4.26 | 13.2 | — | 70 | 40 | — | 2465 | 149 | 58 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|114 | ok | 4.26 | 13.2 | — | 70 | 40 | — | 2465 | 149 | 60 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|115 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 60 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|116 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 60 | 75 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|117 | ok | 4.28 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 52 | 75 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|118 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 51 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|119 | ok | 4.27 | 13.2 | — | 70 | 40 | — | 2465 | 149 | 50 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|120 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 50 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|121 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 49 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|122 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 49 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|123 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 49 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|124 | ok | 4.28 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 49 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|125 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 49 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|126 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|127 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|128 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|129 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|130 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|131 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 49 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|132 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|133 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|134 | ok | 4.26 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 49 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|135 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 58 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|136 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 50 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|137 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 50 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|138 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 58 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|139 | ok | 4.26 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 59 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|140 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 57 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|141 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 58 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|142 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 59 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|143 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 53 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|144 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|145 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|146 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 49 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|147 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 50 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|148 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 50 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|149 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 50 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|150 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 49 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|151 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 49 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|152 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 49 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|153 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 58 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|154 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 58 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|155 | ok | 4.26 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 53 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|156 | ok | 4.26 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 58 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|157 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 52 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|158 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 57 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|159 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 58 | 72 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|160 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 58 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|161 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 59 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|162 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 60 | 75 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|163 | ok | 4.27 | 13.2 | — | 70 | 40 | — | 2465 | 149 | 58 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|164 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 51 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|165 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 50 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|166 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 50 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|167 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 49 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|168 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 49 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|169 | ok | 4.27 | 13.2 | — | 70 | 40 | — | 2465 | 149 | 49 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|170 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 49 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|171 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|172 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|173 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|174 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|175 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 57 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|176 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 50 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|177 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 50 | 75 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|178 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 50 | 75 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|179 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 50 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|180 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 50 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|181 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 49 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|182 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 49 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|183 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|184 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 49 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|185 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|186 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|187 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|188 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|189 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|190 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|191 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|192 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|193 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 48 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|194 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 49 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|195 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 49 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|196 | ok | 4.26 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 49 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|197 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 49 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|198 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 58 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|199 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 55 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|200 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|201 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|202 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 58 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|203 | ok | 4.26 | 13.2 | — | 70 | 40 | — | 2465 | 149 | 62 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|204 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 56 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|205 | ok | 4.26 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 58 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|206 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 58 | 75 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|207 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 49 | 75 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|208 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 49 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|209 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 49 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|210 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 48 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|211 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|212 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 48 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|213 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|214 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|215 | ok | 4.26 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|216 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|217 | ok | 4.26 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|218 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|219 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 48 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|220 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 49 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|221 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 58 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|222 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 49 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|223 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 48 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|224 | ok | 4.26 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|225 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|226 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|227 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 57 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|228 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 50 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|229 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|230 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 57 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|231 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 56 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|232 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 49 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|233 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 59 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|234 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 54 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|235 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 49 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|236 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 58 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|237 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 50 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|238 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 50 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|239 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 49 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|240 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 49 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|241 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 49 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|242 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|243 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 49 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|244 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 50 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|245 | ok | 4.26 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 59 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|246 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 58 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|247 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 49 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|248 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 49 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|249 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 49 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|250 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 49 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|251 | ok | 4.28 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 50 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|252 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 59 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|253 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 52 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|254 | ok | 4.26 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 59 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|255 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 53 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|256 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 50 | 75 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|257 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 50 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|258 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 50 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|259 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 49 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|260 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 49 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|261 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 49 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|262 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|263 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|264 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 57 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|265 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 50 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|266 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 50 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|267 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 49 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|268 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 49 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|269 | ok | 4.26 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 59 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|270 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 57 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|271 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 50 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|272 | ok | 4.26 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|273 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 57 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|274 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 56 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|275 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|276 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 58 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|277 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 52 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|278 | ok | 4.26 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 60 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|279 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 59 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|280 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 50 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|281 | ok | 4.26 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 49 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|282 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 49 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|283 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 49 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|284 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|285 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 62 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|286 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 58 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|287 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 52 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|288 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 49 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|289 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 57 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|290 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 49 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|291 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 58 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|292 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 53 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|293 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 49 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|294 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 49 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|295 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 58 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|296 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 49 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|297 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 58 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|298 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 58 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|299 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 50 | 75 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|300 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 50 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|301 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 58 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|302 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 49 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|303 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 49 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|304 | ok | 4.26 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 49 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|305 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 49 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|306 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 50 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|307 | ok | 4.26 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 59 | 75 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|308 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 50 | 75 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|309 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 51 | 75 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|310 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 51 | 75 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|311 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 50 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|312 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 50 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|313 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 49 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|314 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 49 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|315 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 49 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|316 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|317 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|318 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|319 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|320 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|321 | ok | 4.26 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|322 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|323 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|324 | ok | 4.26 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|325 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 57 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|326 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 55 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|327 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 49 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|328 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 58 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|329 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 50 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|330 | ok | 4.28 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 59 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|331 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 50 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|332 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 49 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|333 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 49 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|334 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 58 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|335 | ok | 4.28 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 54 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|336 | ok | 4.26 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|337 | ok | 4.26 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 49 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|338 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 58 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|339 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 59 | 75 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|340 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 52 | 75 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|341 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 52 | 75 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|342 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 51 | 75 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|343 | ok | 4.28 | 13.2 | — | 70 | 40 | — | 2465 | 149 | 51 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|344 | ok | 4.26 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 50 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|345 | ok | 4.26 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 50 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|346 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 49 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|347 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 49 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|348 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|349 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|350 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|351 | ok | 4.26 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|352 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|353 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|354 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|355 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|356 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|357 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 57 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|358 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 53 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|359 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 50 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|360 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 50 | 75 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|361 | ok | 4.28 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 51 | 75 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|362 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 51 | 75 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|363 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 50 | 75 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|364 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 50 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|365 | ok | 4.28 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 49 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|366 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 49 | 74 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|367 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 49 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|368 | ok | 4.27 | 13.1 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|magnitude|Qwen3.5 4B|loop|1796615948|369 | ok | 4.27 | 13.0 | — | 70 | 40 | — | 2465 | 149 | 48 | 73 |
| soak|ollama|Qwen3.5 4B|coldstart|1796624618 | ok | 9.74 | 18.6 | 18.9 | 64 | 40 | 33/33 | 3004 | 451 | 56 | 63 |
| soak|magnitude|Qwen3.5 4B|coldstart|1796624936 | ok | 56.44 | 13.0 | — | 64 | 40 | — | 2410 | 150 | 58 | 64 |
| ladder|dgpu|ollama|Qwen3.6 35B-A3B|1536|1 | ok | 47.24 | 7.8 | 7.8 | 189 | 1588 | 41/41 | 3052 | 323 | 76 | 70 |
| ladder|dgpu|ollama|Qwen3.6 35B-A3B|1536|2 | ok | 0.78 | 9.6 | 9.7 | 189 | 1588 | 41/41 | 3052 | 323 | 77 | 71 |
| ladder|dgpu|ollama|Qwen3.6 35B-A3B|1536|3 | ok | 0.47 | 9.7 | 9.7 | 189 | 1588 | 41/41 | 3052 | 323 | 76 | 71 |
| ladder|dgpu|ollama|Qwen3.6 35B-A3B|4096|1 | ok | 100.38 | 8.9 | 8.9 | 191 | 4257 | 41/41 | 3052 | 328 | 79 | 73 |
| ladder|dgpu|ollama|Qwen3.6 35B-A3B|4096|2 | ok | 0.58 | 8.9 | 8.9 | 191 | 4257 | 41/41 | 3003 | 328 | 68 | 72 |
| ladder|dgpu|ollama|Qwen3.6 35B-A3B|4096|3 | ok | 0.50 | 8.9 | 9.0 | 191 | 4257 | 41/41 | 3003 | 328 | 70 | 72 |
| ladder|dgpu|ollama|Qwen3.6 35B-A3B|8192|1 | ok | 187.27 | 9.0 | 9.1 | 191 | 8358 | 41/41 | 3047 | 333 | 78 | 73 |
| ladder|dgpu|ollama|Qwen3.6 35B-A3B|8192|2 | ok | 0.51 | 9.0 | 9.1 | 191 | 8358 | 41/41 | 3047 | 333 | 74 | 75 |
| ladder|dgpu|ollama|Qwen3.6 35B-A3B|8192|3 | ok | 0.59 | 8.9 | 9.0 | 191 | 8358 | 41/41 | 3047 | 333 | 73 | 74 |
| ladder|dgpu|magnitude|Qwen3.6 35B-A3B|1536|1 | ok | 90.12 | 5.8 | — | 191 | 1588 | — | 3831 | 7416 | 72 | 74 |
| ladder|dgpu|magnitude|Qwen3.6 35B-A3B|1536|2 | ok | 91.05 | 5.1 | — | 191 | 1588 | — | 3599 | 7418 | 67 | 72 |
| ladder|dgpu|magnitude|Qwen3.6 35B-A3B|1536|3 | ok | 0.28 | 7.6 | — | 191 | 1588 | — | 3662 | 7412 | 65 | 72 |
| ladder|dgpu|magnitude|Qwen3.6 35B-A3B|4096|1 | failed: hung >20 min with the GPU idle after 'radv | — | — | — | — | — | — | — | — | — | — |
| soak|ollama|Qwen3.6 35B-A3B|coldstart|1796661469 | ok | 22.24 | 9.4 | 9.6 | 64 | 40 | 41/41 | 3064 | 305 | 71 | 67 |
| soak|ollama|Qwen3.6 35B-A3B|loop|1796661802|1 | ok | 15.41 | 9.4 | 9.5 | 231 | 40 | 41/41 | 3064 | 305 | 66 | 65 |
| soak|ollama|Qwen3.6 35B-A3B|loop|1796661802|2 | ok | 0.54 | 9.7 | 9.7 | 231 | 40 | 41/41 | 3064 | 305 | 72 | 68 |
| soak|ollama|Qwen3.6 35B-A3B|loop|1796661802|3 | ok | 0.41 | 9.6 | 9.7 | 231 | 40 | 41/41 | 3064 | 305 | 77 | 71 |
| soak|ollama|Qwen3.6 35B-A3B|loop|1796661802|4 | ok | 0.48 | 9.2 | 9.2 | 231 | 40 | 41/41 | 3064 | 305 | 74 | 71 |
| soak|ollama|Qwen3.6 35B-A3B|loop|1796661802|5 | ok | 0.41 | 9.4 | 9.4 | 231 | 40 | 41/41 | 3064 | 305 | 76 | 71 |
| soak|ollama|Qwen3.6 35B-A3B|loop|1796661802|6 | ok | 0.37 | 10.4 | 10.5 | 231 | 40 | 41/41 | 3064 | 305 | 74 | 72 |
| soak|ollama|Qwen3.6 35B-A3B|loop|1796661802|7 | ok | 0.38 | 9.0 | 9.1 | 231 | 40 | 41/41 | 3064 | 305 | 76 | 72 |
| soak|ollama|Qwen3.6 35B-A3B|loop|1796661802|8 | ok | 0.39 | 9.7 | 9.8 | 231 | 40 | 41/41 | 3064 | 305 | 75 | 73 |
| soak|ollama|Qwen3.6 35B-A3B|loop|1796661802|9 | ok | 0.42 | 9.7 | 9.7 | 231 | 40 | 41/41 | 3064 | 305 | 75 | 73 |
| soak|ollama|Qwen3.6 35B-A3B|loop|1796661802|10 | ok | 0.39 | 10.2 | 10.3 | 231 | 40 | 41/41 | 3064 | 305 | 68 | 74 |
| soak|ollama|Qwen3.6 35B-A3B|loop|1796661802|11 | ok | 0.39 | 9.8 | 9.8 | 231 | 40 | 41/41 | 3064 | 305 | 77 | 74 |
| soak|ollama|Qwen3.6 35B-A3B|loop|1796661802|12 | ok | 0.39 | 9.9 | 10.0 | 231 | 40 | 41/41 | 3064 | 305 | 72 | 74 |
| soak|ollama|Qwen3.6 35B-A3B|loop|1796661802|13 | ok | 0.42 | 9.0 | 9.0 | 231 | 40 | 41/41 | 3064 | 305 | 76 | 73 |
| soak|ollama|Qwen3.6 35B-A3B|loop|1796661802|14 | ok | 0.39 | 10.0 | 10.1 | 231 | 40 | 41/41 | 3064 | 305 | 68 | 74 |
| soak|ollama|Qwen3.6 35B-A3B|loop|1796661802|15 | ok | 0.39 | 9.2 | 9.2 | 231 | 40 | 41/41 | 3064 | 305 | 78 | 74 |
| soak|ollama|Qwen3.6 35B-A3B|loop|1796661802|16 | ok | 0.39 | 10.3 | 10.3 | 231 | 40 | 41/41 | 3064 | 305 | 76 | 74 |
| soak|ollama|Qwen3.6 35B-A3B|loop|1796661802|17 | ok | 0.39 | 9.3 | 9.4 | 231 | 40 | 41/41 | 3064 | 305 | 78 | 74 |
| soak|ollama|Qwen3.6 35B-A3B|loop|1796661802|18 | ok | 0.40 | 9.7 | 9.8 | 231 | 40 | 41/41 | 3064 | 305 | 75 | 75 |
| soak|ollama|Qwen3.6 35B-A3B|loop|1796661802|19 | ok | 0.40 | 10.3 | 10.3 | 231 | 40 | 41/41 | 3064 | 305 | 71 | 75 |
| soak|ollama|Qwen3.6 35B-A3B|loop|1796661802|20 | ok | 0.38 | 9.6 | 9.6 | 231 | 40 | 41/41 | 3064 | 305 | 77 | 75 |
| soak|ollama|Qwen3.6 35B-A3B|loop|1796661802|21 | ok | 0.41 | 9.2 | 9.2 | 231 | 40 | 41/41 | 3064 | 305 | 78 | 74 |
| soak|ollama|Qwen3.6 35B-A3B|loop|1796661802|22 | ok | 0.41 | 10.1 | 10.1 | 231 | 40 | 41/41 | 3064 | 305 | 76 | 74 |
| soak|ollama|Qwen3.6 35B-A3B|loop|1796661802|23 | ok | 0.38 | 9.1 | 9.1 | 231 | 40 | 41/41 | 3064 | 305 | 78 | 74 |
| soak|ollama|Qwen3.6 35B-A3B|loop|1796661802|24 | ok | 0.40 | 8.9 | 8.9 | 231 | 40 | 41/41 | 3064 | 305 | 75 | 74 |
| soak|ollama|Qwen3.6 35B-A3B|loop|1796661802|25 | ok | 0.49 | 8.2 | 8.3 | 231 | 40 | 41/41 | 3064 | 305 | 54 | 73 |
| soak|ollama|Qwen3.6 35B-A3B|loop|1796661802|26 | ok | 0.37 | 9.8 | 9.8 | 231 | 40 | 41/41 | 3064 | 305 | 73 | 74 |
| soak|ollama|Qwen3.6 35B-A3B|loop|1796661802|27 | ok | 0.39 | 9.2 | 9.2 | 231 | 40 | 41/41 | 3064 | 305 | 76 | 74 |
| soak|ollama|Qwen3.6 35B-A3B|loop|1796661802|28 | ok | 0.41 | 10.3 | 10.3 | 231 | 40 | 41/41 | 3064 | 305 | 73 | 75 |
| soak|ollama|Qwen3.6 35B-A3B|loop|1796661802|29 | ok | 0.38 | 8.9 | 8.9 | 231 | 40 | 41/41 | 3064 | 305 | 67 | 75 |
| soak|ollama|Qwen3.6 35B-A3B|loop|1796661802|30 | ok | 0.48 | 10.1 | 10.2 | 231 | 40 | 41/41 | 3064 | 305 | 76 | 74 |
| soak|ollama|Qwen3.6 35B-A3B|loop|1796661802|31 | ok | 0.42 | 9.5 | 9.6 | 231 | 40 | 41/41 | 3064 | 305 | 77 | 76 |
| soak|ollama|Qwen3.6 35B-A3B|loop|1796661802|32 | ok | 0.40 | 9.4 | 9.4 | 231 | 40 | 41/41 | 3064 | 305 | 76 | 75 |
| soak|ollama|Qwen3.6 35B-A3B|loop|1796661802|33 | ok | 0.39 | 8.6 | 8.6 | 231 | 40 | 41/41 | 3064 | 305 | 67 | 75 |
| soak|ollama|Qwen3.6 35B-A3B|loop|1796661802|34 | ok | 0.45 | 8.4 | 8.4 | 231 | 40 | 41/41 | 3064 | 305 | 53 | 72 |
| soak|ollama|Qwen3.6 35B-A3B|loop|1796661802|35 | ok | 0.47 | 8.2 | 8.2 | 231 | 40 | 41/41 | 3064 | 305 | 52 | 71 |
| soak|ollama|Qwen3.6 35B-A3B|loop|1796661802|36 | ok | 0.46 | 8.5 | 8.6 | 231 | 40 | 41/41 | 3064 | 305 | 52 | 71 |
| soak|ollama|Qwen3.6 35B-A3B|loop|1796661802|37 | ok | 0.46 | 8.5 | 8.5 | 231 | 40 | 41/41 | 3064 | 305 | 51 | 70 |
| soak|ollama|Qwen3.6 35B-A3B|loop|1796661802|38 | ok | 0.47 | 8.5 | 8.5 | 231 | 40 | 41/41 | 3064 | 305 | 51 | 71 |
| soak|ollama|Qwen3.6 35B-A3B|loop|1796661802|39 | ok | 0.47 | 8.4 | 8.5 | 231 | 40 | 41/41 | 3064 | 305 | 50 | 71 |
| soak|ollama|Qwen3.6 35B-A3B|loop|1796661802|40 | ok | 0.47 | 8.4 | 8.5 | 231 | 40 | 41/41 | 3064 | 305 | 51 | 70 |
| soak|ollama|Qwen3.6 35B-A3B|loop|1796661802|41 | ok | 0.50 | 9.8 | 9.8 | 231 | 40 | 41/41 | 3064 | 305 | 74 | 73 |
| soak|ollama|Qwen3.6 35B-A3B|loop|1796661802|42 | ok | 0.40 | 10.0 | 10.1 | 231 | 40 | 41/41 | 3064 | 305 | 75 | 74 |
| soak|ollama|Qwen3.6 35B-A3B|loop|1796661802|43 | ok | 0.38 | 9.3 | 9.3 | 231 | 40 | 41/41 | 3064 | 305 | 78 | 74 |
| soak|ollama|Qwen3.6 35B-A3B|loop|1796661802|44 | ok | 0.38 | 10.2 | 10.2 | 231 | 40 | 41/41 | 3064 | 305 | 68 | 75 |
| soak|ollama|Qwen3.6 35B-A3B|loop|1796661802|45 | ok | 0.40 | 10.3 | 10.3 | 231 | 40 | 41/41 | 3064 | 305 | 69 | 75 |
| soak|ollama|Qwen3.6 35B-A3B|loop|1796661802|46 | ok | 0.38 | 10.1 | 10.1 | 231 | 40 | 41/41 | 3064 | 305 | 69 | 75 |
| soak|ollama|Qwen3.6 35B-A3B|loop|1796661802|47 | ok | 0.46 | 8.4 | 8.4 | 231 | 40 | 41/41 | 3064 | 305 | 63 | 74 |
| soak|magnitude|Qwen3.6 35B-A3B|coldstart|1796663027 | ok | 105.41 | 2.9 | — | 64 | 40 | — | 3498 | 7402 | 67 | 68 |
| soak|magnitude|Qwen3.6 35B-A3B|loop|1796663456|1 | ok | 10.17 | 5.4 | — | 228 | 40 | — | 3572 | 7401 | 61 | 67 |
| soak|magnitude|Qwen3.6 35B-A3B|loop|1796663456|2 | ok | 10.28 | 8.0 | — | 228 | 40 | — | 3646 | 7401 | 66 | 71 |
| soak|magnitude|Qwen3.6 35B-A3B|loop|1796663456|3 | ok | 10.23 | 8.0 | — | 228 | 40 | — | 3646 | 7401 | 70 | 72 |
| soak|magnitude|Qwen3.6 35B-A3B|loop|1796663456|4 | ok | 10.35 | 7.9 | — | 228 | 40 | — | 3646 | 7401 | 68 | 72 |
| soak|magnitude|Qwen3.6 35B-A3B|loop|1796663456|5 | ok | 10.35 | 7.5 | — | 230 | 40 | — | 3646 | 7401 | 67 | 72 |
| soak|magnitude|Qwen3.6 35B-A3B|loop|1796663456|6 | ok | 10.29 | 7.9 | — | 228 | 40 | — | 3719 | 7401 | 69 | 72 |
| soak|magnitude|Qwen3.6 35B-A3B|loop|1796663456|7 | ok | 10.30 | 8.0 | — | 228 | 40 | — | 3719 | 7401 | 68 | 73 |
| soak|magnitude|Qwen3.6 35B-A3B|loop|1796663456|8 | ok | 10.26 | 8.0 | — | 228 | 40 | — | 3719 | 7401 | 67 | 72 |
| soak|magnitude|Qwen3.6 35B-A3B|loop|1796663456|9 | ok | 10.27 | 7.9 | — | 228 | 40 | — | 3719 | 7401 | 65 | 72 |
| soak|magnitude|Qwen3.6 35B-A3B|loop|1796663456|10 | ok | 10.27 | 8.0 | — | 228 | 40 | — | 3719 | 7401 | 68 | 73 |
| soak|magnitude|Qwen3.6 35B-A3B|loop|1796663456|11 | ok | 10.24 | 7.9 | — | 230 | 40 | — | 3719 | 7401 | 68 | 72 |
| soak|magnitude|Qwen3.6 35B-A3B|loop|1796663456|12 | ok | 10.27 | 8.0 | — | 230 | 40 | — | 3719 | 7401 | 67 | 73 |
| soak|magnitude|Qwen3.6 35B-A3B|loop|1796663456|13 | ok | 10.31 | 8.0 | — | 228 | 40 | — | 3719 | 7401 | 68 | 72 |
| soak|magnitude|Qwen3.6 35B-A3B|loop|1796663456|14 | ok | 10.31 | 8.0 | — | 228 | 40 | — | 3719 | 7401 | 68 | 73 |
| soak|magnitude|Qwen3.6 35B-A3B|loop|1796663456|15 | ok | 10.25 | 8.0 | — | 230 | 40 | — | 3719 | 7401 | 68 | 72 |
| soak|magnitude|Qwen3.6 35B-A3B|loop|1796663456|16 | ok | 10.34 | 7.9 | — | 230 | 40 | — | 3719 | 7401 | 70 | 73 |
| soak|magnitude|Qwen3.6 35B-A3B|loop|1796663456|17 | ok | 10.29 | 7.9 | — | 228 | 40 | — | 3719 | 7401 | 67 | 72 |
| soak|magnitude|Qwen3.6 35B-A3B|loop|1796663456|18 | ok | 10.35 | 8.0 | — | 228 | 40 | — | 3719 | 7401 | 68 | 73 |
| soak|magnitude|Qwen3.6 35B-A3B|loop|1796663456|19 | ok | 10.29 | 7.9 | — | 230 | 40 | — | 3719 | 7401 | 68 | 73 |
| soak|magnitude|Qwen3.6 35B-A3B|loop|1796663456|20 | ok | 10.30 | 7.9 | — | 230 | 40 | — | 3719 | 7401 | 67 | 72 |
| soak|magnitude|Qwen3.6 35B-A3B|loop|1796663456|21 | ok | 10.30 | 8.0 | — | 230 | 40 | — | 3719 | 7401 | 67 | 72 |
| soak|magnitude|Qwen3.6 35B-A3B|loop|1796663456|22 | ok | 10.30 | 7.5 | — | 233 | 40 | — | 3719 | 7401 | 68 | 73 |
| soak|magnitude|Qwen3.6 35B-A3B|loop|1796663456|23 | ok | 10.27 | 7.8 | — | 234 | 40 | — | 3793 | 7401 | 68 | 72 |
| soak|magnitude|Qwen3.6 35B-A3B|loop|1796663456|24 | ok | 10.25 | 7.9 | — | 234 | 40 | — | 3826 | 7401 | 69 | 73 |
| soak|magnitude|Qwen3.6 35B-A3B|loop|1796663456|25 | ok | 10.24 | 7.8 | — | 234 | 40 | — | 3826 | 7401 | 68 | 72 |
| soak|magnitude|Qwen3.6 35B-A3B|loop|1796663456|26 | ok | 10.25 | 7.8 | — | 234 | 40 | — | 3826 | 7401 | 67 | 73 |
| soak|magnitude|Qwen3.6 35B-A3B|loop|1796663456|27 | ok | 10.31 | 7.8 | — | 234 | 40 | — | 3826 | 7401 | 66 | 72 |
| soak|magnitude|Qwen3.6 35B-A3B|loop|1796663456|28 | ok | 10.24 | 7.8 | — | 234 | 40 | — | 3826 | 7401 | 69 | 73 |
| soak|magnitude|Qwen3.6 35B-A3B|loop|1796663456|29 | ok | 10.27 | 7.9 | — | 234 | 40 | — | 3826 | 7401 | 68 | 72 |
| soak|magnitude|Qwen3.6 35B-A3B|loop|1796663456|30 | ok | 10.27 | 7.9 | — | 234 | 40 | — | 3826 | 7401 | 70 | 73 |
| soak|magnitude|Qwen3.6 35B-A3B|loop|1796663456|31 | ok | 10.26 | 7.9 | — | 234 | 40 | — | 3826 | 7401 | 68 | 72 |

</details>

_Versions at report time: Ollama `ollama version is 0.40.19`, Magnitude `0.3.19`, kernel `7.3.3-200.fc44.x86_64`, `mesa-vulkan-drivers-26.2.6-1.fc44.x86_64
mesa-vulkan-drivers-26.2.6-1.fc44.i686`._
