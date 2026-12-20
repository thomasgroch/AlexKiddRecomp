#!/usr/bin/env bash
set -euo pipefail
if [[ $# != 4 ]]; then
    echo "Usage: $0 STAGED_RUNTIME LINUX_ARM64_ARTIFACT VERSION DIST" >&2
    exit 2
fi
stage=$(realpath "$1")
arm=$(realpath "$2")
version=$3
[[ "$version" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]
mkdir -p "$4"
dist=$(realpath "$4")
repo=$(cd "$(dirname "$0")/.." && pwd)
template=$repo/packaging/linux-qemu
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
app=$work/AppDir
mkdir -p "$app"
cp -a "$stage"/{runtime,licenses,setup} "$app/"
install -m 755 "$arm/dmhost" "$app/dmhost-graphics"
cp "$arm"/LICENSE-* "$app/licenses/"
install -m 755 "$template/play.sh" "$app/play.sh"
cp "$template"/{README.md,alexkiddrecomp.png} "$repo/recomplauncher.json" "$app/"
desktop_id=xyz.thomasdev.AlexKiddRecomp
install -Dm644 "$template/AlexKiddRecomp.desktop" "$app/usr/share/applications/$desktop_id.desktop"
ln -s "usr/share/applications/$desktop_id.desktop" "$app/$desktop_id.desktop"
install -Dm644 "$template/AlexKiddRecomp.appdata.xml" "$app/usr/share/metainfo/$desktop_id.appdata.xml"
ln -s play.sh "$app/AppRun"
ln -s alexkiddrecomp.png "$app/.DirIcon"
tag=AlexKiddRecomp-v$version-Linux-x86_64
tar --sort=name --owner=0 --group=0 --numeric-owner -C "$app" -cf - . | xz -T2 -3 > "$dist/$tag.tar.xz"
curl -fLsS --retry 3 https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-x86_64.AppImage -o "$work/appimagetool"
curl -fLsS --retry 3 https://github.com/AppImage/type2-runtime/releases/download/continuous/runtime-x86_64 -o "$work/runtime-x86_64"
(cd "$work" && sha256sum -c <<'CHECKSUMS'
e8c1169c4af66c3184d7ee110713d4be04befe671fa358e2c1591ee840553b03  appimagetool
617aa77314d57c8b8e4fae9c3f0b35af7b30d5529cb69e98f64f92510ed98a46  runtime-x86_64
CHECKSUMS
)
chmod +x "$work/appimagetool"
ARCH=x86_64 APPIMAGE_EXTRACT_AND_RUN=1 "$work/appimagetool" --runtime-file "$work/runtime-x86_64" "$app" "$dist/$tag.AppImage"
