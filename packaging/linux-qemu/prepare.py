#!/usr/bin/env python3
"""Prepare unencrypted Switch content for the Linux runtime."""
import fcntl
import hashlib
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys

from nup import access, format as nup_format
from nup.read import NupReader
from zstandard import ZstdDecompressor, ZstdError

TITLE = "010025D01221A000"
UPDATE = 65536
# Bump when the preparation tools change their output.
BUILD_VERSION = 1
TOOLS = Path(__file__).resolve().parent
PROFILE = TOOLS / "profiles" / TITLE


class WrongInput(ValueError):
    pass


def report(fraction, message):
    print(f"progress {fraction} {message}", flush=True)


def profile_build():
    for line in (PROFILE / "game.tsv").read_text().splitlines():
        fields = line.split("\t")
        if fields[:3] == ["build", f"v{UPDATE}", "1.1.0"]:
            return dict(field.split("=", 1) for field in fields[3:])
    raise RuntimeError("Perfil da versão 1.1.0 ausente no pacote.")


def prepared(path, modules):
    return ((path / "RomFS").is_dir() and (path / "shaders.dmsv").is_file()
            and all((path / "mods" / f"{name}.patched.bin").is_file()
                    and (path / "mods" / f"{name}.patched.bin").stat().st_size
                    for name in modules))


def tree_files(reader, root):
    if root == nup_format.NO_DIR:
        return {}
    files = {}
    stack = [(root, Path())]
    seen = set()
    while stack:
        directory, path = stack.pop()
        if directory in seen:
            raise WrongInput("A árvore do .nup tem um diretório repetido.")
        seen.add(directory)
        names = set()
        for child in access.iter_children(reader, directory):
            name = child.name.decode("utf-8")
            if name in {"", ".", ".."} or any(c in name for c in "/\\\0") or name in names:
                raise WrongInput("A árvore do .nup tem um nome inválido ou duplicado.")
            names.add(name)
            target = path / name
            if child.is_dir:
                stack.append((child.index, target))
            else:
                files[target] = child.index
    return files


def extract_file(reader, index, target):
    _, size, checksum, offset, stored, codec = reader.file_info(index)
    if (codec == nup_format.CODEC_RAW and stored != size
            or stored and offset + stored > reader.super["file_size"]):
        raise WrongInput("O .nup contém um tamanho de arquivo inválido.")
    digest = hashlib.sha256()
    total = 0
    with target.open("xb") as dest, memoryview(reader._mm)[offset:offset + stored] as extent:
        if codec == nup_format.CODEC_RAW:
            for start in range(0, len(extent), 1024**2):
                with extent[start:start + 1024**2] as chunk:
                    dest.write(chunk)
                    digest.update(chunk)
                    total += len(chunk)
        else:
            with ZstdDecompressor().stream_reader(extent) as source:
                while chunk := source.read(min(1024**2, size - total + 1)):
                    total += len(chunk)
                    if total > size:
                        raise WrongInput("O .nup contém um arquivo maior do que o declarado.")
                    dest.write(chunk)
                    digest.update(chunk)
    if total != size or digest.digest() != checksum:
        raise WrongInput("O conteúdo do .nup falhou na verificação de integridade.")


def verify_modules(exefs, modules):
    for name, expected in modules.items():
        with (exefs / name).open("rb") as source:
            header = source.read(96)
        if header[:4] != b"NSO0" or not header[64:96].hex().startswith(expected):
            raise WrongInput(f"O módulo {name} não corresponde a Alex Kidd Switch 1.1.0.")


