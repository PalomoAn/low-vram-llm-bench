# llama.cpp MoE cache test: setup

How the numbers in [moe-cache.jsonl](moe-cache.jsonl) and the README section
"llama.cpp MoE cache on a 4 GB Vulkan GPU" were produced, on 2026-12-08.

## Versions

| | |
|---|---|
| llama.cpp | `0a59041a37667478c8dd35f5b37ed264455372ef` (2026-12-08, build 200, `b13085-27-g0a59041`), includes the MoE cache PRs ggml-org/llama.cpp#29887 and #33698 |
| Compiler | GCC 16.2.1, CMake 4.3.0, glslc 2026.1, Vulkan headers 1.4.341 (Fedora 44 container) |
| OS | Fedora 44, kernel 7.3.3-200.fc44.x86_64 |
| Vulkan driver | Mesa 26.2.6 (RADV POLARIS11), vulkan-loader 1.4.341 |
| Python | 3.14.10 |
| Model | Qwen3.6-35B-A3B-UD-IQ2_M.gguf (unsloth), 11,522,702,304 bytes, sha256 `2be7ef1ed7e1af8b10d3829102cf9a6c2bd5ddb64d675b4ece23a60799403d43`, the same file as the Ollama tag `qwen3.6-35b-a3b:ud-iq2_m` |
| GPU | Radeon RX 560X 4 GB (`1002:67ef`), 35 W cap, PCIe 3.0 (link switches between 2.5 and 8 GT/s with load) |
| CPU / RAM | Ryzen 5 2500U (4 cores / 8 threads), 16 GB (14.5 GiB usable) |

## Does the MoE cache work on Vulkan?

Yes. The cache (`src/llama-moe-cache.cpp`) is backend-independent: it only uses ggml backend calls
(`ggml_backend_tensor_set_async`, events, `ggml_backend_supports_op`) and turns itself off per
layer if the device can't run `MUL_MAT_ID` on the cached experts or `GET_ROWS` on the I32 slot map.
The Vulkan backend supports both for the IQ2/IQ3 types in this model. Only the in-place pinning
of mmap'd experts (`cudaHostRegister`) is CUDA-specific; on Vulkan the experts stay pageable with
the default `-lm auto` (mmap). The PR author notes that batched uploads aren't fully optimised on
Vulkan yet.

## Build

Built in a rootless podman container (the host has no C++ toolchain), not installed:

```bash
git clone https://github.com/ggml-org/llama.cpp.git ~/src/llama.cpp
cd ~/src/llama.cpp && git config core.autocrlf false
podman run --rm --memory 6g --userns=keep-id -v $PWD:/src:Z -w /src localhost/ollama-vk-build:latest sh -c '
  cmake -S . -B build -G Ninja -DGGML_VULKAN=ON -DGGML_NATIVE=ON -DCMAKE_BUILD_TYPE=Release \
        -DLLAMA_OPENSSL=OFF -DLLAMA_CURL=OFF -DLLAMA_BUILD_TESTS=OFF &&
  cmake --build build -j 4 --target llama-server llama-cli llama-bench'
```

The RPATH points at the container path, so the binaries need `LD_LIBRARY_PATH=build/bin` on the host.

## GPU selection

```bash
export MESA_VK_DEVICE_SELECT=1002:67ef MESA_VK_DEVICE_SELECT_FORCE_DEFAULT_DEVICE=1
```

`llama-server --list-devices` and every server log show one Vulkan device,
`Vulkan0 : AMD Radeon RX Graphics (RADV POLARIS11) (4096 MiB, 4085 MiB free)`; the Vega iGPU
(RAVEN) is not listed.

## Conditions

- Docker (14 containers) and Ollama stopped; nothing else on the GPU. 11.5–12.9 GiB of RAM available during the runs.
- 35 W power cap, checked on every request (`power_cap_w` in the JSONL). **The cap resets to the
  60 W default when the idle dGPU runtime-suspends and wakes up**, so runtime PM was turned off for the test:
  `echo on | sudo tee /sys/class/drm/card1/device/power/control` (undo with `auto`, or reboot).
- Fresh boot. Before the reboot the GPU was stuck at 603 MHz core / 300 MHz memory after a
  suspend/resume (llama-bench pp512 54 vs 101 tok/s after the reboot); a first attempt at these
  measurements was discarded for that reason.
- Memory clock reached 1450 MHz during every request (`mclk_seen`); peak temperature 76 °C.
- Suspend blocked with `gnome-session-inhibit --inhibit suspend:idle`.

## Benchmark command

```bash
cd ~/Documents/benchmark   # this repo
export LD_LIBRARY_PATH=~/src/llama.cpp/build/bin MESA_VK_DEVICE_SELECT=1002:67ef MESA_VK_DEVICE_SELECT_FORCE_DEFAULT_DEVICE=1
python3 moe-cache-bench.py --server ~/src/llama.cpp/build/bin/llama-server \
    --model Qwen3.6-35B-A3B-UD-IQ2_M.gguf --out results/moe-cache.jsonl --logdir <dir>               # A–E
python3 moe-cache-bench.py ... --configs F,G                                                         # F, G
```

