#!/usr/bin/env bash
set -euo pipefail

if [[ $# != 3 ]]; then
  echo "Usage: $0 NX2ANDROID NUP_SOURCE SETUP_DIR" >&2
  exit 2
fi
repo=$(cd "$(dirname "$0")/.." && pwd)
nx=$1/nxnative
nup=$2
out=$3
mkdir -p "$out"
out=$(realpath "$out")
python_version=3.14.2
uv python install --no-bin --install-dir "$out/interpreter" "$python_version"
mv "$out/interpreter"/cpython-"$python_version"-linux-x86_64-gnu "$out/python"
rm -rf -- "$out/interpreter"
uv pip install --python "$out/python/bin/python3" --target "$out/site" --only-binary :all: \
  capstone==5.0.9 lz4==4.4.5 zstandard==0.26.0
cp -a "$nup/tools/nup/nup" "$out/site/"
cp "$nup/LICENSE" "$out/LICENSE-nup"
cp "$nx/LICENSE" "$out/LICENSE-nxnative"
cp "$nx/dm/third_party/ryujinx/LICENSE.txt" "$out/LICENSE-ryujinx"
install -m 755 "$repo/packaging/linux-qemu/run-translator" "$out/"
cp "$repo/packaging/linux-qemu/prepare.py" "$out/"
mkdir -p "$out"/dm/{tools,games,gfx/tools,android/tools}
cp "$nx"/dm/tools/{patch_nso,nso_asm,nso,nso_code,nso_syms,sdk_patches}.py "$out/dm/tools/"
cp "$nx/dm/games/game.py" "$out/dm/games/"
cp "$nx"/dm/gfx/tools/{shader_split,unityfs,uepak,smash_arc,dmsh_chain,dmsh_facts}.py "$out/dm/gfx/tools/"
cp "$nx/dm/android/tools/shader_vk.py" "$out/dm/android/tools/"
cp -a "$repo/profiles" "$out/"
dotnet publish "$nx/dm/gfx/tools/dmsh_xlate/dmsh_xlate.csproj" --configuration Release \
  --runtime linux-x64 --self-contained true --output "$out/translator"
dotnet_root=${DOTNET_ROOT:-$(dirname "$(realpath "$(command -v dotnet)")")}
cp "$dotnet_root/LICENSE.txt" "$out/translator/LICENSE-dotnet.txt"
cp "$dotnet_root/ThirdPartyNotices.txt" "$out/translator/ThirdPartyNotices-dotnet.txt"
DOTNET_SYSTEM_GLOBALIZATION_INVARIANT=1 "$out/translator/dmsh_xlate" --source-sha
