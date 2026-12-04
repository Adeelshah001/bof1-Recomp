#!/usr/bin/env python3
"""Exercise cart and BIOS codegen using the actual packaged Windows compiler."""
import hashlib
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile


scripts = Path(__file__).resolve().parent
work = Path(tempfile.mkdtemp(prefix="native codegen fixture "))
prep = work / "preparation"
prep.mkdir()
packager = runpy.run_path(str(scripts / "package-release.py"))
packager["stage_open_bios"](prep)
# Use the same pinned archive and checksum verification as the player package.
cli_zip, = packager["fetch_tools"](prep, packager["WIN_TOOLS"][:1])
cache = scripts / "cache-codegen.py"
cli = work / "staged compiler"


def run_cache(*args):
    result = subprocess.run([sys.executable, str(cache), *(str(arg) for arg in args)],
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    print(result.stdout, end="", flush=True)
    result.check_returncode()
    return result.stdout


run_cache("cli", cli_zip, cli)
core = cli / "_internal/gba_recompile-core.exe"
cart = work / "synthetic cart.gba"
# A single ARM BX LR and zero padding; no game bytes or Nintendo logo.
cart_bytes = bytes.fromhex("1eff2fe1") + bytes(252)
cart.write_bytes(cart_bytes)
cart_config = work / "synthetic cart.toml"
cart_config.write_text(
    '[program]\nname = "Codegen fixture"\nid = "codegen_fixture"\n'
    'size = 256\nload_address = 0x08000000\nentry_pc = 0x08000000\ncodegen_shards = 96\n'
    f'[identity]\nsha1 = "{hashlib.sha1(cart_bytes).hexdigest()}"\n', encoding="ascii"
)

for kind, source, config, expected in (
    ("rom", cart, cart_config, {"symbol_map.cpp", "recompiled_095.cpp"}),
    ("bios", prep / "open-gba-bios.bin", prep / "open_bios.reference.toml", {"bios_symbol_map.cpp"}),
):
    output = work / f"generated {kind}"
    args = [kind, source, output, "--tool", core, "--config", config, "--runtime", cli_zip]
    run_cache(*args)
    assert expected <= {p.name for p in output.iterdir()}, f"Wrong bundled {kind} output"
    assert f"Reusing checked {kind} output" in run_cache(*args), f"Second {kind} run did not reuse output"
