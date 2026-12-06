#!/usr/bin/env python3
"""Compare stock and folded guest state with the bundled Windows toolchain."""
import argparse
import ctypes
from ctypes import wintypes
import struct
import hashlib
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys


SCRIPTS = Path(__file__).resolve().parent


def check_icon(executable, ico):
    # Inspect the actual PE image as a resource file, without starting the game.
    api = ctypes.WinDLL("kernel32", use_last_error=True)
    api.LoadLibraryExW.argtypes = (wintypes.LPCWSTR, wintypes.HANDLE, wintypes.DWORD)
    api.LoadLibraryExW.restype = wintypes.HMODULE
    api.FindResourceW.argtypes = (wintypes.HMODULE, ctypes.c_void_p, ctypes.c_void_p)
    api.FindResourceW.restype = wintypes.HRSRC
    api.SizeofResource.argtypes = (wintypes.HMODULE, wintypes.HRSRC)
    api.LoadResource.argtypes = (wintypes.HMODULE, wintypes.HRSRC)
    api.LoadResource.restype = wintypes.HGLOBAL
    api.LockResource.argtypes = (wintypes.HGLOBAL,)
    api.LockResource.restype = ctypes.c_void_p
    api.FreeLibrary.argtypes = (wintypes.HMODULE,)
    module = api.LoadLibraryExW(str(executable), None, 2)
    if not module:
        raise ctypes.WinError(ctypes.get_last_error())

    def resource(kind, name):
        handle = api.FindResourceW(module, name, kind)
        if not handle:
            raise ctypes.WinError(ctypes.get_last_error())
        memory = api.LockResource(api.LoadResource(module, handle))
        if not memory:
            raise ctypes.WinError(ctypes.get_last_error())
        return ctypes.string_at(memory, api.SizeofResource(module, handle))

    try:
        group = resource(14, 1)
        assert group[:6] == ico[:6]
        count, = struct.unpack_from("<H", ico, 4)
        for index in range(count):
            source = 6 + 16 * index
            entry = 6 + 14 * index
            assert group[entry:entry+12] == ico[source:source+12]
            size, start = struct.unpack_from("<II", ico, source + 8)
            identifier, = struct.unpack_from("<H", group, entry + 12)
            assert resource(3, identifier) == ico[start:start+size]
    finally:
        api.FreeLibrary(module)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("install", type=Path, help="Prepared asset-free Windows benchmark package")
    args = parser.parse_args()
    if os.name != "nt":
        parser.error("this probe requires native Windows")

    install = args.install.resolve()
    profile = install / "LocalBuild/profiles/usa"
    prep = install / "preparation"
    work = install.parent / "guest replay with spaces"
    work.mkdir()
    fixture_api = runpy.run_path(str(SCRIPTS / "check-host-build.py"))
    fixture = fixture_api["fixture"]
    require_compact = fixture_api["require_compact"]
    bench = runpy.run_path(str(SCRIPTS / "bench-windows-codegen-build.py"))
    cache = bench["cmake_cache"](profile / "build/CMakeCache.txt")
    cmake = cache["CMAKE_COMMAND"]
    build = work / "build"
    output = work / "translation"
    rom, rom_config, tail = fixture(work, "fixture.gba", 0x08000000)
    bios, bios_config, _ = fixture(work, "fixture-bios.bin", 0)

    # Reuse the verified prebuilt CLI already extracted by the compile benchmark.
    core = profile / "verified cli/_internal/gba_recompile-core.exe"
    cli_zip = prep / "gbarecomp-cli-windows-x86_64.zip"
    for kind, binary, settings, destination in (
        ("rom", rom, rom_config, output / "generated"),
        ("bios", bios, bios_config, output / "bios"),
    ):
        subprocess.run(
            [sys.executable, str(install / "scripts/cache-codegen.py"), kind, binary,
             str(destination), "--tool", str(core), "--config", settings, "--runtime", str(cli_zip)],
            check=True,
        )

    compiler_keys = (
        "GBARECOMP_ROOT", "SDL2_INCLUDE_DIR", "SDL2_LIBRARY", "CMAKE_MAKE_PROGRAM",
        "CMAKE_C_COMPILER", "CMAKE_CXX_COMPILER", "CMAKE_RC_COMPILER", "CMAKE_EXE_LINKER_FLAGS",
    )
    configure = [
        cmake, "-S", str(install), "-B", str(build), "-G", "Ninja",
        "-DCMAKE_BUILD_TYPE=Release", "-DCMAKE_TRY_COMPILE_CONFIGURATION=Release",
        "-DCMAKE_EXPORT_COMPILE_COMMANDS=ON",
        f"-DBOF1R_RECOMP_OUTPUT={output}", f"-DGBARECOMP_GENERATED_BIOS_DIR={output / 'bios'}",
        *[f"-D{key}={cache[key]}" for key in compiler_keys],
    ]
    native_build = [cmake, "--build", str(build), "--target", "BOF1R", "--parallel", "4"]
    compiler_env = dict(os.environ, BOF1R_COMPACT_REPORT="1")
    runtime_env = dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy",
                       GBARECOMP_DIAGNOSTICS="0", GBARECOMP_BIOS_SKIP_INTRO="1",
                       RECOMP_RTC_EPOCH="1700000000", BOF1R_NO_UPDATE_CHECK="1")
    executable = build / "BOF1R.exe"
    fixture_sha1 = hashlib.sha1(Path(rom).read_bytes()).hexdigest()

    def build_report():
        result = subprocess.run(native_build, env=compiler_env, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True)
        print(result.stdout, end="", flush=True)
        result.check_returncode()
        return result.stdout

    artwork = (SCRIPTS.parent / "icon.ico").read_bytes()
    check_icon(install / "BOF1R.exe", artwork)
    reference = {}
    for mode, python in (("stock", ""), ("compact", sys.executable)):
        for region in ("usa", "eu", "jp"):
            subprocess.run([*configure, f"-DBOF1R_OMNI_REGION={region}",
                            f"-DBOF1R_COMPACT_GUEST_PYTHON={python}"], check=True)
            bench["shard_flags"](build, {"recompiled_000.cpp", "recompiled_001.cpp"}, "-O1", True)
            log = build_report()
            check_icon(executable, artwork)
            if mode == "compact" and region == "usa":
                require_compact(log)
            elif mode == "stock" and "BOF1R_COMPACT_OK" in log:
                raise SystemExit("Stock build unexpectedly used the optional compact backend")

            case = work / f"{region}-{mode}"
            case.mkdir()
            save = case / "player.sav"
            sentinel = bytes(range(256)) * 128
            save.write_bytes(sentinel)
            state = case / "final.state"
            # subprocess supplies inherited stdout/stderr handles even though the game
            # is a Windows GUI executable; the bounded headless run needs no desktop.
            result = subprocess.run(
                [str(executable), "--config", rom_config, "--rom", rom, "--bios", bios,
                 "--rom-sha1", fixture_sha1, "--save", str(save), "--dump-state", str(state),
                 "--frames", "2", "--uncapped", "--no-window"],
                cwd=case, env=runtime_env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT, text=True, timeout=30,
            )
            smoke = result.stdout
            if (result.returncode or "self_heal_coverage=FULLY_STATIC dispatch_misses=0" not in smoke
                    or "end_frame=2" not in smoke
                    or not any(f"final_pc=0x{pc:08x}" in smoke for pc in tail)):
                raise SystemExit(f"{region} {mode} did not complete the static fixture "
                                 f"(exit {result.returncode}):\n{smoke}")
            if save.read_bytes() != sentinel:
                raise SystemExit(f"{region} {mode} corrupted the existing save")
            digest = (hashlib.sha256(state.read_bytes()).hexdigest(),
                      next(line for line in smoke.splitlines() if line.startswith("final_pc=")))
            if mode == "stock":
                reference[region] = digest
            elif digest != reference[region]:
                raise SystemExit(f"Guest state mismatch between stock and compact in {region}")
            else:
                print(f"PASS: Windows {region} stock vs compact state, coverage and save match", flush=True)

    if re.search(r"\] (Building|Linking) ", build_report()):
        raise SystemExit("Unchanged Windows compact build did not reuse its guest objects")
    with (output / "generated/recompiled.h").open("a", encoding="utf-8") as header:
        header.write("\n// Incremental-build fixture.\n")
    require_compact(build_report())
    print("PASS: Windows warm build reused objects; header change rebuilt both folded shards", flush=True)


if __name__ == "__main__":
    main()
