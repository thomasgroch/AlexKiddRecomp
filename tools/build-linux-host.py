#!/usr/bin/env python3
"""Build the Linux arm64 host after applying linux-arm64-headless.patch."""
import argparse
import json
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import shlex
import subprocess
import struct
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("nx2android", type=Path, help="patched nx2android checkout")
    parser.add_argument("--out", type=Path, default=Path("build/linux-arm64"))
    parser.add_argument("--desktop", action="store_true", help="build the SDL2 and Vulkan runtime")
    parser.add_argument("--jobs", type=int, default=os.cpu_count() or 1)
    args = parser.parse_args()
    dm = args.nx2android.resolve() / "nxnative/dm"
    out = args.out.resolve()
    objects_dir = out / "obj"
    objects_dir.mkdir(parents=True, exist_ok=True)
    game = "010025D01221A000"
    repo = Path(__file__).resolve().parents[1]
    profiles = repo / "profiles"
    env = {**os.environ, "DM_GAMES_DIR": str(profiles), "DM_GAMES_FIRST": "1"}
    subprocess.run(
        [sys.executable, dm / "games/game.py", "header", game, out / "game_profile.h"],
        env=env,
        check=True,
    )

    compat = dm / "android/compat"
    vpx = dm / "third_party/libvpx"
    vpx_includes = [f"-I{vpx}", f"-I{vpx / 'config'}"]
    includes = [
        compat / "include", dm / "host", dm / "gfx/nvn", dm / "gfx/tex",
        dm / "gfx/nvn/include", dm / "third_party/stb_vorbis", out,
    ]
    c_flags = [
        "-O2", "-D_GNU_SOURCE", "-DDM_LINUX=1", "-ffixed-x18",
        "-include", "stdbool.h", "-include", "darwin_compat.h",
        *[f"-I{path}" for path in includes], *vpx_includes,
    ]
    cc = shlex.split(os.environ.get("CC", "clang"))
    source_patterns = ["host/*.c", "gfx/*.c", "gfx/nvn/*.c", "gfx/tex/*.c"]
    platform_sources = [dm / "linux/media_headless.c"]
    libraries = ["-pthread", "-ldl", "-lm"]
    if args.desktop:
        linux_package = repo / "packaging/linux-qemu"
        version = os.environ.get("RELEASE_VERSION") or (linux_package / "VERSION").read_text(encoding="utf-8").strip()
        result = subprocess.run(["git", "-C", repo, "rev-parse", "--short=8", "HEAD"],
                                capture_output=True, text=True, check=False)
        commit = result.stdout.strip() if result.returncode == 0 else "unknown"
        (out / "recomp_build.h").write_text(
            f"#define RECOMP_VERSION {json.dumps('v' + version)}\n"
            f"#define RECOMP_COMMIT {json.dumps(commit)}\n", encoding="utf-8")
        subprocess.run(
            [sys.executable, dm / "android/tools/android_profile.py", "header",
             game, out / "android_profile.h"],
            env=env,
            check=True,
        )
        c_flags += ["-DDM_LINUX_DESKTOP=1", f"-I{dm / 'linux'}", f"-I{dm / 'android'}",
                    f"-I{dm / 'third_party/vulkan-headers/include'}"]
        c_flags += shlex.split(subprocess.check_output(["pkg-config", "--cflags", "sdl2"], text=True))
        libraries += shlex.split(subprocess.check_output(["pkg-config", "--libs", "sdl2"], text=True))
        source_patterns.append("android/gfx_vk*.c")
        bridge = linux_package / "controller-guest.c"
        platform_sources += [dm / "linux/front_sdl.c", dm / "linux/audio_sdl.c",
                             dm / "linux/menu_x11.c", dm / "linux/ultrawide.c", bridge]
        libraries += ["-lastcenc", "-lstdc++", "-lX11"]
        for shader in sorted((dm / "android/shaders").glob("*.*")):
            spv = out / (shader.name + ".spv")
            subprocess.run(["glslc", "--target-env=vulkan1.1", "-O", shader, "-o", spv], check=True)
            words = ", ".join(hex(word) for (word,) in struct.iter_unpack("<I", spv.read_bytes()))
            name = shader.name.replace(".", "_")
            (out / (name + ".spv.h")).write_text(
                f"static const uint32_t {name}_spv[] = {{{words}}};\n", encoding="utf-8"
            )
    else:
        platform_sources += [dm / "linux/front_headless.c", dm / "android/gfx_null.c"]
    sources = [
        (source, c_flags)
        for pattern in source_patterns
        for source in sorted(dm.glob(pattern))
        if source.name != "hle_movie_avc.c"
    ]
    for source in (
        compat / "darwin_compat.c", compat / "darwin_symbols.c", compat / "sha256.c",
        dm / "android/gfx_common.c", *platform_sources,
    ):
        sources.append((source, c_flags))
    sources.extend((source, ["-O2", *vpx_includes]) for source in sorted(vpx.rglob("*.c")))
    for relpath in ("host/entry.S", "gfx/nvn/nvn_entry.S", "gfx/nvn/nvn_thunks.S"):
        generated = out / Path(relpath).name
        subprocess.run(
            [sys.executable, dm / "android/tools/darwin2elf.py", dm / relpath, generated],
            check=True,
        )
        sources.append((generated, []))

    def compile_source(item):
        source, flags = item
        relative = source.relative_to(dm) if source.is_relative_to(dm) else Path(source.name)
        obj = objects_dir / relative.with_suffix(relative.suffix + ".o")
        obj.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run([*cc, *flags, "-c", source, "-o", obj], check=True)
        return obj

    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        objects = list(pool.map(compile_source, sources))
    if args.desktop:
        astc_obj = objects_dir / "astc-decode.o"
        subprocess.run([*cc, "-O2", "-std=c++17", "-c", bridge.with_name("astc-decode.cpp"), "-o", astc_obj], check=True)
        objects.append(astc_obj)
    subprocess.run([*cc, "-o", out / "dmhost", *objects, *libraries], check=True)


if __name__ == "__main__":
    main()
