#!/usr/bin/env bash
# Run in Ubuntu 24.04 amd64 with writable staging and the controller sources.
set -euo pipefail
root=$(realpath "$1")
controller_src=$(realpath "$2")
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
runtime=$root/runtime
metadata=$root/licenses
mkdir -p "$runtime"/{sysroot,tools/usr/bin} "$metadata"
cd "$work"
export DEBIAN_FRONTEND=noninteractive
dpkg --add-architecture arm64
rm -f /etc/apt/sources.list.d/ubuntu.sources
for pocket in noble noble-updates noble-security; do
    printf '%s\n' \
        "deb [arch=amd64] http://archive.ubuntu.com/ubuntu/ $pocket main universe" \
        "deb [arch=arm64] http://ports.ubuntu.com/ubuntu-ports/ $pocket main universe" \
        "deb-src http://archive.ubuntu.com/ubuntu/ $pocket main universe"
done > /etc/apt/sources.list
apt-get update -qq
apt-get install -y --no-install-recommends ca-certificates curl gcc libc6-dev \
    dpkg-dev make meson ninja-build pkg-config python3 python3-yaml libepoxy-dev libdrm-dev libgbm-dev libegl-dev
# The Ubuntu 8.2 build can abort internally on protected GPU buffer pages.
# Reuse Debian's static x86-64 binary while keeping the Ubuntu guest sysroot.
qemu_pool=https://deb.debian.org/debian/pool/main/q/qemu
qemu_version=10.0.13%2Bds-0%2Bdeb13u1
curl -fLsS --retry 3 "$qemu_pool/qemu-user_${qemu_version}_amd64.deb" -o qemu-user.deb
echo 'ca6ede739327a20ae5a3498230c8a3a9a072c586e131bc6bcc1201eb1725e336  qemu-user.deb' | sha256sum -c
dpkg-deb -x qemu-user.deb qemu
install -m 755 qemu/usr/bin/qemu-aarch64 "$runtime/tools/usr/bin/qemu-aarch64-static"
cp -a qemu/usr/share/doc/qemu-user "$metadata/qemu-user"
printf '%s\n' \
    "$qemu_pool/qemu_$qemu_version.dsc" \
    "$qemu_pool/qemu_10.0.13%2Bds.orig.tar.xz" \
    "$qemu_pool/qemu_$qemu_version.debian.tar.xz" > "$metadata/qemu-source-uris.txt"
apt-get -y --download-only --no-install-recommends install \
    libc6:arm64 libsdl2-2.0-0:arm64 libx11-6:arm64 libvulkan1:arm64 mesa-vulkan-drivers:arm64 libastcenc5d:arm64
# SDL's PipeWire driver also needs the client-rt.conf shipped by pipewire-bin.
apt-get download base-files:arm64 pipewire-bin:arm64 libpipewire-0.3-0t64:arm64 \
    libpipewire-0.3-common libpipewire-0.3-modules:arm64 libspa-0.2-modules:arm64 \
    libselinux1:arm64 libpcre2-8-0:arm64
debs=()
for package in /var/cache/apt/archives/*_arm64.deb /var/cache/apt/archives/*_all.deb ./*_arm64.deb ./*_all.deb; do
    [[ -f "$package" ]] || continue
    dpkg-deb -x "$package" "$runtime/sysroot"
    debs+=( "$package" )
done
[[ -e "$runtime/sysroot/lib/ld-linux-aarch64.so.1" ]] || ln -s usr/lib "$runtime/sysroot/lib"
test -r "$runtime/sysroot/lib/ld-linux-aarch64.so.1"
test -r "$runtime/sysroot/usr/share/vulkan/icd.d/virtio_icd.json"
# Preserve the X11 link inside the archive for portable extraction.
if [[ -L "$runtime/sysroot/usr/share/X11/rgb.txt" ]]; then
    ln -sfn ../../../etc/X11/rgb.txt "$runtime/sysroot/usr/share/X11/rgb.txt"
fi
# base-files supplies the Ubuntu license texts and skeleton directories.
rmdir "$runtime/sysroot/root"
chmod -R a+rX "$runtime" "$metadata"
printf 'Package\tVersion\tArchitecture\n' > "$metadata/ubuntu-packages.tsv"
for package in "${debs[@]}"; do
    printf '%s\t%s\t%s\n' "$(dpkg-deb -f "$package" Package)" \
        "$(dpkg-deb -f "$package" Version)" "$(dpkg-deb -f "$package" Architecture)" \
        >> "$metadata/ubuntu-packages.tsv"
    source=$(dpkg-deb -f "$package" Source)
    name=${source%% *}
    name=${name:-$(dpkg-deb -f "$package" Package)}
    if [[ "$source" == *' ('* ]]; then
        version=${source##* (}
        version=${version%)}
    else
        version=$(dpkg-deb -f "$package" Version)
    fi
    printf '%s=%s\n' "$name" "$version"
done | sort -u > "$metadata/ubuntu-source-packages.txt"
mapfile -t sources < "$metadata/ubuntu-source-packages.txt"
apt-get source --print-uris --only-source "${sources[@]}" > "$metadata/ubuntu-source-uris.txt"

# Build native SDL with only its input backend, keeping host-side dependencies small.
sdl_version=$(dpkg-deb -f /var/cache/apt/archives/libsdl2-2.0-0_*_arm64.deb Version)
apt-get source --only-source "libsdl2=$sdl_version"
sdl_source=$(realpath libsdl2-*/)
mkdir sdl-host
(
    cd sdl-host
    "$sdl_source/configure" --disable-shared --enable-static \
        --disable-video --disable-audio --disable-render --disable-haptic \
        --disable-sensor --disable-power
    make -j2
    gcc -O2 -Wall -Wextra -Iinclude -I"$sdl_source/include" \
        "$controller_src/controller-host.c" build/.libs/libSDL2.a -o "$runtime/tools/usr/bin/controller-host" \
        -lm -ldl -pthread
)
cp "$sdl_source/LICENSE.txt" "$metadata/LICENSE-SDL2"

archive=https://gitlab.freedesktop.org/virgl/virglrenderer/-/archive/1.3.0/virglrenderer-1.3.0.tar.gz
curl -fLsS --retry 3 "$archive" -o virglrenderer.tar.gz
echo '065bc56e89e6f631f96101cd62eba0748e48eb888b434edc86e89d05395e76f3  virglrenderer.tar.gz' | sha256sum -c
tar -xzf virglrenderer.tar.gz
meson setup virgl-build virglrenderer-1.3.0 --prefix=/usr --libdir=lib --libexecdir=lib \
    --buildtype=release -Dvenus=true -Dplatforms=egl -Dvideo=false
meson compile -C virgl-build
DESTDIR="$work/virgl-install" meson install -C virgl-build
mkdir -p "$runtime/virgl/usr"/{bin,lib}
install "$work/virgl-install/usr/bin/virgl_test_server" "$runtime/virgl/usr/bin/"
install "$work/virgl-install/usr/lib/virgl_render_server" "$runtime/virgl/usr/lib/"
cp -a "$work/virgl-install/usr/lib"/libvirglrenderer.so* "$runtime/virgl/usr/lib/"
cp virglrenderer-1.3.0/COPYING "$metadata/LICENSE-virglrenderer"
printf '%s\n' "$archive" > "$metadata/virglrenderer-source.txt"
