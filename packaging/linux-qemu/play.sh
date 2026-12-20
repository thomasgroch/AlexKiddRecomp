#!/usr/bin/env bash
# Launch the experimental Linux build; host components and player data are separate.
set -euo pipefail
die(){ printf '%s\n' "$*" >&2; exit 2; }
bad_game(){
  [[ "${RECOMPLAUNCHER:-}" == 1 ]] || die "$@"
  printf '%s\n' "$*" >&2
  exit 64
}
[[ "$(uname -s):$(uname -m)" == Linux:x86_64 ]] || die "Requires Linux x86-64."
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
if [[ "${1:-}" == --prepare ]]; then
  shift
  setup=$here/setup
  export PYTHONPATH="$setup/site" PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1
  exec "$setup/python/bin/python3" -B "$setup/prepare.py" "$@"
fi
d=${RECOMPLAUNCHER_DATA:-${XDG_DATA_HOME:-"$HOME/.local/share"}/alex-kidd-recomp-qemu}
[[ "$d" == /* ]] || die "Expected an absolute data path."
selected=
if [[ "${1:-}" == --play-prepared ]]; then
  shift
  [[ -n "${RECOMPLAUNCHER_DATA:-}" ]] || die "The launcher needs to provide its data directory."
  umask 077
  mkdir -p -- "$d"
  exec 9>>"$d/run.lock"
  flock -n 9 || die "Another instance is using these saves."
  IFS= read -r -d '' selected < "$d/prepared.path" ||
    bad_game "Run Easy Setup to select the .nup or prepared Linux-Recomp folder."
  [[ "$selected" == /* ]] || selected=$d/$selected
  set -- "$selected" "$@"
fi
[[ $# -ge 1 && -e "$1" ]] || bad_game "Select the prepared Linux-Recomp folder for your Switch 1.1.0 dump."
if [[ -f "$1" && "${1##*/}" == shaders.dmsv ]]; then
  set -- "$(dirname -- "$1")" "${@:2}"
fi
[[ -d "$1" ]] || bad_game "Select the prepared folder, or its shaders.dmsv helper file."
game=$(realpath -- "$1"); shift
if [[ "${1:-}" == --ultrawide ]]; then
  export ALEX_KIDD_ULTRAWIDE=1
  shift
fi
b=${ALEX_KIDD_RUNTIME:-"$here/runtime"}
[[ -d "$b" ]] || die "Missing experimental Linux runtime: $b"
b=$(realpath -- "$b")
[[ -d "$game/RomFS" && -d "$game/mods" && -f "$game/shaders.dmsv" && -r "$game/shaders.dmsv" ]] ||
  bad_game "The selected folder must contain RomFS/, mods/, and shaders.dmsv from Switch 1.1.0."
for module in main subsdk0 sdk; do
  [[ -f "$game/mods/$module.patched.bin" && -s "$game/mods/$module.patched.bin" ]] ||
    bad_game "Missing mods/$module.patched.bin. Prepare the Switch 1.1.0 modules for Linux ARM64."
done
qemu=$b/tools/usr/bin/qemu-aarch64-static
host=$here/dmhost-graphics
[[ -x "$host" ]] || host=$b/dmhost-graphics
virgl=$b/virgl/usr/bin/virgl_test_server
render=$b/virgl/usr/lib/virgl_render_server
for f in "$qemu" "$virgl" "$render" "$host" "$b/tools/usr/bin/controller-host"; do [[ -x "$f" ]] || die "Missing executable: $f"; done
host_icd=${ALEX_HOST_VK_ICD:-${VK_DRIVER_FILES:-}}
guest_icd=$b/sysroot/usr/share/vulkan/icd.d/virtio_icd.json
[[ -r "$guest_icd" ]] || die "Missing bundled Venus Vulkan configuration."
[[ -n "${DISPLAY:-}" ]] || die "Start from an X11 or XWayland desktop session."
umask 077
mkdir -p -- "$d/saves" "$d/cache"
export XDG_CACHE_HOME="$d/cache"
if [[ -z "$selected" ]]; then
  exec 9>>"$d/run.lock"
  flock -n 9 || die "Another instance is using these saves."
fi
cd "$d"; ulimit -c 0
run=$(mktemp -d "${XDG_RUNTIME_DIR:-/tmp}/alex-kidd-catalog.XXXXXX")
server=
controller=
cleanup() {
  if [[ -n "$server" ]]; then kill "$server" 2>/dev/null || true; wait "$server" 2>/dev/null || true; fi
  if [[ -n "$controller" ]]; then kill "$controller" 2>/dev/null || true; wait "$controller" 2>/dev/null || true; fi
  rm -f -- "$run/venus.sock" "$run/controller.sock"; rmdir -- "$run" 2>/dev/null || true
}
trap cleanup EXIT
export VTEST_SOCKET_NAME="$run/venus.sock" RENDER_SERVER_EXEC_PATH="$render"
driver_env=()
[[ -z "$host_icd" ]] || driver_env=( "VK_DRIVER_FILES=$host_icd" )
env "${driver_env[@]}" LD_LIBRARY_PATH="$b/virgl/usr/lib" "$virgl" \
  --no-fork --no-virgl --venus --socket-path "$VTEST_SOCKET_NAME" >venus.log 2>&1 9>&- &
server=$!
for _ in {1..35}; do [[ -S "$VTEST_SOCKET_NAME" ]] && break; sleep 0.1; done
[[ -S "$VTEST_SOCKET_NAME" ]] || die "Venus did not start; see $d/venus.log"
export VK_DRIVER_FILES="$guest_icd" VN_DEBUG=vtest
export SDL_VIDEODRIVER=${SDL_VIDEODRIVER:-x11}
export DM_VK_NEON_COPY=${DM_VK_NEON_COPY:-1}
# The max CPU advertises MOPS, which QEMU 8.2 cannot reliably restart
# when a bulk write hits a write-protected guest page. Use a profile
# without MOPS for predictable copies across QEMU versions.
export QEMU_CPU=${QEMU_CPU:-neoverse-n1}
export DM_ROOT="$d" DM_ROMFS="$game/RomFS" DM_VK_SHADERS="$game/shaders.dmsv"
export DM_SAVE="$d/saves" DM_TEMP="$d/cache"
if [[ -n "${RECOMPLAUNCHER_DATA:-}" ]]; then
  # The guest adds suffixes to DM_TEMP for its cache and system-data directories.
  export DM_TEMP="$d/cache/guest"
  mkdir -p -- "$DM_TEMP"
fi
audio_runtime=${XDG_RUNTIME_DIR:-/run/user/$(id -u)}
if [[ -S "$audio_runtime/${PIPEWIRE_REMOTE:-pipewire-0}" ]]; then
  export XDG_RUNTIME_DIR="$audio_runtime"
  export SDL_AUDIODRIVER=${SDL_AUDIODRIVER:-pipewire}
  guest_lib=$b/sysroot/usr/lib/aarch64-linux-gnu
  export PIPEWIRE_CONFIG_DIR="$b/sysroot/usr/share/pipewire"
  export PIPEWIRE_MODULE_DIR="$guest_lib/pipewire-0.3" SPA_PLUGIN_DIR="$guest_lib/spa-0.2"
else
  export SDL_AUDIODRIVER=${SDL_AUDIODRIVER:-pulseaudio}
fi
export PULSE_SERVER=${PULSE_SERVER:-unix:/run/user/$(id -u)/pulse/native}
export ALEX_KIDD_CONTROLLER_SOCKET="$run/controller.sock"
"$b/tools/usr/bin/controller-host" "$ALEX_KIDD_CONTROLLER_SOCKET" >controller.log 2>&1 9>&- &
controller=$!
printf 'Game log: %s/game.log\n' "$d"
"$qemu" -L "$b/sysroot" "$host" "$game/mods" "$@" >game.log 2>&1