def extract(path, output, modules):
    try:
        with path.open("rb") as source:
            header = nup_format.parse_super(source.read(nup_format.HEADER_SIZE))
        if header["toc_size"] > 32 * 1024**2:
            raise WrongInput("A tabela do .nup excede o limite para este jogo.")
        with NupReader(path) as reader:
            title = int(TITLE, 16)
            base = access.find_package(reader, kind=nup_format.KIND_BASE, title_id=title)
            updates = [p for p in reader.packages if p.kind == nup_format.KIND_UPDATE
                       and p.title_id in {title, title + 0x800} and p.version == UPDATE]
            if len(updates) != 1 or not base:
                raise WrongInput("Use um .nup do jogo base com a atualização 1.1.0 (v65536).")
            update = updates[0]
            exefs = tree_files(reader, update.exefs_dir)
            if any(Path(name) not in exefs for name in modules):
                raise WrongInput("A atualização no .nup não contém todos os módulos ExeFS.")
            dest = output / "ExeFS"
            dest.mkdir()
            for name in modules:
                index = exefs[Path(name)]
                if reader.file_info(index)[1] > 128 * 1024**2:
                    raise WrongInput(f"O módulo {name} excede o tamanho esperado.")
                extract_file(reader, index, dest / name)
            verify_modules(dest, modules)
            report(0.15, "Versão 1.1.0 confirmada. Verificando e extraindo RomFS")
            romfs = tree_files(reader, base.romfs_dir) | tree_files(reader, update.romfs_dir)
            if Path("Data/sharedassets1.assets.resS") not in romfs:
                raise WrongInput("A RomFS no .nup está incompleta.")
            sizes = [reader.file_info(index)[1] for index in romfs.values()]
            if max(sizes) > 2 * 1024**3 or sum(sizes) > 8 * 1024**3:
                raise WrongInput("A RomFS excede o tamanho esperado para este jogo.")
            if shutil.disk_usage(output).free < sum(sizes) + 512 * 1024**2:
                raise RuntimeError("Libere espaço na unidade do jogo e tente novamente.")
            for number, (relative, index) in enumerate(romfs.items()):
                target = output / "RomFS" / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                extract_file(reader, index, target)
                if number % 64 == 0:
                    report(0.15 + 0.35 * number / len(romfs), "Extraindo RomFS")
    except WrongInput:
        raise
    except (nup_format.NupError, ZstdError, ValueError, struct.error, IndexError) as exc:
        raise WrongInput(f"Não foi possível ler o .nup: {exc}") from exc


def build(output, modules):
    work = output / "work"
    work.mkdir()
    profile = work / "profiles" / TITLE
    profile.parent.mkdir()
    shutil.copytree(PROFILE, profile)
    env = dict(os.environ, DM_GAME=TITLE, DM_GAMES_DIR=str(profile.parent),
               DM_GAMES_FIRST="1", DM_TARGET="linux", WORK=str(work),
               TMPDIR=str(work), DOTNET_CLI_TELEMETRY_OPTOUT="1",
               DOTNET_SYSTEM_GLOBALIZATION_INVARIANT="1")
    env.pop("DM_PATCHES_EXTRA", None)
    dm = TOOLS / "dm"

    def run(script, *args):
        subprocess.run([sys.executable, "-B", "-u", dm / script, *args],
                       cwd=work, env=env, check=True, stdin=subprocess.DEVNULL)

    report(0.52, "Preparando módulos Linux ARM64")
    mods = output / "mods"
    mods.mkdir()
    for name in modules:
        run("tools/patch_nso.py", output / "ExeFS" / name, mods, name)
    report(0.68, "Extraindo shaders da versão 1.1.0")
    package = work / "shaders"
    run("gfx/tools/shader_split.py", output / "RomFS", output / "ExeFS/main", package,
        *(profile / f"shader_{table}.tsv" for table in ("map", "facts", "pairs")))
    report(0.82, "Convertendo shaders para Vulkan")
    shader = output / "shaders.dmsv"
    run("android/tools/shader_vk.py", package, shader, "--jobs", "4",
        "--dotnet", TOOLS / "run-translator", "--xlate", TOOLS / "translator/dmsh_xlate")
    with shader.open("rb") as result:
        header = result.read(12)
    if len(header) != 12 or header[:4] != b"DMSV" or not int.from_bytes(header[8:], "little"):
        raise RuntimeError("Nenhum shader Vulkan foi gerado.")
    shutil.rmtree(work)


