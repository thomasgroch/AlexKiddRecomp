#!/usr/bin/env python3
"""Compile and run a synthetic ARM64 guest fragment as native Linux x86-64 C."""
import argparse
import importlib.util
import os
from pathlib import Path
import platform
import struct
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
TEXT_BASE, HOST_GATE = 0x1000, 0x1100
PLAIN = {"ADDSUB_IMM", "ADDSUB_SREG", "MOVW", "LDSTP", "LDST_UIMM", "LOGIC_REG", "MRS"}
FLOW = {"B", "BL", "RET", "CBZ"}


def translate(a64, raw):
    # Decode only reachable blocks. Never turn unknown instructions into no-ops.
    pending, out = [TEXT_BASE], {}
    while pending:
        pc = pending.pop()
        if pc in out or pc == HOST_GATE:
            continue
        off = pc - TEXT_BASE
        if off < 0 or off % 4 or off + 4 > len(raw):
            raise ValueError(f"invalid guest PC: {pc:#x}")
        w = struct.unpack_from("<I", raw, off)[0]
        i = a64.decode(w)
        name = a64.TABLE[i][0] if i >= 0 else None
        if name not in PLAIN | FLOW:
            raise ValueError(f"unsupported ARM64 operation at {pc:#x}: {name} ({w:#010x})")
        op = a64.emit_static(w, pc)
        nxt = pc + 4
        if name in PLAIN and isinstance(op, str):
            if name == "MRS" and w != 0xd53bd041:
                raise ValueError("only the fixture TPIDR_EL0 read is supported")
            pending.append(nxt)
            out[pc] = f"{op} pc={nxt}; break;"
        elif isinstance(op, tuple) and op[0] == "ret":
            out[pc] = f"pc={op[1]}; break;"
        elif isinstance(op, tuple) and op[0] in ("b", "bl"):
            dest = op[1]
            pending.append(dest)
            if op[0] == "bl":
                pending.append(nxt)
            save_lr = f"c->x[30]={nxt}; " if op[0] == "bl" else ""
            out[pc] = f"{save_lr}pc={dest}; break;"
        elif isinstance(op, tuple) and op[0] == "bc":
            pending.extend((nxt, op[2]))
            out[pc] = f"pc={op[1]} ? {op[2]} : {nxt}; break;"
        else:
            raise ValueError(f"unsupported lowering at {pc:#x}: {op!r}")
    return """#include "bridge.h"
#define RD64(addr) ak_load64(c, (addr))
#define WR64(addr, val) ak_store64(c, (addr), (val))

bool ak_run(ak_guest *c, u64 pc, ak_host_gate gate, void *context) {
    for (unsigned n = 0; n != 1000; ++n) {
        if (c->fault) return false;
        switch (pc) {
        case 0: return true;
        case 0x1100:
            if (!gate || !gate(c, pc, context)) return false;
            pc = c->x[30]; break;
""" + "\n".join(f"        case {pc:#x}: {{ {out[pc]} }}" for pc in sorted(out)) + """
        default: return false;
        }
    }
    return false;
}
"""


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--switchrecomp", required=True, type=Path,
                   help="existing trusted SwitchRecomp checkout; reads a64.py only")
    p.add_argument("--clang", default="clang")
    p.add_argument("--objcopy", default="llvm-objcopy")
    p.add_argument("--cc", default=os.environ.get("CC", "cc"))
    args = p.parse_args()
    if (platform.system(), platform.machine()) != ("Linux", "x86_64"):
        p.error("run on Linux x86-64")
    backend = args.switchrecomp / "a64.py"
    if not backend.is_file():
        p.error("a64.py not found")
    spec = importlib.util.spec_from_file_location("switchrecomp_a64", backend)
    a64 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(a64)
    native = ROOT / "native"
    with tempfile.TemporaryDirectory(prefix="ak-native-") as d:
        temp = Path(d)
        obj, raw, code, exe = (temp / s for s in ("guest.o", "guest.bin", "guest.c", "smoke"))
        subprocess.run([args.clang, "--target=aarch64-linux-gnu", "-c",
                        native / "a64_fixture.S", "-o", obj], check=True)
        subprocess.run([args.objcopy, "-O", "binary", "--only-section=.text", obj, raw], check=True)
        data = raw.read_bytes()
        code.write_text(translate(a64, data), encoding="utf-8")
        try:
            translate(a64, b"\0\0\0\0" + data[4:])
        except ValueError:
            pass
        else:
            raise AssertionError("unsupported instruction accepted")
        subprocess.run([args.cc, "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
                        "-I", native, code, native / "bridge.c", native / "smoke.c",
                        "-pthread", "-o", exe], check=True)
        header = exe.read_bytes()[:20]
        assert header[:6] == b"\x7fELF\x02\x01" and struct.unpack_from("<H", header, 18)[0] == 62
        subprocess.run([exe], check=True)


if __name__ == "__main__":
    main()
