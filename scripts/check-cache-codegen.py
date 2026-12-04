#!/usr/bin/env python3
"""Only an exact completed codegen attempt may be reused."""
from pathlib import Path
import runpy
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
        name = "dispatch_table.cpp" if "--rom" in command else "bios_recompiled.cpp"
        (stage / name).write_bytes(b"output")
        if Path(command[2]).read_bytes() != b"smaller":
            (stage / "shard.cpp").write_bytes(b"shard")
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
    (out / "shard.cpp").write_bytes(b"wrong")  # same length as the original
    rom()
    assert len(calls) == 2 and (out / "shard.cpp").read_bytes() == b"shard"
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
    assert len(calls) == 10 and not (out / "shard.cpp").exists()
    assert any((previous / "shard.cpp").read_bytes() == b"shard"
               for previous in root.glob(".generated code-new-*-previous") if (previous / "shard.cpp").is_file())
print("Retry cache validates its inputs and isolates changed output without deleting prior generated files.")