def select(data, path):
    if path.parent == data / "prepared":
        path = path.relative_to(data)
    # A folder outside prepared/ is played where it is. recomplauncher.json looks for this one, so
    # RecompLauncher doesn't offer to delete the player's folder.
    reads_folder = data / "reads-folder"
    if path.is_absolute():
        reads_folder.mkdir(exist_ok=True)
    elif reads_folder.is_dir():
        reads_folder.rmdir()
    pending = data / "prepared.path.partial"
    pending.write_bytes(os.fsencode(path) + b"\0")
    pending.replace(data / "prepared.path")


def file_identity(stat):
    return stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns


def prepare(data, game):
    modules = profile_build()
    kept = data / "prepared"
    selection = data / "prepared.path"
    partial = kept / ".partial"
    if partial.exists():
        shutil.rmtree(partial)
    if game is not None and game.is_dir():
        if not prepared(game, modules):
            raise WrongInput("Escolha a pasta com RomFS/, mods/ e shaders.dmsv.")
        select(data, game)
        report(1, "Pasta preparada confirmada")
        return

    previous = None
    if selection.is_file():
        saved = selection.read_bytes()
        if saved.endswith(b"\0"):
            previous = data / os.fsdecode(saved[:-1])
    if game is None:
        if previous and previous.parent != kept and prepared(previous, modules):
            report(1, "Already built")
            return
        if not previous or previous.parent != kept or not (previous / "ExeFS").is_dir():
            raise WrongInput("Selecione o .nup ou a pasta Linux-Recomp.")
        digest = previous.name.split("-", 1)[-1]
    else:
        if not game.is_file() or game.suffix.lower() != ".nup":
            raise WrongInput("Selecione um arquivo .nup ou a pasta Linux-Recomp.")
        report(0.03, "Lendo o pacote .nup")
        with game.open("rb") as source:
            identity = file_identity(os.fstat(source.fileno()))
            digest = hashlib.file_digest(source, "sha256").hexdigest()
        if file_identity(game.stat()) != identity:
            raise WrongInput("O arquivo .nup mudou durante a leitura. Tente novamente.")

    kept.mkdir(exist_ok=True)
    final = kept / f"{BUILD_VERSION}-{digest}"
    if prepared(final, modules) and (final / "ExeFS").is_dir():
        select(data, final)
        report(1, "Already built")
        return

    partial.mkdir()
    try:
        if game is not None:
            extract(game, partial, modules)
            if file_identity(game.stat()) != identity:
                raise WrongInput("O arquivo .nup mudou durante a extração. Tente novamente.")
        else:
            for name in ("ExeFS", "RomFS"):
                shutil.copytree(previous / name, partial / name, copy_function=os.link)
            verify_modules(partial / "ExeFS", modules)
        build(partial, modules)
        if not prepared(partial, modules):
            raise RuntimeError("A preparação não gerou todos os arquivos necessários.")
        if final.exists():
            shutil.rmtree(final)
        partial.rename(final)
        select(data, final)
        for old in kept.iterdir():
            version, separator, key = old.name.partition("-")
            if (old != final and old.is_dir() and not old.is_symlink() and version.isdecimal()
                    and separator and len(key) == 64 and all(c in "0123456789abcdef" for c in key)):
                shutil.rmtree(old)
        report(1, "Jogo pronto")
    finally:
        if partial.exists():
            shutil.rmtree(partial)


def main():
    try:
        os.umask(0o077)
        args = sys.argv[1:]
        if len(args) > 1 or (args and not args[0].startswith("--game=")):
            raise RuntimeError("Uso: play.sh --prepare [--game=CAMINHO]")
        game = Path(args[0][7:]).resolve() if args and args[0][7:] else None
        data = Path(os.environ["RECOMPLAUNCHER_DATA"])
        if not data.is_absolute():
            raise RuntimeError("O diretório de dados deve ser um caminho absoluto.")
        data.mkdir(parents=True, exist_ok=True)
        with (data / "run.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            prepare(data, game)
    except WrongInput as exc:
        print(f"wrong-input game {exc}", flush=True)
        return 64
    except BlockingIOError:
        print("Feche o jogo ou a preparação que já está em execução.", flush=True)
        return 1
    except (OSError, RuntimeError, subprocess.CalledProcessError, KeyError) as exc:
        print(f"A preparação falhou: {exc}", flush=True)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
