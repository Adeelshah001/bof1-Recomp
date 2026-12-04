#!/usr/bin/env python3
"""Only an exact completed codegen attempt may be reused."""
from pathlib import Path
import runpy
import subprocess
import tempfile
from unittest.mock import patch
import zipfile


api = runpy.run_path(str(Path(__file__).with_name("cache-codegen.py")))
cached_generate = api["cached_generate"]
root = Path(tempfile.mkdtemp(prefix="bof1r-codegen-fixture-"))
source, config, tool, runtime = (root / name for name in ("fake ROM", "game.toml", "compiler", "runtime"))
for path in (source, config, tool, runtime):
    path.write_bytes(b"old")
out = root / "generated code"
calls = []

def generate(command, check):
    calls.append(command)
    if "--out" in command:
        stage = Path(command[-1])
        if "--rom" in command:
            input_bytes = Path(command[2]).read_bytes()
            count = 2 if input_bytes == b"smaller" else 3
            (stage / "dispatch_table.cpp").write_bytes(b"dispatch")
            (stage / "recompiled.h").write_bytes(b"header")
            for index in range(1 if input_bytes == b"partial" else count):
                (stage / f"recompiled_{index:03}.cpp").write_text(
                    f"// Deterministic guest-code shard {index} of {count}.\n", encoding="ascii"
                )
            if input_bytes == b"failed":
                raise subprocess.CalledProcessError(1, command)
        else:
            for name in ("bios_recompiled.cpp", "bios_recompiled.h", "bios_dispatch_table.cpp"):
                (stage / name).write_bytes(b"bios")
    else:
        stage = Path(command[-1]) / "_internal"
        stage.mkdir(exist_ok=True)
        (stage / "gba_recompile-core.exe").write_bytes(b"fake executable")
        (stage / "sidecar.dll").write_bytes(b"fake dll")

with patch.object(cached_generate.__globals__["subprocess"], "run", generate):
    def rom():
        cached_generate("rom", source, out, str(tool), config, runtime)
    rom()
    times = {p.name: p.stat().st_mtime_ns for p in out.iterdir()}
    rom()
    assert len(calls) == 1 and times == {p.name: p.stat().st_mtime_ns for p in out.iterdir()}
    shard = out / "recompiled_001.cpp"
    before = shard.read_bytes()
    shard.write_bytes(b"!" * len(before))  # same size as the original
    rom()
    assert len(calls) == 2 and shard.read_bytes() == before
    for changed in (source, config, tool, runtime):
        changed.write_bytes(b"changed")
        rom()
        rom()
    assert len(calls) == 6
    cached_generate("bios", source, root / "bios", str(tool), config)
    cached_generate("bios", source, root / "bios", str(tool), config)
    assert len(calls) == 7 and (root / "bios" / "bios_recompiled.cpp").is_file()

    bundle = root / "cli.zip"
    with zipfile.ZipFile(bundle, "x") as archive:
        archive.writestr("_internal/gba_recompile-core.exe", b"fake executable")
        archive.writestr("_internal/sidecar.dll", b"fake dll")
    for _ in range(2):
        cached_generate("cli", bundle, root / "cli", "tar.exe")
    assert len(calls) == 8
    (root / "cli/_internal/sidecar.dll").write_bytes(b"wrong!!!")
    cached_generate("cli", bundle, root / "cli", "tar.exe")
    assert len(calls) == 9 and (root / "cli/_internal/sidecar.dll").read_bytes() == b"fake dll"
    source.write_bytes(b"smaller")
    rom()
    rom()
    assert len(calls) == 10 and not (out / "recompiled_002.cpp").exists()
    assert any((previous / "recompiled_002.cpp").is_file()
               for previous in root.glob(".generated code-new-*-previous"))
    active = {f.name: f.read_bytes() for f in out.iterdir()}

    for invalid, error in ((b"failed", subprocess.CalledProcessError), (b"partial", ValueError)):
        source.write_bytes(invalid)
        try:
            rom()
        except error:
            assert {f.name: f.read_bytes() for f in out.iterdir()} == active
        else:
            raise AssertionError("Incomplete generation replaced the previous output")

    rename = Path.rename
    def fail_promotion(folder, target):
        if target == out and "-new-" in folder.name and not folder.name.endswith("-previous"):
            raise OSError("synthetic promotion failure")
        return rename(folder, target)

    source.write_bytes(b"promotion blocked")
    with patch.object(Path, "rename", fail_promotion):
        try:
            rom()
        except OSError:
            assert {f.name: f.read_bytes() for f in out.iterdir()} == active
        else:
            raise AssertionError("Expected an interrupted directory promotion")
print("Retry cache validates its inputs and isolates changed output without deleting prior generated files.")
