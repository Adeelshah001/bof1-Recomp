#!/usr/bin/env python3
"""Compare two clean BOF1R native builds from one prepared install; no ROM upload."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import statistics
import subprocess
import sys
import tempfile
import time


CACHE_KEYS = (
    "GBARECOMP_ROOT", "BOF1R_OMNI_REGION", "BOF1R_RECOMP_OUTPUT",
    "GBARECOMP_GENERATED_BIOS_DIR", "GBARECOMP_RUNTIME_UI_ROOT",
    "SDL2_INCLUDE_DIR", "SDL2_LIBRARY",
    "CMAKE_MAKE_PROGRAM", "CMAKE_C_COMPILER", "CMAKE_CXX_COMPILER",
    "CMAKE_RC_COMPILER", "CMAKE_C_FLAGS_RELEASE", "CMAKE_CXX_FLAGS_RELEASE",
    "CMAKE_EXE_LINKER_FLAGS",
)
SHARD = re.compile(r"recompiled_[0-9]{3}\.cpp")
OBJECT = re.compile(r"(recompiled_[0-9]{3}\.cpp)\.(?:obj|o)")
OPT = re.compile(r"(?<!\S)-O[0-3gzs]?(?=\s|$)")
SIBLING = re.compile(r"(?<!\S)-f(?:no-)?optimize-sibling-calls(?=\s|$)")


def cmake_cache(path):
    cache = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if line and not line.startswith(("#", "//")) and "=" in line:
            key_type, value = line.split("=", 1)
            cache[key_type.split(":", 1)[0]] = value
    return cache


def checked(args, log):
    with log.open("xb") as output:
        start = time.perf_counter()
        result = subprocess.run(args, stdout=output, stderr=subprocess.STDOUT)
    if result.returncode:
        raise SystemExit(f"{log.name} failed with exit code {result.returncode}; see {log}")
    return round(time.perf_counter() - start, 3)


def shard_flags(build, sources, expected, require_sibling_calls):
    database = json.loads((build / "compile_commands.json").read_text(encoding="utf-8"))
    flags = {}
    for entry in database:
        src = Path(entry["file"])
        if src.name in sources and SHARD.fullmatch(src.name):
            options = OPT.findall(entry["command"])
            sibling = SIBLING.findall(entry["command"])
            if src.name in flags or not options or options[-1] != expected:
                raise SystemExit(f"{src.name} does not use the expected effective flag {expected}")
            if require_sibling_calls and sibling[-1:] != ["-foptimize-sibling-calls"]:
                raise SystemExit(f"{src.name} does not explicitly enable sibling calls")
            flags[src.name] = options[-1]
    if set(flags) != sources:
        raise SystemExit("CMake did not include every expected generated shard")
    return flags


def shard_times(build, sources):
    times = {}
    lines = (build / ".ninja_log").read_text(encoding="utf-8").splitlines()
    for line in lines[1:]:
        start, end, _, output, _ = line.split("\t", 4)
        output = output.replace("\\", "/")
        match = OBJECT.fullmatch(output.rsplit("/", 1)[-1])
        if match and "/gbarecomp_game.dir/" in "/" + output:
            times[match[1]] = round((int(end) - int(start)) / 1000, 3)
    if set(times) != sources:
        raise SystemExit("Ninja did not record one successful compile per fresh shard")
    return times


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference_build", type=Path, help="existing LocalBuild/profiles/usa/build folder")
    parser.add_argument("--candidate", choices=("Og", "O1", "O2"), default="O1")
    parser.add_argument("--jobs", type=int, choices=(1, 4), default=4)
    parser.add_argument("--reverse", action="store_true", help="run the lower-optimization candidate first")
    parser.add_argument("--compact", action="store_true", help="also compare opt-in factoring to the same unmodified candidate flags")
    parser.add_argument("--summary", type=Path, help="write only aggregate timings and compiler identity, never generated output")
    args = parser.parse_args()
    if args.compact and args.candidate != "O1":
        parser.error("compact evaluation is supported only against O1 + sibling calls")

    reference = args.reference_build.resolve()
    cache = cmake_cache(reference / "CMakeCache.txt")
    if cache.get("CMAKE_GENERATOR") != "Ninja" or cache.get("CMAKE_BUILD_TYPE") != "Release":
        parser.error("the reference must already be configured as Release with Ninja")
    source = Path(cache["CMAKE_HOME_DIRECTORY"])
    cmake = Path(cache["CMAKE_COMMAND"])
    compiler = Path(cache["CMAKE_CXX_COMPILER"])
    generated = Path(cache["BOF1R_RECOMP_OUTPUT"]) / "generated"
    shards = {p.name: p.stat().st_size for p in generated.iterdir() if SHARD.fullmatch(p.name)}
    if not shards or not (generated / "dispatch_table.cpp").is_file():
        parser.error("the reference setup must have completed code generation")

    work = Path(tempfile.mkdtemp(prefix="BOF1R native compile comparison "))
    print(f"Fresh build folders and local logs: {work}", flush=True)
    settings = [f"-D{key}={cache[key]}" for key in CACHE_KEYS if cache.get(key)]
    stats = {
        "jobs": args.jobs,
        "logical_cpus": os.cpu_count(),
        "compiler": subprocess.check_output([str(compiler), "--version"], text=True).splitlines()[0],
        "source_shards": len(shards),
        "source_bytes": sum(shards.values()),
        "runs": [],
    }
    with compiler.open("rb") as fp:
        stats["compiler_sha256"] = hashlib.file_digest(fp, "sha256").hexdigest()

    variants = ["O3", args.candidate]
    if args.compact:
        variants.append(args.candidate + "-compact")
    if args.reverse:
        variants.reverse()
    for variant in variants:
        build = work / variant
        compact = variant.endswith("-compact")
        optimization = variant.removesuffix("-compact")
        candidate = optimization != "O3"
        # Guest tail-dispatch edges must remain sibling calls to avoid stack growth.
        options = f"-{optimization}" + (" -foptimize-sibling-calls" if candidate else "")
        hook = work / f"{variant}-tail.cmake"
        hook.write_text(
            f"cmake_language(DEFER CALL target_compile_options gbarecomp_game PRIVATE {options})\n",
            encoding="ascii",
        )
        config = [str(cmake), "-S", str(source), "-B", str(build), "-G", "Ninja",
                  "-DCMAKE_BUILD_TYPE=Release", "-DCMAKE_TRY_COMPILE_CONFIGURATION=Release",
                  "-DCMAKE_EXPORT_COMPILE_COMMANDS=ON",
                  "-DCMAKE_C_COMPILER_LAUNCHER=", "-DCMAKE_CXX_COMPILER_LAUNCHER=",
                  f"-DCMAKE_RUNTIME_OUTPUT_DIRECTORY={build / 'stage'}", *settings,
                  f"-DCMAKE_PROJECT_BOF1R_INCLUDE={hook}",
                  f"-DBOF1R_COMPACT_GUEST_PYTHON={sys.executable if compact else ''}"]
        configure_seconds = checked(config, work / f"{variant}-configure.log")
        shard_flags(build, set(shards), f"-{optimization}", candidate)
        print(f"Building fresh -{variant} objects with {args.jobs} jobs", flush=True)
        if compact:
            os.environ["BOF1R_COMPACT_REPORT"] = "1"
        build_seconds = checked([str(cmake), "--build", str(build), "--target", "BOF1R",
                                 "--parallel", str(args.jobs)], work / f"{variant}-build.log")
        counts = {}
        if compact:
            log = (work / f"{variant}-build.log").read_text(encoding="utf-8", errors="replace")
            for shard, count in re.findall(r"^BOF1R_COMPACT_OK (recompiled_\d{3}\.cpp) (\d+)\s*$", log, re.MULTILINE):
                if shard in counts or not int(count):
                    raise SystemExit(f"Ambiguous or empty compact result for {shard}")
                counts[shard] = int(count)
            if set(counts) != set(shards) or "Using original generated source for" in log:
                raise SystemExit("Experimental wrapper did not successfully fold every synthetic shard")
        times = shard_times(build, set(shards))
        executable = build / "stage/BOF1R.exe"
        stats["runs"].append({
            "generated_optimization": options,
            "compacted_instruction_counts": counts,
            "configure_seconds": configure_seconds,
            "build_and_link_seconds": build_seconds,
            "shard_seconds": times,
            "shard_median_seconds": round(statistics.median(times.values()), 3),
            "shard_max_seconds": max(times.values()),
            "shard_compile_seconds_sum": round(sum(times.values()), 3),
            "linked_executable_bytes": executable.stat().st_size,
        })
        summary = json.dumps(stats, indent=2)
        (work / f"{variant}-summary.json").write_text(summary + "\n", encoding="utf-8")
    if args.summary:
        with args.summary.open("x", encoding="utf-8") as out:
            out.write(summary + "\n")
    print(summary)


if __name__ == "__main__":
    main()
