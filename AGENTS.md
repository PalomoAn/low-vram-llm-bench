# Instructions for coding agents

This file tells a coding agent how to reproduce this benchmark on a user's machine. Humans can
follow it as a checklist too. Read [README.md](README.md) for what the benchmark answers and
[GUIDE.md](GUIDE.md) for background.

## Ground rules: ask the user first

These change the user's system or reach outside it. Propose the exact command, explain why,
and wait for an explicit yes. Never work around a refusal.

- **Anything with `sudo`**: GPU power cap, `power_dpm_force_performance_level`, kernel
  parameters, systemd overrides for Ollama. Suggest the user run it themselves (`! <cmd>` in
  an agent prompt that supports it).
- **Stopping or restarting the user's services** (Docker stacks, Ollama, Magnitude) and rebooting.
- **Downloading models** (`--pull`, `ollama pull`, `magnitude models pull`): they're large.
- **Deleting or rewriting results.** Copy `bench-results/results.jsonl` to a backup first, every
  time. Never delete a backup.
- **Publishing anything**: pushing, opening issues, posting results.

Things that are fine without asking: reading files and logs, `journalctl`, reading sysfs,
`ollama ps`, `magnitude models list`, running phases the user asked for, unloading models
between tests.

## Repository map

| File | What it is |
|---|---|
| `bench_engines.py` | The suite. `python3 bench_engines.py --help` lists phases and flags. Standard library only. |
| `bench_config.json` | Models, thresholds, prior numbers. Create a fresh one with `init` on new hardware. |
| `bench_config.nodl.json` | Same as above, limited to models that were already downloaded on the original machine. |
| `run-all.sh` | All phases in order, with a suspend lock and `--resume`. |
| `heat-test.sh` | Three long generations; prints speed, peak temperature, clocks. Used to choose a power cap. |
| `lib-gpu.sh` | Finds the AMD GPU with the most VRAM (override: `GPU_CARD=cardN`). |
| `opencode-run` | Wrapper that gives OpenCode a clean environment for the agent phase. |
| `magnitude-repro.py` | Minimal reproduction of the Magnitude long-prompt failure. |
| `moe-cache-bench.py` | Runs llama-server configurations (MoE cache test) with fresh prompts; see `results/moe-cache-setup.md`. |
| `ollama-same-session.py` | The same prompts and measurements against Ollama, for comparison with `moe-cache-bench.py`. |
| `tests/` | Harness tests, no GPU needed: `python3 -m unittest discover -s tests`. Run them after changing `bench_engines.py`. |
| `results/` | The original run's report and raw data. |

Results of a new run go to `bench-results/` (git-ignored). `results.jsonl` is append-only;
`report` rebuilds `report.md` from it at any time.

## Step 1: preflight

Do all of this before the first measurement and report the findings to the user.

1. **Hardware.** `lspci | grep -iE 'vga|3d|display'`, `free -h`, then
   `. ./lib-gpu.sh; echo $D $H` to see which card the scripts will sample. Temperature and power
   sampling only support amdgpu; on other GPUs the temperature columns stay empty and the
   thermal guard can't protect the machine, so tell the user.
2. **Engines.** `ollama --version`, `curl -s localhost:11434/api/version`; for Magnitude,
   `magnitude --version` and `curl -s localhost:10100/health`. Both engines must use the same
   GPU. Check Ollama's log (`journalctl -u ollama | grep -E "Vulkan0|offloaded"`) and, with an
   iGPU present, pin Magnitude with `MESA_VK_DEVICE_SELECT=<vendor:device>`.
3. **Only one engine holds a model at a time.** `ollama ps` and `magnitude models list` must show
   nothing loaded before each test; unload with `ollama stop <tag>` and
   `magnitude models stop <id>`. Two engines sharing 4 GB of VRAM silently spill to the CPU.
