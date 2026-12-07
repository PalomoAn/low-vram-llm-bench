# Sourced by the shell scripts. Sets D (DRM device dir) and H (its hwmon dir) for the AMD GPU
# with the most VRAM, i.e. the discrete GPU on a laptop with an iGPU.
# Override with GPU_CARD=card1 (or any name under /sys/class/drm).
if [ -n "${GPU_CARD:-}" ]; then
  D=/sys/class/drm/$GPU_CARD/device
else
  D=$(for f in /sys/class/drm/card*/device/mem_info_vram_total; do
        [ -r "$f" ] && echo "$(cat "$f") ${f%/mem_info_vram_total}"
      done | sort -n | tail -1 | cut -d' ' -f2)
fi
if [ -z "$D" ] || [ ! -r "$D/mem_info_vram_total" ]; then
  echo "No amdgpu card found (set GPU_CARD=cardN)." >&2; exit 1
fi
H=$(ls -d "$D"/hwmon/hwmon* 2>/dev/null | head -1)
