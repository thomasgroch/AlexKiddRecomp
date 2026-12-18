#!/usr/bin/env python3
"""Assemble a portable RecompLauncher archive from an already-tested native runtime."""
import argparse
from pathlib import Path
import re
import struct
import tarfile

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "packaging/linux-x86-64"
VERSION = re.compile(r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)", re.ASCII)


def architecture_ok(path):
    with path.open("rb") as stream:
        header = stream.read(64)
    return (
        len(header) == 64
        and header[:7] == b"\x7fELF\x02\x01\x01"
        and struct.unpack_from("<H", header, 16)[0] in (2, 3)
        and struct.unpack_from("<H", header, 18)[0] == 62
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--runtime", type=Path, required=True, help="verified Linux ELF x86-64")
    p.add_argument("--version", required=True, help="stable numeric X.Y.Z")
    p.add_argument("--license", type=Path, required=True, action="append", help="runtime license file (repeat as needed)")
    p.add_argument("--out", type=Path, default=Path("dist"))
    args = p.parse_args()
    if not VERSION.fullmatch(args.version):
        p.error("expected a stable X.Y.Z version")
    if not args.runtime.is_file() or not architecture_ok(args.runtime):
        p.error("native ELF x86-64 required; ARM64 and launch scripts are not accepted")
    licenses = args.license
    if (len({path.name for path in licenses}) != len(licenses)
        or not all(path.is_file() and re.fullmatch(r"(?:LICENSE|COPYING)[A-Za-z0-9_.-]*",
                                                   path.name) for path in licenses)):
        p.error("each license must be a file with a unique LICENSE/COPYING filename")
    args.out.mkdir(parents=True, exist_ok=True)
    target = args.out / f"AlexKiddRecomp-v{args.version}-Linux-x86_64.tar.xz"
    entries = {
        "recomplauncher.json": (TEMPLATE / "recomplauncher.json", 0o644),
        "play.sh": (TEMPLATE / "play.sh", 0o755),
        "alexkidd": (args.runtime, 0o755),
        **{f"licenses/{path.name}": (path, 0o644) for path in licenses},
    }
    with target.open("xb") as output, tarfile.open(fileobj=output, mode="w:xz") as archive:
        for name, (source, mode) in entries.items():
            with source.open("rb") as inp:
                info = tarfile.TarInfo(name)
                info.size = source.stat().st_size
                info.mode = mode
                archive.addfile(info, inp)
    print(target)


if __name__ == "__main__":
    main()
