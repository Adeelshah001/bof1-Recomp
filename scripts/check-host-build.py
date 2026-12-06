#!/usr/bin/env python3
"""Compile and smoke-test BOF1R with private-data-free synthetic inputs."""
import argparse
import hashlib
import os
import platform
import re
import struct
import subprocess
import sys
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]


def run(*args):
    subprocess.run(args, check=True)


def fixture(root, name, base):
    data = bytearray(8192 if base else 16384)
    if base:
        # ARM reset branches over the header, sets r4 to EWRAM, and enters Thumb.
        struct.pack_into("<I", data, 0, 0xEA00002E)
        struct.pack_into("<4I", data, 0xC0, 0xE3A04402, 0xE59F0000, 0xE12FFF10, base + 0xD1)
        data[0xA0:0xAC] = b"BOF1R CI    "
        data[0xAC:0xB0] = b"TEST"
        data[0xB2] = 0x96
        data[0xBD] = (-sum(data[0xA0:0xBD]) - 0x19) & 255
        offset = 0xD0
        functions = []
        for function in range(8):
            functions.append(f'[[extra_func]]\naddr = {base + offset}\nmode = "thumb"\n')
            for block in range(32):
                addr = ((block + function) & 31) << 6
                mix = (block * 37 + function * 59) & 255
                # Same instruction mix as the Windows benchmark, with initialized r4.
                struct.pack_into("<8H", data, offset, 0x6820 | addr, 0x4048, 0x3000 | mix,
                                 0x2800 | (mix ^ 0xA5), 0x4148, 0x4310, 0x6020 | addr, 0x3101)
                offset += 16
            # Jump over a Thumb NOP to the next function.
            struct.pack_into("<2H", data, offset, 0xE000, 0x46C0)
            offset += 4
        sections = "codegen_shards = 2\n[identity]\n"
        # Independent guest functions tail-dispatch to each other until the frame limit.
        tail = (base + offset, base + offset + 4)
        struct.pack_into("<3H", data, offset, 0xE000, 0x46C0, 0xE7FC)
        functions.extend(f'[[extra_func]]\naddr = {addr}\nmode = "thumb"\n' for addr in tail)
    else:
        struct.pack_into("<I", data, 0, 0xEAFFFFFE)
        functions, tail = [], ()
        sections = "[identity]\n"

    binary = root / name
    config = root / (name + ".toml")
    binary.write_bytes(data)
    config.write_text(
        f'[program]\nname = "BOF1R CI fixture"\nid = "TEST"\nload_address = {base}\n'
        f'size = {len(data)}\nentry_pc = {base}\n{sections}sha1 = "{hashlib.sha1(data).hexdigest()}"\n'
        '[save]\ntype = "sram"\n' + "\n".join(functions),
        encoding="utf-8",
    )
    return str(binary), str(config), tail


def stage_package(work, cache, port):
    dist = work / "dist"
    run(sys.executable, str(ROOT / "scripts/package-release.py"), port,
        "--version", "v0.0-omni-preview", "--output", str(dist), "--cache", str(cache))
    archive, = dist.glob("*.zip")
    run(sys.executable, str(ROOT / "scripts/check-release.py"), str(archive))
    with ZipFile(archive) as zipped:
        if any(name.lower().endswith((".gba", ".ips", ".sav")) for name in zipped.namelist()):
            raise SystemExit(f"The {port} package contains game files")
    # unzip preserves executable mode bits.
    run("unzip", "-q", str(archive), "-d", str(work))
    return work / "Breath of Fire Recomp"

def check_launcher(install, rom, port):
    # Launch with an unrelated working directory. The setup must find
    # its own files and reject the synthetic ROM without opening a dialog.
    env = dict(os.environ, BOF1R_OMNI_HEADLESS="1")
    launcher = str(install / ("BOF1R.command" if port == "macos" else "BOF1R.exe"))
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


def require_compact(build_log):
    folded = re.findall(r"^BOF1R_COMPACT_OK (recompiled_\d{3}\.cpp) ([1-9]\d*)$", build_log, re.MULTILINE)
    if ([name for name, _ in sorted(folded)] != ["recompiled_000.cpp", "recompiled_001.cpp"] or
            "Using original generated source for" in build_log):
        raise SystemExit("Optional compact backend was not used successfully for the Thumb fixture")
    print(f"PASS: compiled {sum(int(count) for _, count in folded)} folded instructions", flush=True)