4. **Clocks under load.** Run one short generation and read
   `grep '\*' $D/pp_dpm_sclk $D/pp_dpm_mclk` while it runs. Memory must reach its top state.
   If it stays at the lowest state (e.g. 300 MHz) after a suspend/resume, only a reboot fixes
   it; ask the user.
5. **Heat.** Run `./heat-test.sh`. If the peak reaches the abort threshold (90 °C by default) or
   the core clock wanders, recommend a power cap and let the user set it (sudo):
   `echo <watts>000000 | sudo tee $H/power1_cap`. Re-run the heat test to confirm. On the
   original machine, 35 W gave a flat ~78 °C.
6. **Config.** `python3 bench_engines.py init` on a new machine, then fill in models that fit the
   GPU. Check which configured models are downloaded; either the user approves `--pull` or you
   use a config without the missing ones.
7. **Setup check.** `python3 bench_engines.py setup` (read-only) and read the result.

## Step 2: run

**Just want comparable numbers?** Run the standard profile instead of the full suite (about
30-45 minutes; `--pull` downloads the 2.6 GB model, so ask first):

```bash
python3 bench_engines.py standard --pull
python3 bench_engines.py submit --gpu-name "<GPU as the user calls it>"
```

Show the user the printed summary before they open a pull request with the file in
`submissions/`. The full suite below takes hours.


```bash
EXPECTED_CAP_W=<the cap the user set> CFG=bench_config.json ./run-all.sh
```

Run it in a terminal multiplexer (e.g. `tmux new -s bench`) so it survives the agent session.
A full run took about 5.5 hours on the original machine (baseline 25 min, quick 10 min,
ladder 1 h, quality 20 min, soak 2.2 h, agent 1.4 h). Single phases:
`python3 bench_engines.py <phase> --config <cfg> --resume`.

While it runs, check every 30 minutes or so: the phase logs in `bench-results/`, the GPU
temperature and cap, and that the process is alive. Don't run other GPU work in parallel.

### Expected vs unexpected failures

Expected, report them as results:
- Magnitude `HTTP 404 model_not_found` for model families it has no kernels for (Qwen2.5 in 0.3.19).
- Magnitude `sampling distribution is nonfinite` or `device lost` on long prompts on old GPUs,
  together with `amdgpu: ring gfx timeout` in `journalctl -k`.
- Wrong answers in `quality` and `agent`.

Unexpected, investigate before continuing:
- `thermal abort`: heat; stop and revisit the power cap.
- Any Ollama error, Python traceback, or a phase exiting early.
- A `STOP:` line from `run-all.sh`: the power cap changed, usually after a reboot.
- `reasoning_chunks > 0` for a model that should have thinking off.

## Step 3: review the report

`bench-results/report.md` is generated, not proofread. Check before presenting it:

- **Measurement conditions** section: power cap, thinking mode, rows flagged for reasoning.
- **Ladder**: compare cold (fresh prompt) and cached TTFT; don't call a model usable for new
  questions based on the cached number.
- **Version drift** warnings at the top: a phase whose engine version changed mid-run is invalid.
- Implausible values (negative numbers, decode faster than the server's own counter) point to a
  measurement bug; look at the raw rows in `results.jsonl` before trusting a summary.

## Pitfalls that cost the original run hours

- **Thinking models** spend the token budget on hidden reasoning. The suite turns it off; if you
  write your own requests, send `"think": false` (Ollama) or `"reasoning_effort": "none"`.
- **Prompt cache.** Repeating a prompt makes TTFT look tiny after the first run.
- **Suspend.** Closing the lid can suspend the machine mid-run; `run-all.sh` holds a
  `systemd-inhibit` lock, but other scripts don't.
- **Leftover models in VRAM** from a previous test halve the next engine's speed.
- **`magnitude models pull`** returns immediately and downloads in the background; poll
  `magnitude models show <id>` until the installation finishes (including kernel tuning).
- **A failure explained by the first plausible cause** (heat, here) can be something else
  entirely (driver timeouts). Check the kernel log before concluding.
