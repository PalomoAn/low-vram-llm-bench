#!/usr/bin/env bash
# Runs every phase in order with a suspend lock, recording the measurement conditions first.
#   ./run-all.sh                                   # uses bench_config.json
#   CFG=bench_config.nodl.json ./run-all.sh        # only models already downloaded
#   EXPECTED_CAP_W=35 ./run-all.sh                 # stop before a phase if the GPU power cap changed (e.g. after a reboot)
# Phases: baseline -> quick -> ladder -> quality -> soak -> agent -> setup -> report.
# Every phase runs with --resume, so rerunning this script continues where it stopped.
cd "$(dirname "$0")"
. ./lib-gpu.sh
export PATH=$HOME/.opencode/bin:$HOME/.magnitude/bin:$PATH
CFG=${CFG:-bench_config.json}
SOAK_MODEL=${SOAK_MODEL:-Qwen3.5 4B}
LOG=bench-results/remaining.log
mkdir -p bench-results
ts() { date '+%F %T'; }
cap_w() { echo $(( $(cat "$H/power1_cap")/1000000 )); }

# Record the measurement conditions in meta.json
CAP=$(cap_w) python3 - <<'PY'
import importlib.machinery, datetime, os
b = importlib.machinery.SourceFileLoader("b", "bench_engines.py").load_module()
b.Store("bench-results", False).meta("conditions", {
    "recorded": datetime.datetime.now().isoformat(timespec="seconds"),
    "gpu_power_cap_w": int(os.environ["CAP"]),
    "thinking": "off (Ollama think=false, Magnitude reasoning_effort=none; models that cannot disable it are flagged via reasoning_chunks)",
    "config": os.environ.get("CFG", "bench_config.json"),
})
print("conditions recorded in bench-results/meta.json")
PY

run() {  # run <phase> [args...]
  if [ -n "${EXPECTED_CAP_W:-}" ] && [ "$(cap_w)" != "$EXPECTED_CAP_W" ]; then
    echo "$(ts) STOP: GPU power cap is $(cap_w) W, not $EXPECTED_CAP_W W (reboot?). Set it again and rerun." | tee -a $LOG; exit 1
  fi
  echo "$(ts) === starting $1 ===" | tee -a $LOG
  systemd-inhibit --what=handle-lid-switch:sleep --why="LLM benchmark $1" \
    python3 -u bench_engines.py "$@" --config "$CFG" --resume --cool-max-s 300 2>&1 | tee -a bench-results/$1.log
  echo "$(ts) === $1 exited (status ${PIPESTATUS[0]}) ===" | tee -a $LOG
}
run baseline --timeout 600
run quick    --timeout 600
run ladder   --timeout 600 --no-stop
run quality  --timeout 600
run soak     --timeout 600 --model "$SOAK_MODEL"
run agent    --force
python3 bench_engines.py setup  --config "$CFG" 2>&1 | tail -3 | tee -a $LOG
python3 bench_engines.py report --config "$CFG" 2>&1 | tee -a $LOG
echo "$(ts) ALL PHASES DONE" | tee -a $LOG
