#!/usr/bin/env python3
"""Test release packaging with a synthetic native executable and isolated saves."""
import json
import os
import platform
from pathlib import Path
import stat
import struct
import subprocess
import sys
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    assert platform.system() == "Linux" and platform.machine() == "x86_64"
    with tempfile.TemporaryDirectory(prefix="alexpkg-test-") as d:
        p = Path(d)
        src = p / "fixture.c"
        src.write_text(r"""
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
int main(int n, char **v) {
  if (n != 3 || strcmp(v[1], "--game-dir") != 0 || access(v[2], R_OK)) return 4;
  const char *save = getenv("DM_SAVE"), *romfs = getenv("DM_ROMFS");
  if (!save || !romfs || access(romfs, R_OK)) return 5;
  char path[4096];
  if (snprintf(path, sizeof(path), "%s/progress", save) >= sizeof(path)) return 6;
  FILE *f = fopen(path, "a");
  if (!f) return 7;
  return (fputs("saved\n", f) < 0 || fclose(f)) ? 8 : 0;
}
""")
        app = p / "native"
        subprocess.run([os.environ.get("CC", "cc"), "-o", app, src], check=True)
        license_file = p / "LICENSE-test"
        license_file.write_text("Synthetic fixture only.\n")
        game = p / "Local game with spaces"
        (game / "RomFS").mkdir(parents=True)
        state = p / "persistent data"
        arm = p / "arm"
        copy = bytearray(app.read_bytes())
        struct.pack_into("<H", copy, 18, 183)
        arm.write_bytes(copy)

        def package(version, runtime=app, permit_failure=False):
            r = subprocess.run(
                [sys.executable, ROOT / "tools/package-linux-x86-64.py", "--runtime",
                 runtime, "--version", version, "--license", license_file, "--out", p],
                capture_output=True, text=True,
            )
            if permit_failure:
                return r
            r.check_returncode()
            return Path(r.stdout.strip())

        assert "native ELF x86-64 required" in package("1.0.0", arm, True).stderr
        assert "stable X.Y.Z" in package("1.0.0-rc1", permit_failure=True).stderr
        for v in ("1.0.0", "1.0.1"):
            install = p / f"Install {v}"
            install.mkdir()
            with tarfile.open(package(v), "r:xz") as tf:
                assert set(tf.getnames()) == {"recomplauncher.json", "alexkidd",
                                             "play.sh", "licenses/LICENSE-test"}
                assert all(member.isfile() for member in tf.getmembers())
                for member in tf.getmembers():
                    target = install / member.name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(tf.extractfile(member).read())
                    target.chmod(stat.S_IMODE(member.mode))
            manifest = json.loads((install / "recomplauncher.json").read_text())
            launcher = install / manifest["start"]["program"][0]
            subprocess.run([launcher, game], env={**os.environ, "RECOMPLAUNCHER_DATA": str(state)}, check=True)
            assert not (install / "recompdata").exists()
        assert (state / "saves/progress").read_text() == "saved\nsaved\n"
        print("PASS: ARM64 rejected, x86-64 installed twice, saves preserved")


if __name__ == "__main__":
    main()
