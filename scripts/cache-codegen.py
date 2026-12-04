#!/usr/bin/env python3
"""Reuse verified recompiler output after an interrupted local install."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import tempfile
import zipfile


def digest(path):
    sha = hashlib.sha256()
    with path.open("rb") as source:
        while chunk := source.read(1 << 20):
            sha.update(chunk)
    return sha.hexdigest()


def cli_members(source):
    with zipfile.ZipFile(source) as archive:
        paths = [m.filename for m in archive.infolist() if not m.is_dir()]
    if any(PurePosixPath(p).is_absolute() or ".." in PurePosixPath(p).parts or
           "\\" in p or ":" in p for p in paths):
        raise ValueError("Unexpected path in the recompiler archive")
    return paths


def complete_codegen(kind, directory, names):
    cpp_names = {name for name in names if name.lower().endswith(".cpp")}
    # The pinned recompiler emits a debug symbol map by default in both modes.
    if kind == "bios":
        return ("bios_recompiled.h" in names and cpp_names - {"bios_symbol_map.cpp"}
                == {"bios_recompiled.cpp", "bios_dispatch_table.cpp"})
    if not {"recompiled.h", "dispatch_table.cpp", "recompiled_000.cpp"} <= names:
        return False
    # The pinned generator reports the total in every shard, including empty shards.
    with (directory / "recompiled_000.cpp").open("rb") as first:
        count = re.search(rb"Deterministic guest-code shard 0 of ([0-9]{1,3})\.", first.read(512))
    if not count or not 2 <= int(count[1]) <= 256:
        return False
    expected = {"dispatch_table.cpp"} | {f"recompiled_{i:03}.cpp" for i in range(int(count[1]))}
    return cpp_names - {"symbol_map.cpp"} == expected


def stamp_for(output):
    return output.with_name(f".{output.name}-bof1r-cache.json")


def cached_generate(kind, source, output, tool, config=None, runtime=None):
    if output.is_symlink():
        raise ValueError(f"Refusing to replace a symbolic link: {output}")
    output = output.resolve()
    source = source.resolve()
    key = [1, kind, str(output), str(source), digest(source)]
    if kind == "cli":
        expected = cli_members(source)
        if "_internal/gba_recompile-core.exe" not in expected:
            raise ValueError("The staged recompiler archive has no executable")
        command = [tool, "-xf", str(source), "-C", str(output)]
    else:
        config = config.resolve()
        key += [digest(Path(tool)), str(config), digest(config), digest(runtime) if runtime else None]
        command = [tool, f"--{kind}", str(source), "--config", str(config), "--out", str(output)]

    def snapshot(directory):
        paths = expected if kind == "cli" else [
            p.relative_to(directory).as_posix() for p in directory.rglob("*") if p.is_file()
        ]
        for relative in paths:
            path = directory / relative
            if path.is_symlink() or not path.is_file() or not path.resolve().is_relative_to(directory):
                return None
        if kind != "cli" and not complete_codegen(kind, directory, set(paths)):
            return None
        return {relative: digest(directory / relative) for relative in paths}

    stamp = stamp_for(output)
    try:
        saved = json.loads(stamp.read_text(encoding="utf-8"))
        if saved.get("key") == key and saved.get("files") and snapshot(output) == saved["files"]:
            print(f"Reusing checked {kind} output", flush=True)
            return
    except (OSError, ValueError, AttributeError):
        pass
    # A changed shard count must never mix older translation units into the active CMake glob.
    output.parent.mkdir(parents=True, exist_ok=True)
    staged = Path(tempfile.mkdtemp(prefix=f".{output.name}-new-", dir=output.parent))
    command[-1] = str(staged)
    subprocess.run(command, check=True)
    files = snapshot(staged)
    if not files:
        raise ValueError(f"The {kind} step did not produce its required output")
    previous = None
    if output.exists():
        previous = output.with_name(staged.name + "-previous")
        output.rename(previous)
    try:
        staged.rename(output)
    except OSError:
        if previous is not None and not output.exists():
            previous.rename(output)
        raise
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=stamp.parent, delete=False) as fresh:
        json.dump({"key": key, "files": files}, fresh)
    Path(fresh.name).replace(stamp)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=("rom", "bios", "cli"))
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--tool", default="tar.exe")
    parser.add_argument("--config", type=Path)
    parser.add_argument("--runtime", type=Path)
    args = parser.parse_args()
    if args.kind != "cli" and args.config is None:
        parser.error("generation requires --config")
    cached_generate(args.kind, args.source, args.output, args.tool, args.config, args.runtime)
