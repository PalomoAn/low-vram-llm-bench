#!/usr/bin/env bash
# Full-GPU heat test: three back-to-back 1024-token generations on Ollama, reporting
# speed per generation, peak temperature and the core clocks seen. Use it to pick a power cap.
#   ./heat-test.sh                      # default model below
#   MODEL=qwen2.5-coder:3b ./heat-test.sh
cd "$(dirname "$0")"
. ./lib-gpu.sh
M=${MODEL:-hf.co/unsloth/Qwen3.5-4B-GGUF:UD-IQ3_XXS}
echo "gpu=$D  cap=$(( $(cat $H/power1_cap)/1000000 )) W  start=$(( $(cat $H/temp1_input)/1000 )) °C  model=$M"
curl -s localhost:11434/api/generate -d "{\"model\":\"$M\",\"prompt\":\"hi\",\"stream\":false,\"think\":false,\"options\":{\"num_ctx\":4096,\"num_predict\":1}}" >/dev/null
OUT=$(mktemp); ( while :; do echo "$(cat $H/temp1_input) $(grep '\*' $D/pp_dpm_sclk | tr -d ' *')"; sleep 0.5; done ) > $OUT & SP=$!
for i in 1 2 3; do
  curl -s localhost:11434/api/generate -d "{\"model\":\"$M\",\"prompt\":\"Write a long, detailed Python tutorial about data structures with many code examples.\",\"stream\":false,\"think\":false,\"options\":{\"num_ctx\":4096,\"num_predict\":1024}}" \
   | python3 -c "import json,sys;r=json.load(sys.stdin);print(f'  gen $i: {r[\"eval_count\"]/r[\"eval_duration\"]*1e9:.1f} tok/s, {r[\"eval_duration\"]/1e9:.0f} s')"
  echo "    temp now $(( $(cat $H/temp1_input)/1000 )) °C"
done
kill $SP; echo "peak=$(( $(awk '{print $1}' $OUT | sort -n | tail -1)/1000 )) °C   sclk seen: $(awk '{print $2}' $OUT | sort | uniq -c | sort -rn | head -3 | tr '\n' ' ')"
rm $OUT; curl -s localhost:11434/api/generate -d "{\"model\":\"$M\",\"keep_alive\":0}" >/dev/null