Each configuration starts its own server:

```
llama-server -m Qwen3.6-35B-A3B-UD-IQ2_M.gguf -c 8192 -t 4 -np 1 --jinja --no-webui -lv 4 \
    --host 127.0.0.1 --port 8090 <config args>
```

| | Config args |
|---|---|
| A | none (default `--fit on`: all 41 layers on the GPU, the experts of 5 of them too) |
| B | `-cmoe` |
| C | `-cmoe --moe-cache-mib 400 --moe-cache-cpu-share 1` |
| D | `-cmoe --moe-cache-mib 600 --moe-cache-cpu-share 1` |
| E | `-cmoe --moe-cache-mib 400 --moe-cache-cpu-share 0` |
| F | `-cmoe --moe-cache-mib 1728 --moe-cache-cpu-share 0.8` (recommended by `moe-cache-tune.py`) |
| G | `-cmoe --moe-cache-mib 1728 --moe-cache-cpu-share 0.95` (the tuner's fastest measured run) |

Requests: OpenAI-style streaming `/v1/chat/completions`, thinking off
(`chat_template_kwargs: {"enable_thinking": false}`; 0 reasoning chunks in all runs), temperature 0,
seed 42, `max_tokens` 128 with `ignore_eos` (exactly 128 tokens every run), `cache_prompt: false`
and a unique first line, so every TTFT is a cold prompt. Prompts are the Python chunks from
`magnitude-repro.py`: 1513 and 4157 tokens. 3 runs per size, 20 s pause between requests.
Decode tok/s is measured from the first streamed token to the end and matches the server's own
`predicted_per_second` to 0.01.

RAM: the server RSS (10.3–12.2 GiB) is mostly the mmap'd model file, i.e. page cache;
`MemAvailable` never dropped below 11.5 GiB.

## Cache statistics (from the `-lv 4` server logs, all 6 requests of each config)

| | Cache | Decode hit rate | Misses on the CPU | Uploaded in decode |
|---|---|---|---|---|
| C | 398 MiB, share 1 | 8.8 % | 99.8 % | 0.4 GiB |
| D | 599 MiB, share 1 | 13.3 % | 99.7 % | 0.6 GiB |
| E | 398 MiB, share 0 | 42.6 % | 0 % | 126.7 GiB |
| F | 1727 MiB, share 0.8 | 76.8 % | 77.4 % | 11.6 GiB |
| G | 1727 MiB, share 0.95 | 74.9 % | 92.1 % | 4.4 GiB |

The cache holds 4–19 % of the 9314 MiB of experts. With share 1 it fills once and never changes,
so its contents reflect whatever was routed first; with share < 1 it keeps uploading some misses,
which keeps it current.

## moe-cache-tune.py

```bash
cd ~/src/llama.cpp
python3 scripts/moe-cache-tune.py --out <dir> --markdown -- \
    build/bin/llama-server -m Qwen3.6-35B-A3B-UD-IQ2_M.gguf -cmoe -t 4 -c 8192 -np 1 --jinja
```

Run with a watchdog that would have stopped it above 90 °C or on a cap change (peak 75 °C, cap 35 W
throughout). The tuner generates 512–2048 tokens from a short prompt, so its numbers are higher than
the 1.5k/4k-prompt measurements above. Output:

```
9314 MiB of experts, Vulkan0 4084 MiB free, cache up to 1752 MiB
```

| cache MiB | share | t/s | hits |
|---:|---:|---:|---:|
| 896 | 0 | 7.4 | 67% |
| 896 | 0.5 | 7.3 | 58% |
| 896 | 0.95 | 9.1 | 56% |
| 1728 | 0 | 9.2 | 79% |
| 1728 | 0.5 | 9.4 | 74% |
| 1728 | 0.95 | 10.4 | 73% |

machine: uploads 1.2 GiB/s, CPU 2.9 GiB/s, CPU part 6.50 ms, overlap 11.8 ms/GiB, rest 57.71 ms per token, fit within 2.6%

predicted t/s, warm cache:

| cache MiB | 0 | 0.5 | 0.8 | 0.9 | 0.95 | 0.98 |
|---:|---:|---:|---:|---:|---:|---:|
| 448 | 5.4 | 6.4 | 7.4 | **7.7** | 7.9 | 7.9 |
| 896 | 6.9 | 7.7 | **8.6** | 8.9 | 9.0 | 8.9 |
| 1728 | 9.3 | 9.8 | **10.5** | 10.6 | 10.6 | 10.3 |

recommended: `--moe-cache-mib 1728 --moe-cache-cpu-share 0.8` (10.5 t/s, 9.3 with share 0)

## Baseline

The Ollama numbers (Ollama 0.40.19, same GGUF, 35 W) are from the main run of 2026-12-06/07 in
[report.md](report.md); Ollama was not re-measured in this session.