def snapshot_sections(data):
    # Pinned GBAS v5: magic/version/ROM SHA-1/count, then tagged payloads.
    if len(data) < 52 or data[:8] != b"GBAS\x05\x00\x00\x00":
        raise ValueError("unexpected GBAS version or truncated header")
    count, = struct.unpack_from("<I", data, 48)
    sections = {"HEAD": data[:52]}
    offset = 52
    for _ in range(count):
        tag, length = struct.unpack_from("<4sI", data, offset)
        offset += 8
        tag = tag.decode("ascii")
        if not tag.isprintable() or tag in sections or offset + length > len(data):
            raise ValueError("invalid GBAS section table")
        sections[tag] = data[offset:offset + length]
        offset += length
    if offset != len(data):
        raise ValueError("unframed GBAS data")
    return sections


def explain_difference(label, left, right):
    print(f"Mismatch: {label}", flush=True)
    try:
        states = []
        for data, counters in (left, right):
            print(f"  SHA256={hashlib.sha256(data).hexdigest()} {counters}", flush=True)
            chunks = snapshot_sections(data)
            states.append(chunks)
            cpu = struct.unpack_from("<17I", chunks["CPU0"])
            timing = struct.unpack("<4Qq", chunks["TIME"])
            meta = struct.unpack("<3Q", chunks["META"])
            print(f"  registers={','.join(f'{reg:08x}' for reg in cpu[:16])} cpsr={cpu[16]:08x} "
                  f"guest_cycles/vblanks/yield/pending/budget={timing} steps/idle_cycles/frames={meta}",
                  flush=True)
    except (KeyError, UnicodeError, ValueError, struct.error) as error:
        print(f"  Cannot decode pinned diagnostic fields: {error}", flush=True)
        return
    a, b = states
    for tag in sorted(a.keys() | b.keys()):
        src, dst = a.get(tag, b""), b.get(tag, b"")
        if src == dst:
            continue
        # Byte offsets within each differing section locate real fields or compiler padding.
        offsets = [i for i, (x, y) in enumerate(zip(src, dst)) if x != y]
        sample = ", ".join(f"+{i:#x}:{src[i]:02x}>{dst[i]:02x}" for i in offsets[:12])
        print(f"  {tag}: lengths {len(src)}/{len(dst)}; {len(offsets) + abs(len(src)-len(dst))}"
              f" differing bytes; {sample}", flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("work", type=Path, help="A new directory to hold test outputs")
    ap.add_argument("--cache", type=Path, required=True, help="Pinned upstream Git cache")
    ap.add_argument("--sdl-prefix", type=Path, required=True)
    ap.add_argument("--expected-arch", help="Check the native process architecture")
    args = ap.parse_args()
    work = args.work.resolve()
    work.mkdir(parents=True, exist_ok=False)
    system = platform.system()
    if system == "Linux":
        probe = work / "legacy-updater-preview"
        run(os.environ.get("CXX", "c++"), "-std=c++20", "-I", str(ROOT / "src"),
            str(ROOT / "tests/fixtures/legacy-updater-preview.cpp"), "-o", str(probe))
        run(str(probe), str(work / "legacy-updater-fixtures"))
    machine = platform.machine()
    if system not in ("Darwin", "Linux") or (args.expected_arch and machine != args.expected_arch):
        ap.error(f"unexpected native host: {system} {machine} (expected {args.expected_arch})")
    port = "macos" if system == "Darwin" else "linux"
    install = stage_package(work, args.cache.resolve(), port)
    prep = install / "preparation"
    framework = prep / "gbarecomp"
    run(sys.executable, str(ROOT / "scripts/check-controller-config.py"), str(framework))
    # Compile against the packaged, fully patched headers. Visual and audio
    # comparisons use a privately supplied USA ROM outside public CI.
    runtime = framework / "src/runtime"
    cxx = os.environ.get("CXX", "c++")
    includes = ["-I", str(runtime), "-I", str(args.sdl_prefix / "include/SDL2")]
    for fixture_name, source in (
        ("field-provenance", ROOT / "tests/fixtures/field-view-stale-provenance.cpp"),
        ("controller-captions", ROOT / "tests/fixtures/controls-labels/check.cpp"),
    ):
        probe = work / fixture_name
        run(cxx, "-std=c++20", *includes, "-I", str(ROOT / "src"),
            "-I", str(framework / "src/gba"), "-I", str(framework / "src/armv4t"), str(source), "-o", str(probe))
        run(str(probe))
    for fixture_name in ("recomp_menu_blend_test", "recomp_menu_audio_test"):
        run(cxx, "-std=c++20", *includes, "-c", str(ROOT / "agent-docs/tools" / (fixture_name + ".cpp")),
            "-o", str(work / (fixture_name + ".o")))
    compiler_build = work / "recompiler"
    jobs = str(min(4, os.cpu_count() or 1))
    run("cmake", "-S", str(framework), "-B", str(compiler_build), "-G", "Ninja",
        "-DCMAKE_BUILD_TYPE=Release", f"-DGBARECOMP_TOMLPP_INCLUDE_DIR={prep / 'tomlplusplus'}")
    run("cmake", "--build", str(compiler_build), "--target", "gba_recompile", "--parallel", jobs)

    recompiler = str(compiler_build / "gba_recompile")
    rom, rom_config, tail = fixture(work, "fixture.gba", 0x08000000)
    bios, bios_config, _ = fixture(work, "fixture-bios.bin", 0)
    check_launcher(install, rom, port)
    output = work / "translation"
    run(recompiler, "--rom", rom, "--config", rom_config, "--out", str(output / "generated"))
    run(recompiler, "--bios", bios, "--config", bios_config, "--out", str(output / "bios"))

    build = work / "build with spaces"
    # Keep the regression target out of production CMake and the player ZIP.
    probe_source = ROOT / "tests/fixtures/compile-guest/audio-snapshot-padding.cpp"
    fast_forward_probe = ROOT / "tests/fixtures/fast-forward-menu.cpp"
    probe_hook = work / "audio-snapshot-probe.cmake"
    probe_hook.write_text(
        'function(bof1r_audio_snapshot_probe)\n'
        f'    add_executable(audio-snapshot-probe EXCLUDE_FROM_ALL [==[{probe_source}]==])\n'
        '    target_compile_features(audio-snapshot-probe PRIVATE cxx_std_20)\n'
        '    target_include_directories(audio-snapshot-probe PRIVATE "${GBARECOMP_ROOT}/src/debug")\n'
        '    target_link_gbarecomp_runtime_stack(audio-snapshot-probe gbarecomp_game)\n'
        f'    add_executable(fast-forward-probe EXCLUDE_FROM_ALL [==[{fast_forward_probe}]==])\n'
        '    target_compile_features(fast-forward-probe PRIVATE cxx_std_20)\n'
        '    target_link_gbarecomp_runtime_stack(fast-forward-probe gbarecomp_game)\n'
        'endfunction()\n'
        'cmake_language(DEFER CALL bof1r_audio_snapshot_probe)\n',
        encoding="utf-8",
    )
    config = [
        "cmake", "-S", str(install), "-B", str(build), "-G", "Ninja", "-DCMAKE_BUILD_TYPE=Release",
        f"-DGBARECOMP_ROOT={framework}", f"-DBOF1R_RECOMP_OUTPUT={output}",
        f"-DGBARECOMP_GENERATED_BIOS_DIR={output / 'bios'}",
        f"-DCMAKE_PREFIX_PATH={args.sdl_prefix.resolve()}",
        f"-DCMAKE_PROJECT_BOF1R_INCLUDE={probe_hook}",
    ]
    native_build = ["cmake", "--build", str(build), "--target", "BOF1R", "--parallel", jobs]
    executable = str(build / "BOF1R.exe")
    fixture_sha1 = hashlib.sha1(Path(rom).read_bytes()).hexdigest()
    env = dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", TZ="UTC", LC_ALL="C",
               GBARECOMP_DIAGNOSTICS="0", GBARECOMP_BIOS_SKIP_INTRO="1", RECOMP_RTC_EPOCH="1700000000")
    benchmark_env = dict(os.environ, BOF1R_COMPACT_REPORT="1")

    def build_report():
        result = subprocess.run(native_build, env=benchmark_env, text=True,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        print(result.stdout, end="", flush=True)
        result.check_returncode()
        return result.stdout

    def replay(region, label, frames):
        case = work / f"{region}-{label}"
        case.mkdir()
        save = case / "player.sav"
        save_contents = bytes(range(256)) * 128
        save.write_bytes(save_contents)
        state = case / "final.state"
        smoke = subprocess.check_output(
            (executable, "--config", rom_config, "--rom", rom, "--bios", bios,
             "--rom-sha1", fixture_sha1, "--save", str(save), "--dump-state", str(state),
             "--frames", str(frames), "--uncapped", "--no-window"),
            cwd=case, env=env, text=True, timeout=30, stderr=subprocess.STDOUT)
        if ("self_heal_coverage=FULLY_STATIC dispatch_misses=0" not in smoke or
                not any(f"final_pc=0x{pc:08x}" in smoke for pc in tail) or
                not re.search(rf"\bend_frame={frames}\b", smoke)):
            raise SystemExit(f"{region} {label} did not execute the entire Thumb fixture:\n{smoke}")
        if save.read_bytes() != save_contents:
            raise SystemExit(f"{region} {label} corrupted the pre-existing save fixture")
        counters = next(line for line in smoke.splitlines() if line.startswith("final_pc="))
        return state.read_bytes(), counters

    reference = {}
    divergent = []
    for compact, python in ((False, ""), (True, sys.executable)):
        for region in ("usa", "eu", "jp"):
            # Switching compiler launchers invalidates guest objects, not fixed host/runtime code.
            run(*config, f"-DBOF1R_OMNI_REGION={region}", f"-DBOF1R_COMPACT_GUEST_PYTHON={python}")
            log = build_report()
            if region == "usa" and not compact:
                run("cmake", "--build", str(build), "--target", "audio-snapshot-probe",
                    "fast-forward-probe", "--parallel", jobs)
                run(str(build / "audio-snapshot-probe"))
                subprocess.run((str(build / "fast-forward-probe"),), env=env, check=True)
            if region == "usa" and compact:
                require_compact(log)
            if not compact and "BOF1R_COMPACT_OK" in log:
                raise SystemExit("Default build unexpectedly used the optional compact backend")
            if system == "Darwin":
                native = subprocess.check_output(["lipo", "-archs", executable], text=True).strip()
                if native != machine:
                    raise SystemExit(f"unexpected {region} executable architecture: {native}")
            mode = "compact" if compact else "stock"
            frame1 = replay(region, f"{mode}-frame1", 1)
            final = replay(region, f"{mode}-frame2-a", 2)
            repeat = replay(region, f"{mode}-frame2-b", 2)
            if not compact:
                reference[region] = (frame1, final, repeat)
                continue
            stock_frame1, stock_final, stock_repeat = reference[region]
            comparisons = (
                ("stock A/A at frame 2", stock_final, stock_repeat),
                ("compact B/B at frame 2", final, repeat),
                ("stock vs compact at frame 1", stock_frame1, frame1),
                ("stock vs compact at frame 2", stock_final, final),
            )
            failed = False
            for label, lhs, rhs in comparisons:
                if lhs != rhs:
                    explain_difference(f"{region} {label}", lhs, rhs)
                    failed = True
                else:
                    print(f"PASS: {region} {label} guest state and counters match ({machine})", flush=True)
            if failed:
                divergent.append(region)
    if divergent:
        raise SystemExit("Guest state mismatch in " + ", ".join(divergent))

    # The pinned engine refreshes its revision stamp, but unchanged objects must not build or link.
    if re.search(r"\] (Building|Linking) ", build_report()):
        raise SystemExit("Unchanged compact build did not reuse its guest objects")
    # The real compiler depfile, not a manually declared CMake input, must trigger this.
    with (output / "generated" / "recompiled.h").open("a", encoding="utf-8") as header:
        header.write("\n// Incremental-build fixture.\n")
    require_compact(build_report())
    print("PASS: header modification invalidated the compact guest include dependencies", flush=True)


if __name__ == "__main__":
    main()
