# Running local LLMs on a 4 GB AMD laptop GPU

A practical guide for laptops with an older AMD GPU (here a Radeon RX 560X 4 GB, Polaris)
on Linux with Ollama. Everything below was measured on one machine (Ryzen 5 2500U, 16 GB RAM,
Fedora 44, Mesa 26.2.6, Ollama 0.40.19); see the [README](README.md) for the full benchmark.

## TL;DR

- **Use a model that fits entirely in VRAM.** Qwen3.5 4B (UD-IQ3_XXS, ~2.6 GB) runs at
  ~18 tok/s; a dense 7B that spills to the CPU drops to 3–8 tok/s.
- **Exception: MoE models.** Qwen3.6 35B-A3B (12.4 GB) runs at ~9 tok/s with only ~3 GB in VRAM,
  because Ollama keeps the experts in RAM. It needs ~11 GB of free RAM and is the only model here
  that solved the harder coding tasks.
- **Cap the GPU's power if it overheats.** Mine reached 90 °C in 30 seconds at the stock 60 W;
  35 W keeps it at ~78 °C for 13 % less speed.
- **Turn thinking off** for everyday use (`"think": false`), or a 4B model spends its whole
  answer budget on hidden reasoning.
- **Long prompts are the real bottleneck**, not generation: a fresh 8k-token prompt takes about
  90 s. Keep prompts short and stay in one conversation so the prompt cache helps.
- **Don't close the lid mid-job.** After suspend/resume my GPU stayed stuck at its lowest clocks
  until a reboot.

## 1. Check what Ollama is using

Ollama 0.40 picks up the dGPU through Vulkan on its own. Check the log after loading a model:

```bash
journalctl -u ollama --since "10 min ago" | grep -E "Vulkan0|offloaded"
```

You want to see your card (`RADV POLARIS11` for an RX 460/560 class GPU) and how many layers
landed on it:

```
using device Vulkan0 (AMD Radeon RX Graphics (RADV POLARIS11)) - 4083 MiB free
offloaded 33/33 layers to GPU
```

`ollama ps` shows the split too: `100% GPU` is what you want; anything like `23%/77% CPU/GPU`
means part of the model runs on the CPU.

The integrated Vega GPU is not used by default, which is what you want: it shares system RAM
and is slower than the dGPU.

## 2. Pick a model that fits

Measured at a 35 W cap, thinking off, decode speed at 1.5k / 4k / 8k context:

| Model | Size | On GPU | Decode | Coding tasks (10) |
|---|---|---|---|---|
| **Qwen3.5 4B UD-IQ3_XXS** | 2.6 GB | 33/33 | **18.0 / 17.5 / 16.8 tok/s** | **9/10** |
| Qwen2.5-Coder 3B | 1.9 GB | 37/37 | ~23 tok/s | 7/10 |
| Qwen2.5-Coder 7B Q3_K_M, `num_gpu 99` | 3.8 GB | 29/29 | 10.5 tok/s | not tested |
| Qwen2.5-Coder 7B Q3_K_M, default | 3.8 GB | 21–23/29 | 8.9 / 8.7 / 7.6 tok/s | not tested |
| Qwen2.5-Coder 7B Q4_K_M | 4.7 GB | 16–18/29 | 7.7 / 5.4 / 3.3 tok/s | not tested |

Coding tasks are 10 small functions with hidden tests, one attempt each, so treat a one-point
difference as noise.

### The big one: a 35B MoE model

| Model | Size | VRAM / RAM | Decode | Fresh prompt 1.5k / 8k | Coding, basic / hard |
|---|---|---|---|---|---|
| **Qwen3.6 35B-A3B UD-IQ2_M** | 12.4 GB | ~3 GB / ~11 GB | **~9 tok/s** at 1.5k–8k | 47 s / 187 s | **10/10, 6/6** |
| Qwen3.5 4B UD-IQ3_XXS, for comparison | 2.6 GB | ~2.6 GB / small | ~18 tok/s | 20 s / 89 s | 9/10, 1/6 |

Mixture-of-experts models only use a few billion parameters per token (about 3B here), so the
part that has to be fast is small. Ollama puts the shared layers on the GPU and the experts in
system RAM, and the result is a 35B model at half the speed of the 4B. On the 6 harder coding
tasks it solved all 6; the 4B solved 1.

What it needs: about 11 GB of free RAM (I stopped my Docker services for the tests), and some
patience: a fresh prompt is read at ~35–45 tok/s, so pasting a 300-line file means 1.5–2 minutes
before the first word. Follow-up questions in the same conversation start in under a second.

```bash
ollama pull hf.co/unsloth/Qwen3.6-35B-A3B-GGUF:UD-IQ2_M   # 11.5 GB model + 0.9 GB vision projector
```

(I imported the same file Magnitude had downloaded instead, with `ollama create` and a Modelfile
containing `FROM <path to the .gguf>`.)

How I use them: the 4B for everyday questions and the coding agent, the 35B for the hard
question the 4B got wrong, a review of one file, or batch jobs overnight.

My pick: **Qwen3.5 4B**. It fits fully, is the fastest of the capable models, and solved the
most tasks. It also supports tool calling and images.

```bash
ollama pull hf.co/unsloth/Qwen3.5-4B-GGUF:UD-IQ3_XXS
```

A 7B can be squeezed fully onto the GPU with `num_gpu 99` at Q3_K_M, but at Q4_K_M it doesn't
fit, and forcing it is slower than letting Ollama split it.

## 3. Heat and the power cap

Watch the GPU while a model is generating:

