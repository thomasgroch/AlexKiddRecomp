#!/usr/bin/env bash
# Smoke test for an existing ARM64 runtime on Linux x86-64; no project files or saves are modified.
set -euo pipefail
if [[ ${1:-} == --help ]]; then
  echo 'Usage: bash tools/smoke-linux-x86-64.sh RUNTIME_DIR [SECONDS]'
  echo 'Needs Xvfb, NVIDIA Vulkan, QEMU user-mode, and the prepared ARM64/Venus runtime.'
  exit 0
fi
[[ $# -ge 1 && $# -le 2 ]] || { echo 'Pass RUNTIME_DIR [SECONDS]' >&2; exit 2; }
[[ $(uname -m) == x86_64 ]] || { echo 'Requires an x86-64 Linux host' >&2; exit 2; }
base=$(realpath -- "$1")
seconds=${2:-90}
[[ $seconds =~ ^[1-9][0-9]{0,3}$ ]] && ((seconds <= 600)) || { echo 'SECONDS must be 1–600' >&2; exit 2; }
qemu=$base/tools/usr/bin/qemu-aarch64-static
dmhost=$base/dmhost-graphics
virgl=$base/virgl/usr/bin/virgl_test_server
render_server=$base/virgl/usr/lib/virgl_render_server
guest_icd=$base/sysroot/usr/share/vulkan/icd.d/virtio_icd.json
host_icd=${ALEX_HOST_VK_ICD:-/usr/share/vulkan/icd.d/nvidia_icd.json}
for p in "$qemu" "$dmhost" "$virgl" "$render_server"; do
  [[ -x $p ]] || { printf 'Missing executable: %s\n' "$p" >&2; exit 2; }
done
for p in "$guest_icd" "$host_icd" "$base/shaders.dmsv"; do
  [[ -r $p ]] || { printf 'Missing input: %s\n' "$p" >&2; exit 2; }
done
[[ -d $base/RomFS && -d $base/mods ]] || { echo 'Missing RomFS or mods directory' >&2; exit 2; }
command -v xvfb-run >/dev/null
ulimit -c 0
work=$(mktemp -d /tmp/alexkidd-smoke.XXXXXX)
printf 'Test output: %s\n' "$work"
mkdir "$work"/{saves,temp,shots}
cd "$work"
for f in vk_pipeline_cache.bin vk_pipelines.bin; do
  if [[ -f $base/$f ]]; then cp -- "$base/$f" "./$f"; fi
done
export VTEST_SOCKET_NAME="$work/venus.sock" RENDER_SERVER_EXEC_PATH="$render_server"
VK_DRIVER_FILES="$host_icd" LD_LIBRARY_PATH="$base/virgl/usr/lib" "$virgl" \
  --no-fork --no-virgl --venus --socket-path "$VTEST_SOCKET_NAME" > venus.log 2>&1 &
pid=$!
trap 'kill "$pid" 2>/dev/null || true; wait "$pid" 2>/dev/null || true' EXIT
for _ in {1..30}; do [[ -S $VTEST_SOCKET_NAME ]] && break; sleep 0.1; done
[[ -S $VTEST_SOCKET_NAME ]] || { echo 'Venus failed to start; see venus.log' >&2; exit 1; }
export VK_DRIVER_FILES="$guest_icd" VN_DEBUG=vtest SDL_VIDEODRIVER=x11
export DM_ROOT="$work" DM_ROMFS="$base/RomFS" DM_VK_SHADERS="$base/shaders.dmsv"
export DM_SAVE="$work/saves" DM_TEMP="$work/temp"
export DM_VK_SHOT=${ALEX_SMOKE_FRAMES:-150,600,1200,1500} DM_VK_SHOT_DIR="$work/shots"
export SDL_AUDIODRIVER=dummy DM_AUDIO_MUTE=1
if [[ -n ${ALEX_SMOKE_KEYS:-} ]]; then export DM_KEYS="$ALEX_SMOKE_KEYS"; fi
status=0
xvfb-run -a -s '-screen 0 1280x720x24' timeout -k 5s "${seconds}s" \
  "$qemu" -L "$base/sysroot" "$dmhost" "$base/mods" > game.log 2>&1 || status=$?
grep -E 'GPU Virtio|frame [0-9]+ written|presents shown|CRASH|FATAL|graceful exit' game.log | tail -14 || true
if ((status == 124)) && grep -q 'graceful exit done' game.log &&
    grep -Eq 'presents shown [1-9][0-9]*|frame [0-9]+ written' game.log &&
    ! grep -Eq 'CRASH|FATAL' game.log; then
  echo 'Smoke test passed: graphics presented; planned timeout exited cleanly.'
  exit 0
fi
printf 'Smoke test not verified (process exit %s). See %s/game.log\n' "$status" "$work" >&2
exit 1
