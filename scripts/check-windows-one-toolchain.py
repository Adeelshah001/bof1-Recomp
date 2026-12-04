#!/usr/bin/env python3
"""Exercise the Windows package compiler and runtime overlay without a player ROM."""
import argparse
import os
import re
import runpy
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMPILER = Path("preparation/mingw64/bin/g++.exe")
SPECS = Path("preparation/mingw64/lib/gcc/x86_64-w64-mingw32/16.2.0/specs")
ENGINE = Path("preparation/gbarecomp")
LEGACY = Path("overlay_toolchain/mingw64/bin/g++.exe")


def fixture_package(path, specs, mode):
    """Only resolver inputs. Never clone the 400 MiB compiler or data."""
    files = [COMPILER, ENGINE / "src/runtime/overlay_runtime_arm.h",
             ENGINE / "src/runtime/overlay_abi.h", ENGINE / "src/armv4t/runtime_wait_inline.h",
             ENGINE / "src/armv4t/runtime_arm_types.h"]
    if mode == "old":
        files.append(LEGACY)
    for name in files:
        file = path / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.touch(exist_ok=False)
    if mode == "current":
        target = path / SPECS
        target.parent.mkdir(parents=True)
        with target.open("xb") as output:
            output.write(specs)


def resolver(build):
    source = (ROOT / "src/main.cpp").read_text(encoding="utf-8")
    patterns = [
        r"^void SetDefaultEnv\(.*?^}$",
        r"^std::string Narrow\(.*?^}$",
        r"^std::string PathString\(.*?^}$",
        r"^struct WindowsHealPaths\b.*?^};$",
        r"^WindowsHealPaths ResolveWindowsHealPaths\(.*?^}$",
    ]
    with (build / "windows-heal-paths.inc").open("x", encoding="utf-8") as output:
        for pattern in patterns:
            match = re.search(pattern, source, re.MULTILINE | re.DOTALL)
            if match is None:
                raise SystemExit("Production Windows resolver changed; update its native fixture")
            output.write(match[0] + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("install", type=Path, help="Extracted Windows benchmark package")
    parser.add_argument("--objdump", type=Path, required=True, help="Verified bootstrap PE inspection tool")
    args = parser.parse_args()
    if os.name != "nt":
        parser.error("this check needs native Windows")
    install = args.install.resolve()
    compiler = install / COMPILER
    engine = install / ENGINE
    clone = install / LEGACY.parents[1]
    if clone.exists() or not compiler.is_file() or not (install / SPECS).is_file():
        raise SystemExit("Expected one repaired compiler inside the staged Windows package")

    load = runpy.run_path(str(ROOT / "scripts/bench-windows-codegen-build.py"))["cmake_cache"]
    ref = load(install / "LocalBuild/profiles/usa/build/CMakeCache.txt")
    for key, layout in (("CMAKE_CXX_COMPILER", COMPILER),
                        ("CMAKE_C_COMPILER", COMPILER.with_name("gcc.exe")),
                        ("CMAKE_RC_COMPILER", COMPILER.with_name("windres.exe"))):
        if Path(ref[key]).resolve() != install / layout:
            raise SystemExit(f"The package setup chose a different {key}: {ref[key]}")

    work = Path(tempfile.mkdtemp(prefix="Windows one compiler ", dir=install.parent))
    settings = ["CMAKE_MAKE_PROGRAM", "CMAKE_CXX_COMPILER", "CMAKE_C_COMPILER",
                "CMAKE_RC_COMPILER", "CMAKE_EXE_LINKER_FLAGS", "SDL2_INCLUDE_DIR", "SDL2_LIBRARY"]

    def build_probe(name, legacy=False):
        build = work / name
        build.mkdir()
        resolver(build)
        cmake = ref["CMAKE_COMMAND"]
        subprocess.run([cmake, "-S", str(ROOT / "tests/fixtures/one-toolchain"), "-B", str(build),
                        "-G", "Ninja", "-DCMAKE_BUILD_TYPE=Release", f"-DGBARECOMP_ROOT={engine.as_posix()}",
                        f"-DBOF1R_PROBE_BAKED_HEADERS={'ON' if legacy else 'OFF'}",
                        *[f"-D{key}={ref[key]}" for key in settings if key in ref]], check=True, timeout=60)
        subprocess.run([cmake, "--build", str(build), "--target", "one-toolchain-probe", "--parallel", "4"],
                       check=True, timeout=300)
        return build / "one-toolchain-probe.exe"

    probe = build_probe("build")
    cache = work / "cold overlay cache"
    env = dict(os.environ)
    # Don't let the hosted runner's own compiler/DLLs mask a missing file.
    system_dir = Path(os.environ["SystemRoot"])
    env["PATH"] = os.pathsep.join((str(system_dir / "System32"), str(system_dir)))
    for key in ("GBARECOMP_HEAL_BACKEND", "GBARECOMP_HEAL_CXX", "GBARECOMP_HEAL_INCLUDE_ROOT"):
        env.pop(key, None)

    def report_imports(library):
        result = subprocess.run([str(args.objdump.resolve()), "-p", str(library)], env=env,
                                text=True, capture_output=True, check=True, timeout=15)
        imports = re.findall(r"(?m)^\s*DLL Name: (\S+)", result.stdout)
        if not imports:
            raise SystemExit("Cannot inspect the test overlay's Windows DLL imports")
        print(f"Native overlay DLL imports: {', '.join(imports)}", flush=True)

    def check(app, root, expected_compiler, expected_engine, mode="resolve", test_env=env,
              executable=probe, overlay_cache=cache):
        try:
            subprocess.run([str(executable), str(app), str(root), str(expected_compiler), str(expected_engine),
                            mode, str(overlay_cache)], cwd=work, env=test_env, check=True, timeout=30)
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
            for log in sorted(overlay_cache.glob("*.log")):
                with log.open("rb") as stream:
                    print(f"--- {mode} compiler stderr/stdout ({log.name}) ---",
                          stream.read(64 * 1024).decode("utf-8", errors="replace"), sep="\n", flush=True)
            for library in overlay_cache.glob("*.dll"):
                report_imports(library)
            raise

    current = work / "other package Ω 日本"
    old = work / "older package"
    incomplete = work / "incomplete package"
    specs = (install / SPECS).read_bytes()
    fixture_package(current, specs, "current")
    fixture_package(old, specs, "old")
    fixture_package(incomplete, specs, "incomplete")
    bare = work / "bare overlay"
    (bare / LEGACY).parent.mkdir(parents=True)
    (bare / LEGACY).touch(exist_ok=False)
    check(current, install, current / COMPILER, current / ENGINE)
    check(incomplete, install, compiler, incomplete / ENGINE)
    check(old, install, old / LEGACY, old / ENGINE)
    check("", old, old / LEGACY, old / ENGINE)
    check("", bare, bare / LEGACY, "")
    try:
        check(install, current, compiler, engine, "cold")
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
        # Same real compiler, headers and spaced paths, but resolve headers the
        # legacy way (baked path). This diagnostic never permits a failed gate.
        try:
            legacy = build_probe("legacy control build", legacy=True)
            check(install, current, compiler, engine, "legacy-cold", executable=legacy,
                  overlay_cache=work / "legacy overlay cache")
        except subprocess.SubprocessError:
            print("Legacy control failed too.", flush=True)
        else:
            print("Legacy baked-header control passed.", flush=True)
        raise
    dll = list(cache.glob("*.dll"))
    if len(dll) != 1:
        raise SystemExit("Cold self-heal did not publish exactly one native DLL")
    report_imports(dll[0])
    check("", install, compiler, engine, "warm",
          dict(env, GBARECOMP_HEAL_CXX=str(work / "compiler absent.exe"),
               GBARECOMP_HEAL_INCLUDE_ROOT=str(work / "headers absent")))
    if clone.exists():
        raise SystemExit("The test now has an unexpected second compiler")
    print("PASS: one shipped compiler, correct current/active/legacy paths, "
          "real cold self-heal execution and compiler-free warm load", flush=True)


if __name__ == "__main__":
    main()
