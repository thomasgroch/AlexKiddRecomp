#!/usr/bin/env python3
"""Exercise NUP extraction and setup reuse with generated files."""
import contextlib
import importlib.util
import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def main():
    install = Path(sys.argv[1]).resolve()
    tools = install / "setup"
    sys.path.insert(0, str(tools / "site"))
    spec = importlib.util.spec_from_file_location("prepare", tools / "prepare.py")
    setup = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(setup)
    modules = setup.profile_build()

    with tempfile.TemporaryDirectory(prefix="alex qemu setup ") as directory:
        root = Path(directory).resolve()
        dump, game, data = (root / name for name in ("dump", "game.nup", "launcher data"))
        data.mkdir()
        base = dump / "base/romfs/Data"
        base.mkdir(parents=True)
        (base / "sharedassets1.assets.resS").write_bytes(b"base RomFS fixture")
        update = dump / f"updates/{setup.UPDATE}"
        (update / "exefs").mkdir(parents=True)
        (update / "romfs/Data").mkdir(parents=True)
        payload = b"update fixture" * 1000
        (update / "romfs/Data/updated").write_bytes(payload)
        for module, build_id in modules.items():
            header = bytearray(96)
            header[:4] = b"NSO0"
            header[64:64 + len(build_id) // 2] = bytes.fromhex(build_id)
            (update / "exefs" / module).write_bytes(header)

        def pack(path):
            env = dict(os.environ, PYTHONPATH=str(tools / "site"))
            subprocess.run([sys.executable, "-B", "-m", "nup.cli", "pack", dump, path,
                            "--title-id", setup.TITLE, "-q"], env=env, check=True)

        def fake_build(path, module_ids):
            (path / "mods").mkdir()
            for name in module_ids:
                (path / "mods" / f"{name}.patched.bin").write_bytes(b"synthetic")
            (path / "shaders.dmsv").touch()

        setup.build = fake_build
        pack(game)
        setup.prepare(data, game)
        selection = data / "prepared.path"
        first = data / os.fsdecode(selection.read_bytes()[:-1])
        assert (first / "RomFS/Data/updated").read_bytes() == payload
        assert (first / "RomFS/Data/sharedassets1.assets.resS").read_bytes() == b"base RomFS fixture"
        game.unlink()
        log = io.StringIO()
        with contextlib.redirect_stdout(log):
            setup.prepare(data, None)
        assert log.getvalue() == "progress 1 Already built\n"
        setup.BUILD_VERSION += 1
        setup.prepare(data, None)
        assert not first.exists()
        valid_pointer = selection.read_bytes()

        wrong = root / "wrong build.nup"
        (update / "exefs/main").write_bytes(b"NSO0" + bytes(92))
        pack(wrong)
        env = dict(os.environ, RECOMPLAUNCHER="1", RECOMPLAUNCHER_DATA=str(data))
        result = subprocess.run([install / "AppRun", "--prepare", f"--game={wrong}"],
                                env=env, text=True, capture_output=True)
        assert result.returncode == 64 and "wrong-input game" in result.stdout, result
        assert selection.read_bytes() == valid_pointer
        assert not (data / "prepared/.partial").exists()

        prepared = root / "existing Linux-Recomp"
        (prepared / "RomFS").mkdir(parents=True)
        fake_build(prepared, modules)
        subprocess.run([install / "AppRun", "--prepare", f"--game={prepared}"], env=env, check=True)
        assert selection.read_bytes() == os.fsencode(prepared) + b"\0"
        print("PASS: NUP extraction, wrong-build rejection, offline rebuild and prepared-folder setup")


if __name__ == "__main__":
    main()
