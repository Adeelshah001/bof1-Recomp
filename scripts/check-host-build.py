#!/usr/bin/env python3
"""Compile and smoke-test BOF1R with private-data-free synthetic inputs."""
import argparse
import hashlib
import os
import platform
import struct
import subprocess
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]


def run(*args):
    subprocess.run(args, check=True)


def fixture(root, name, size, base):
    data = bytearray(size)
    # Original two-instruction ARM fixture; no game code or Nintendo logo.
    struct.pack_into("<I", data, 0, 0xEA00002E if base else 0xEAFFFFFE)
    if base:
        struct.pack_into("<I", data, 0xC0, 0xEAFFFFFE)
        data[0xA0:0xAC] = b"BOF1R CI    "
        data[0xAC:0xB0] = b"TEST"
        data[0xB2] = 0x96
        data[0xBD] = (-sum(data[0xA0:0xBD]) - 0x19) & 255
    binary = root / name
    config = root / (name + ".toml")
    binary.write_bytes(data)
    config.write_text(
        f'[program]\nname = "BOF1R CI fixture"\nid = "TEST"\nload_address = {base}\n'
        f'size = {size}\nentry_pc = {base}\n[identity]\nsha1 = "{hashlib.sha1(data).hexdigest()}"\n',
        encoding="utf-8",
    )
    return str(binary), str(config)


def stage_mac_package(work, cache):
    dist = work / "dist"
    run("python3", str(ROOT / "scripts/package-release.py"), "macos",
        "--version", "v0.0-omni-preview", "--output", str(dist), "--cache", str(cache))
    archive = dist / "BOF1R-v0.0-omni-preview-macos-universal.zip"
    with ZipFile(archive) as zipped:
        names = zipped.namelist()
        if any(name.lower().endswith((".gba", ".ips", ".sav")) for name in names):
            raise SystemExit("The Mac package contains game files")
    # Apple's unzip preserves the launcher's mode bits, unlike extractall.
    run("unzip", "-q", str(archive), "-d", str(work))
    return work / "Breath of Fire Recomp"