```bash
D=/sys/class/drm/card1/device          # find yours: grep . /sys/class/drm/card*/device/mem_info_vram_total
H=$(echo $D/hwmon/hwmon*)
watch -n1 "echo temp \$(( \$(cat $H/temp1_input)/1000 )) C; echo busy \$(cat $D/gpu_busy_percent) %; \
  grep '\*' $D/pp_dpm_sclk $D/pp_dpm_mclk; echo cap \$(( \$(cat $H/power1_cap)/1000000 )) W"
```

If the temperature climbs to ~90 °C and the core clock (`pp_dpm_sclk`) starts dropping, the
GPU is throttling. Speed then wanders and long jobs get slower over time. My results with
`heat-test.sh` (three 1024-token generations back to back):

| Power cap | Peak | Core clock | Speed |
|---|---|---|---|
| 60 W (stock) | 90 °C, throttling | 1060–1182 MHz, unstable | ~21 tok/s, dropping |
| 40 W | 84 °C, still rising | 1060 MHz | 20.1 tok/s |
| 35 W | 78 °C, flat | 958 MHz | 18.5 tok/s |

Set a cap (needs root, resets on reboot):

```bash
echo 35000000 | sudo tee /sys/class/drm/card1/device/hwmon/hwmon*/power1_cap   # microwatts
```

Generation on these cards is limited by memory bandwidth more than by the core, so a lower cap
costs less speed than you'd expect. Better cooling helps too: raise the back of the laptop,
keep the lid open, clean the fan. A GPU that goes from 55 to 90 °C in under 30 seconds is
often a sign of dust or old thermal paste.

## 4. Thinking models

Qwen3.5 and similar models "think" before answering. On a 4B model with a small token budget,
that often means the whole answer is hidden reasoning and the visible reply is empty. For
everyday use, turn it off per request:

```bash
curl -s localhost:11434/api/chat -d '{
  "model": "hf.co/unsloth/Qwen3.5-4B-GGUF:UD-IQ3_XXS",
  "messages": [{"role": "user", "content": "Write a Python function that adds two numbers."}],
  "think": false, "stream": false
}'
```

Turn it on (`"think": true`) for harder logic problems and accept the wait. Some models can't
turn reasoning off at all (LFM2.5 always reasons).

## 5. Long prompts and the prompt cache

On this GPU, reading the prompt (prefill) is much slower than writing the answer:

| Prompt size | Time before the first token (Qwen3.5 4B) |
|---|---|
| 1.5k tokens | ~20 s |
| 4k tokens | ~49 s |
| 8k tokens | ~89 s |

But a follow-up request that starts with the same text is fast: Ollama keeps the processed
prompt, and the next turn started in 0.2–0.3 s. In practice:

- Paste the function you care about, not the whole file.
- Stay in one conversation instead of starting fresh each time.
- Set `num_ctx` to what you need (4096–8192); larger contexts cost VRAM.
- Keep the model loaded between requests (`"keep_alive": "30m"`), since loading takes ~10 s.
- Ollama handles one request at a time here: total throughput is the same for 1, 2 or 3
  parallel requests.

## 6. A coding agent on 4 GB

Qwen3.5 4B with [OpenCode](https://opencode.ai) (context 16k, thinking off) fixed real bugs in
small test repos: 8 of 12 attempts across four tasks. It reliably fixed an off-by-one error,
renamed a function across files and fixed a parser bug, but never managed to implement a
missing function from scratch, looping for 80–110 steps instead.

Speed is workable once the conversation is going. The first step has to read OpenCode's
~7k-token system prompt (10–80 s); after that each step starts in 4–6 s thanks to the prompt
cache. A typical successful fix took about one minute. Give the model a context of at least
16k tokens, or the agent's own instructions don't fit.

## 7. Suspend can leave the GPU stuck at low clocks

After closing the lid mid-run and resuming, my GPU ran at 603 MHz core / 300 MHz memory under
full load (instead of 1275 / 1450 MHz), which halved generation speed. Forcing
`power_dpm_force_performance_level` to `high` didn't help; only a reboot did.

Check it while a model is generating:

```bash
grep '\*' /sys/class/drm/card1/device/pp_dpm_sclk /sys/class/drm/card1/device/pp_dpm_mclk
```

To keep a long job from being suspended, run it under an inhibitor lock:

```bash
systemd-inhibit --what=handle-lid-switch:sleep --why="LLM job" <your command>
```

## 8. If you benchmark it yourself

Things that quietly skewed my numbers:

- **Thinking tokens.** Measuring "tokens per second" from the first *visible* token inflated
  speed about 2× on Qwen3.5. Count all generated tokens from the first token of any kind, or
  use Ollama's own `eval_count / eval_duration`.
- **The prompt cache.** Repeating the same prompt makes time to first token look tiny after the
  first run. Report the first (cold) run separately.
- **Heat.** Without a cool-down between runs, each run starts hotter than the last.
- **GPU power state.** Check the clocks; a stuck power state looks like a slow model.

## 9. What about Magnitude?

I compared Ollama with Magnitude 0.3.19 on the same card. With the same Qwen3.5 4B file it
decoded at 13 tok/s vs 18 on Ollama, read prompts about 4× slower, and prompts above ~2k tokens
often failed (`nonfinite` / `device lost`) because of GPU job timeouts on this older GPU. As a coding agent it solved 0 of 12 attempts, all ending in backend errors.
Its MoE support did run LFM2.5 8B-A1B at ~18 tok/s, which is interesting, but only up to ~4k
tokens of context. With the 35B MoE, where it was expected to have the edge, it ran at 6–8 tok/s
against ~9 on Ollama, and a 4k-token prompt made it run out of VRAM and hang without an error.
On this hardware, Ollama is the better choice. Details are in the [README](README.md).