def check_launcher(install, rom):
    # Launch with an unrelated working directory. The setup must find
    # its own files and reject the synthetic ROM without opening a dialog.
    env = dict(os.environ, BOF1R_OMNI_HEADLESS="1")
    launcher = str(install / "BOF1R.command")
    cases = (
        (("--help",), 0, "BOF1R Omni"),
        (("--region", "invalid"), 2, "Select region usa, eu, or jp."),
        (("--rom", rom), 1, "Not a verified clean USA, European, or Japanese ROM."),
    )
    for args, expected, message in cases:
        result = subprocess.run((launcher, *args), cwd=install.parent, env=env,
                                stdin=subprocess.DEVNULL, capture_output=True, text=True,
                                timeout=30)
        if result.returncode != expected or message not in result.stdout + result.stderr:
            raise SystemExit(f"Unexpected launcher result for {args[0]}: "
                             f"{result.returncode}\n{result.stdout}{result.stderr}")
    print("PASS: packaged launcher starts and safely rejects invalid input", flush=True)

    # These stand-ins test dispatch of cached per-region executables,
    # without shipping a game or implementing a fixture bypass in setup.
    profiles = install / "LocalBuild/profiles"
    for region in ("usa", "eu", "jp"):
        profile = profiles / region
        profile.mkdir(parents=True)
        (profile / "game.toml").touch(exist_ok=False)
        game = profile / "BOF1R-game"
        game.write_text(
            '#!/bin/bash\nprintf "%s|%s|%s|%s\\n" '
            '"$(basename "$(dirname "$0")")" "$BOF1R_OMNI_REGION" '
            '"$BOF1R_OMNI_LANGUAGE" "$BOF1R_OMNI_LAUNCHER"\n',
            encoding="utf-8")
        game.chmod(0o755)

    for region, language in (("usa", "en"), ("eu", "en"), ("eu", "fr"),
                             ("eu", "de"), ("jp", "ja")):
        actual = subprocess.check_output(
            (launcher, "--region", region, "--language", language),
            cwd=install.parent, env=env, text=True, timeout=30).strip()
        expected = f"{region}|{region}|{language}|{launcher}"
        if actual != expected:
            raise SystemExit(f"Wrong launcher handoff: {actual!r}; expected {expected!r}")
    print("PASS: all supported region/language pairs route to their own profile", flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("work", type=Path, help="A new directory to hold test outputs")
    ap.add_argument("--cache", type=Path, required=True, help="Pinned upstream Git cache")
    ap.add_argument("--sdl-prefix", type=Path, required=True)
    ap.add_argument("--expected-arch", help="Check the native architecture on macOS")
    args = ap.parse_args()
    work = args.work.resolve()
    work.mkdir(parents=True, exist_ok=False)
    system = platform.system()
    machine = platform.machine()
    if args.expected_arch and (system != "Darwin" or machine != args.expected_arch):
        ap.error(f"expected native macOS {args.expected_arch}; got {system} {machine}")

    install = stage_mac_package(work, args.cache.resolve())
    prep = install / "preparation"
    framework = prep / "gbarecomp"
    compiler_build = work / "recompiler"
    jobs = str(min(4, os.cpu_count() or 1))
    run("cmake", "-S", str(framework), "-B", str(compiler_build), "-G", "Ninja",
        "-DCMAKE_BUILD_TYPE=Release", f"-DGBARECOMP_TOMLPP_INCLUDE_DIR={prep / 'tomlplusplus'}")
    run("cmake", "--build", str(compiler_build), "--target", "gba_recompile", "--parallel", jobs)

    recompiler = str(compiler_build / "gba_recompile")
    rom, rom_config = fixture(work, "fixture.gba", 512, 0x08000000)
    bios, bios_config = fixture(work, "fixture-bios.bin", 16384, 0)
    check_launcher(install, rom)
    output = work / "translation"
    run(recompiler, "--rom", rom, "--config", rom_config, "--out", str(output / "generated"))
    run(recompiler, "--bios", bios, "--config", bios_config, "--out", str(output / "bios"))

    sdl = args.sdl_prefix.resolve()
    suffix = ".dylib" if system == "Darwin" else ".so"
    build = work / "build"
    config = [
        "cmake", "-S", str(install), "-B", str(build), "-G", "Ninja", "-DCMAKE_BUILD_TYPE=Release",
        f"-DGBARECOMP_ROOT={framework}", f"-DBOF1R_RECOMP_OUTPUT={output}",
        f"-DGBARECOMP_GENERATED_BIOS_DIR={output / 'bios'}",
        f"-DSDL2_INCLUDE_DIR={sdl / 'include/SDL2'}",
        f"-DSDL2_LIBRARY={sdl / 'lib' / ('libSDL2' + suffix)}",
    ]


    executable = str(build / "BOF1R.exe")
    fixture_sha1 = hashlib.sha1(Path(rom).read_bytes()).hexdigest()
    env = dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy",
               GBARECOMP_DIAGNOSTICS="0", GBARECOMP_BIOS_SKIP_INTRO="1")
    for region in ("usa", "eu", "jp"):
        # Reuse the identical fixture translations and rebuild only host code
        # affected by the compile-time region. No official ROM ever enters CI.
        run(*config, f"-DBOF1R_OMNI_REGION={region}")
        run("cmake", "--build", str(build), "--target", "BOF1R", "--parallel", jobs)
        if system == "Darwin":
            native = subprocess.check_output(["lipo", "-archs", executable], text=True).strip()
            if native != (args.expected_arch or machine):
                raise SystemExit(f"unexpected {region} executable architecture: {native}")
            run("otool", "-L", executable)
        smoke = subprocess.run(
            (executable, "--config", rom_config, "--rom", rom, "--bios", bios,
             "--rom-sha1", fixture_sha1, "--steps", "10", "--no-window"),
            cwd=work, env=env, check=True, text=True, stdout=subprocess.PIPE, timeout=30)
        if "self_heal_coverage=FULLY_STATIC dispatch_misses=0" not in smoke.stdout:
            raise SystemExit(f"Fixture did not run with static dispatch ({region}): {smoke.stdout}")
        print(f"PASS: {region} native compile and synthetic static execution ({machine})", flush=True)



if __name__ == "__main__":
    main()
