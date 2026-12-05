#!/usr/bin/env python3
"""Assemble player ZIPs from pinned source and verified tools."""
import argparse
import hashlib
import http.client
import io
import pathlib
import shutil
import subprocess
import tarfile
import tempfile
import urllib.error
import urllib.request
import uuid
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
FRAMEWORK = "c1a5fda36fb41c2fcba6c901692006ac69d50555"
ARM_CORE = "63dd32dd210a8bf18bbd11933393a7b87f9b3bf6"
TOML = "30172438cee64926dc41fdd9c11fb3ba5b2ba9de"
PATCHES = (
    "stage2-overlay-76936bd", "hidden-title-startup", "wide-blank-margins",
    "live-widescreen-toggle", "bof1r-fixes", "bof1r-wide-perf", "bof1r-recomp-menu", "bof1r-improved-xp",
    "bof1r-omni-language", "bof1r-audio-snapshot", "bof1r-input-remap", "bof1r-quit-game", "bof1r-overlay-include-root", "bof1r-jp-a0-palette",
    "bof1r-keyboard-remap",
    "bof1r-battle-entry-backdrop",
)
PATCHES += ("bof1r-menu-presentation",)
PATCHES += ("bof1r-menu-fullscreen",)
PATCHES += ("bof1r-controls-alt",)
PATCHES += ("bof1r-menu-resolution",)
PATCHES += ("bof1r-persistent-quick-save",)
PATCHES += ("bof1r-display-filter",)
PATCHES += ("bof1r-controls-labels",)
PATCHES += ("bof1r-wide-row-scratch",)
PATCHES += ("bof1r-fast-forward-cycle",)
WIN_TOOLS = (
    ("mstan/gbarecomp/v0.4.1/gbarecomp-cli-windows-x86_64.zip",
     "35e0d204026c5d3b13af77e5c02a869b9367f7865e9822c8f8233c6a45a23d9e"),
    ("libsdl-org/SDL/release-2.32.10/SDL2-devel-2.32.10-VC.zip",
     "af347939395a58b365846aaea27391e69f9ec9d4dd650d6ac40802159b418a6e"),
    ("brechtsanders/winlibs_mingw/16.2.0posix-23.1.3-14.0.0-ucrt-r3/"
     "winlibs-x86_64-posix-seh-gcc-16.2.0-mingw-w64ucrt-14.0.0-r3.zip",
     "3c69305081e4a647144339a936244fcf7d3d9e558319e1ad7be2cd2886d4b6a1"),
    ("Kitware/CMake/v3.31.10/cmake-3.31.10-windows-x86_64.zip",
     "13d1a463d7130df5339baedd63d8ae990aaf385062b2f42f372796143ae94086"),
    ("ninja-build/ninja/v1.13.2/ninja-win.zip",
     "07fc8261b42b20e71d1720b39068c2e14ffcee6396b76fb7a795fb460b78dc65"),
)


def run(*command, **kwargs):
    return subprocess.run(command, check=True, **kwargs)


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def git_cache(path, repository, revision):
    if not path.exists():
        run("git", "init", "--quiet", path)
    git = ("git", "-C", path)
    if subprocess.run((*git, "cat-file", "-e", f"{revision}^{{commit}}"),
                      stderr=subprocess.DEVNULL).returncode:
        run(*git, "fetch", "--quiet", "--depth", "1", f"https://github.com/{repository}.git", revision)
    assert run(*git, "rev-parse", f"{revision}^{{commit}}", capture_output=True, text=True).stdout.strip() == revision


def export(path, revision, destination, *members):
    destination.mkdir(parents=True, exist_ok=True)
    archive = run("git", "-C", path, "archive", revision, *members, capture_output=True).stdout
    with tarfile.open(fileobj=io.BytesIO(archive)) as zipped:
        zipped.extractall(destination, filter="data")


def fetch_tools(cache, references=WIN_TOOLS):
    results = []
    for reference, digest in references:
        owner, repo, tag, name = reference.split("/")
        target = cache / name
        if not target.exists():
            temporary = target.with_suffix(".download")
            link = f"https://github.com/{owner}/{repo}/releases/download/{tag}/{name}"
            for attempt in range(3):
                request = urllib.request.Request(
                    f"{link}?download={uuid.uuid4().hex}", headers={"Cache-Control": "no-cache"}
                )
                try:
                    with urllib.request.urlopen(request, timeout=120) as response, temporary.open("wb") as output:
                        shutil.copyfileobj(response, output)
                    break
                except urllib.error.HTTPError as error:
                    if attempt == 2 or error.code not in {429, 500, 502, 503, 504, 618}:
                        raise
                except (urllib.error.URLError, TimeoutError,
                        http.client.IncompleteRead):
                    if attempt == 2:
                        raise
            if sha256(temporary) != digest:
                raise ValueError(f"Checksum mismatch: {name}")
            temporary.replace(target)
        if sha256(target) != digest:
            raise ValueError(f"Checksum mismatch: {name}")
        results.append(target)
    return results


# --- Windows tool staging -------------------------------------------------
# The player package stages the tools as pruned folder trees, not the
# upstream archives. What sits beside BOF1R.exe only ever invokes: the
# recompiler CLI, cmake.exe (+ its module share), ninja.exe, the SDL2
# x64 headers/libs, and the MinGW subset below (game build + the runtime
# heal compile, which is the same g++ invocation shape). Everything else
# in the upstream bundles — ObjC/Fortran front-ends, gdb, a bundled
# python, doxygen, winlibs' own cmake/ctest, docs, locales, the SDL2
# 32-bit half — is dead weight: the winlibs archive alone was 273 MB of
# the 340 MB v0.2 ZIP, stored uncompressed because a ZIP in a ZIP does
# not deflate. File integrity in the staged trees comes from the
# package's own SHA256SUMS.txt manifest, which covers every file.

MINGW_TRIPLE = "x86_64-w64-mingw32"
MINGW_VERSION = "16.2.0"
# Compiler drivers + the binutils the drivers and CMake invoke.
MINGW_BIN_EXE = {
    "gcc.exe", "g++.exe", "c++.exe", "cpp.exe",
    f"{MINGW_TRIPLE}-gcc.exe", f"{MINGW_TRIPLE}-g++.exe",
    f"{MINGW_TRIPLE}-c++.exe", f"{MINGW_TRIPLE}-gcc-{MINGW_VERSION}.exe",
    "gcc-ar.exe", "gcc-nm.exe", "gcc-ranlib.exe",
    "ar.exe", "as.exe", "dlltool.exe", "ld.exe", "ld.bfd.exe", "nm.exe",
    "objcopy.exe", "ranlib.exe", "strip.exe", "windres.exe",
}
# DLLs the kept binaries import (PE import closure over the upstream
# tree; api-ms-win-* and the Windows system DLLs are not bundled), plus
# the target runtime DLLs a healed overlay DLL links against.
MINGW_BIN_DLL = {
    "libgcc_s_seh-1.dll", "libstdc++-6.dll", "libwinpthread-1.dll",
    "libgmp-10.dll", "libmpc-3.dll", "libmpfr-6.dll", "libisl-23.dll",
    "libiconv-2.dll", "libintl-8.dll", "libzstd.dll", "zlib1.dll",
    "libgomp-1.dll", "libssp-0.dll", "libatomic-1.dll",
}


def stage_mingw(source, dest):
    """Copy the used subset of an extracted winlibs mingw64 tree."""
    (dest / "bin").mkdir(parents=True)
    for name in sorted(MINGW_BIN_EXE | MINGW_BIN_DLL):
        shutil.copy2(source / "bin" / name, dest / "bin" / name)
    # libexec: the C/C++ front-ends and collect2. ObjC, Fortran and the
    # LTO compiler are never invoked (nothing builds with -flto); the
    # archive plugin stays because gcc-ar/gcc-ranlib pass it to ar.
    libexec = f"libexec/gcc/{MINGW_TRIPLE}/{MINGW_VERSION}"
    shutil.copytree(source / libexec, dest / libexec,
                    ignore=shutil.ignore_patterns(
                        "cc1obj.exe", "cc1objplus.exe", "f951.exe",
                        "lto1.exe", "g++-mapper-server.exe", "plugin"))
    # lib/gcc: CRT objects, libgcc, fixed headers. Fortran's coarray
    # libraries, its include dir and the GCC plugin dir are dropped.
    libgcc = f"lib/gcc/{MINGW_TRIPLE}/{MINGW_VERSION}"
    shutil.copytree(source / libgcc, dest / libgcc,
                    ignore=shutil.ignore_patterns(
                        "finclude", "plugin", "libcaf_*.a"))
    # Stage the same space-safe spec as the legacy Windows setup, without
    # writing into the player's packaged compiler tree. The exact pinned
    # driver's -dumpspecs endfile text is a single NUL-terminated PE string.
    guard = b"%:if-exists(default-manifest.o%s)"
    def endfile(driver):
        matches = [entry for entry in driver.read_bytes().split(b"\0") if guard in entry]
        if (len(matches) != 1 or not matches[0].isascii() or
                not matches[0].startswith(b"%{mdaz-ftz:") or not matches[0].endswith(b"crtend.o%s")):
            raise ValueError(f"Unrecognized WinLibs endfile spec: {driver.name}")
        return matches[0]
    spec = endfile(dest / "bin/gcc.exe")
    if spec != endfile(dest / "bin/g++.exe"):
        raise ValueError("WinLibs C and C++ endfile specs differ")
    with (dest / libgcc / "specs").open("xb") as output:
        output.write(b"*endfile:\n" + spec.replace(guard, b"default-manifest.o%s") + b"\n\n")
    # The game links statically, but G++'s runtime overlay DLL links
    # against the shared libgcc import archive.
    (dest / "lib").mkdir(exist_ok=True)
    shutil.copy2(source / "lib/libgcc_s.a", dest / "lib/libgcc_s.a")
    # Keep the C++ runtime archives; don't ship gdb's Python or yasm.
    for path in (source / "lib").iterdir():
        if path.is_file() and path.name.startswith(
                ("libstdc++", "libsupc++", "libssp")):
            shutil.copy2(path, dest / "lib" / path.name)
    shutil.copytree(source / "lib/bfd-plugins", dest / "lib/bfd-plugins")
    # C++ headers, and the target sysroot: its headers and import
    # libraries compress to a few MB and the exact link set is not
    # worth pruning file by file.
    shutil.copytree(source / "include/c++", dest / "include/c++")
    shutil.copytree(source / MINGW_TRIPLE / "include",
                    dest / MINGW_TRIPLE / "include")
    shutil.copytree(source / MINGW_TRIPLE / "lib",
                    dest / MINGW_TRIPLE / "lib")
    # The target-prefixed binutils the driver resolves beside the
    # sysroot (minus the two inspection tools nothing invokes).
    shutil.copytree(source / MINGW_TRIPLE / "bin",
                    dest / MINGW_TRIPLE / "bin",
                    ignore=shutil.ignore_patterns("objdump.exe", "readelf.exe"))


def stage_tools(cache, prep):
    cli, sdl, compiler, cmake, ninja = fetch_tools(cache)
    shutil.copy2(cli, prep)  # prebuilt recompiler, shipped as-is
    with tempfile.TemporaryDirectory(dir=prep) as folder:
        temp = pathlib.Path(folder)
        with zipfile.ZipFile(sdl) as archive:
            archive.extractall(temp / "sdl")
        sdl_src = temp / "sdl/SDL2-2.32.10"
        sdl_dst = prep / "SDL2-2.32.10"
        shutil.copytree(sdl_src / "include", sdl_dst / "include")
        (sdl_dst / "lib/x64").mkdir(parents=True)
        for name in ("SDL2.lib", "SDL2main.lib", "SDL2.dll"):
            shutil.copy2(sdl_src / "lib/x64" / name, sdl_dst / "lib/x64" / name)
        shutil.copy2(sdl_src / "LICENSE.txt", sdl_dst / "LICENSE.txt")
        with zipfile.ZipFile(cmake) as archive:
            archive.extractall(temp / "cmake")
        cmake_src = temp / "cmake" / cmake.stem
        (prep / "cmake/bin").mkdir(parents=True)
        shutil.copy2(cmake_src / "bin/cmake.exe", prep / "cmake/bin/cmake.exe")
        shutil.copytree(cmake_src / "share/cmake-3.31",
                        prep / "cmake/share/cmake-3.31")
        # CMake's license texts live in its doc tree; keep just those.
        for path in (cmake_src / "doc").rglob("*"):
            if path.is_file() and path.name in (
                    "COPYING", "Copyright.txt", "LICENSE", "NOTICE"):
                target = prep / "cmake/licenses" / path.name
                if not target.exists():
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(path, target)
        with zipfile.ZipFile(compiler) as archive:
            archive.extractall(temp / "gcc")
        stage_mingw(temp / "gcc/mingw64", prep / "mingw64")
    with zipfile.ZipFile(ninja) as archive:
        archive.extract("ninja.exe", prep)
    shutil.copy2(ROOT / "docs/ninja-license.txt", prep / "ninja-license.txt")


def prepare_sources(prep, cache, platform):
    framework = cache / "gbarecomp"
    arm = cache / "arm-recomp-core"
    git_cache(framework, "mstan/gbarecomp", FRAMEWORK)
    git_cache(arm, "mstan/arm-recomp-core", ARM_CORE)
    destination = prep / "gbarecomp"
    # Runtime, headers, CMake targets and their inputs are source-only Git blobs.
    export(framework, FRAMEWORK, destination)
    export(arm, ARM_CORE, destination / "external/arm-recomp-core")
    for patch in PATCHES:
        run("git", "apply", "--ignore-whitespace", ROOT / f"patches/gbarecomp-{patch}.patch", cwd=destination)
    if platform != "windows":
        toml = cache / "tomlplusplus"
        git_cache(toml, "marzer/tomlplusplus", TOML)
        export(toml, TOML, prep / "tomlplusplus", "LICENSE", "toml.hpp")


def stage_open_bios(prep):
    pin = "a30e9a96df083628b650724b7d4d7112b4070b98"
    upstream = f"https://raw.githubusercontent.com/Cult-of-GBA/BIOS/{pin}/"
    for filename, target, digest, limit in (
        ("bios.bin", "open-gba-bios.bin",
         "61af6e8c2db6cf24aa6924e8133f6a50833158fca33ff08ea5e11e1a06e132f2", 16384),
        ("LICENSE", "Cult-of-GBA-BIOS-LICENSE.txt",
         "761675b95595be4c2e452876a9c414479da22089f7ccf5a6613ca40a1c80675d", 4096),
    ):
        with urllib.request.urlopen(upstream + filename, timeout=30) as response:
            data = response.read(limit + 1)
        if len(data) > limit or hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f"Unexpected SHA-256 for Cult of GBA {filename}")
        (prep / target).write_bytes(data)
    shutil.copy2(ROOT / "scripts/open_bios.reference.toml", prep)


def stage_python(prep, cache):
    # Python.org's published SHA-256 for the Windows x64 embeddable package.
    archive = cache / "python-3.13.17-embed-amd64.zip"
    digest = "9e35319bffedab8b36ad44d8f377cb4f1733bcec257a0b6d04d94f01486ddb38"
    if not archive.exists():
        url = f"https://www.python.org/ftp/python/3.13.17/{archive.name}"
        with urllib.request.urlopen(url, timeout=60) as response:
            data = response.read(12 * 1024 * 1024)
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError("Unexpected SHA-256 for the Windows Python runtime")
        with archive.open("xb") as target:
            target.write(data)
    if sha256(archive) != digest:
        raise ValueError("Unexpected SHA-256 for the cached Windows Python runtime")
    with zipfile.ZipFile(archive) as obj:
        obj.extractall(prep / "python")


def stage_private_rom_only(package, prep, improved_ips):
    # Review builds only: the public workflow never passes a patch input.
    (prep / "Breath of Fire Improved 2.2.ips").write_bytes(improved_ips)
    (prep / "private-rom-only").write_text("Private ROM-only test. Public auto-updates disabled.\n", encoding="utf-8")
    game_config = package / "game.toml"
    retail = 'path = "game-data/gba_bios.bin"\nsha1 = "300c20df6731a33952ded8c436f7f186d25d3492"'
    replacement = 'path = "game-data/open-gba-bios.bin"\nsha1 = "2e41f9d30ecdf1c4540edf89ac16f49bf327edb7"'
    text = game_config.read_text(encoding="utf-8")
    if text.count(retail) != 1:
        raise ValueError("Expected one retail BIOS identity in game.toml")
    game_config.write_text(text.replace(retail, replacement), encoding="utf-8")
    shutil.copy2(ROOT / "docs/private-rom-only.md", package / "README.txt")


def assemble(platform, version, out, cache, cxx, improved_ips=None, bundled_ips=None):
    # Keep the staging tree outside dist for inspecting a failed build.
    folder = tempfile.mkdtemp(prefix="bof1r-stage-")
    package = pathlib.Path(folder) / "Breath of Fire Recomp"
    prep = package / "preparation"
    prepare_sources(prep, cache, platform)
    for name in ("CMakeLists.txt", "game.toml", "config.ini"):
        shutil.copy2(ROOT / name, package)
    # The self-updater (src/update_check.h) reads its own version
    # from this stamp; it is part of the checksummed listing below.
    (package / "VERSION").write_text(version + "\n", encoding="utf-8")
    shutil.copytree(ROOT / "src", package / "src")
    shutil.copytree(ROOT / "profiles", package / "profiles")
    (package / "scripts").mkdir()
    for name in ("prepare-region.py", "prepare-assets.py", "omni-catalog.py", "omni-update.py", "cache-codegen.py", "compile-guest.py"):
        shutil.copy2(ROOT / "scripts" / name, package / "scripts" / name)
    stage_open_bios(prep)
    # The setup text carries a {version} token in its header; stamp
    # the release being built so the README never goes stale.
    if bundled_ips is None and improved_ips is None:
        setup_text = ("Breath of Fire Recomp {version} - setup-only preview\n\n"
                      "This CI archive does not contain the required Improved 2.2 patch "
                      "and cannot build the game from a clean ROM. "
                      "For ROM-only installation, download a published stable release.\n")
    else:
        setup_text = (ROOT / "docs/player-setup.txt").read_text(encoding="utf-8")
    (package / "README.txt").write_text(setup_text.replace("{version}", version),
                                       encoding="utf-8")
    if improved_ips is not None:
        stage_private_rom_only(package, prep, improved_ips)
    if bundled_ips is not None:
        (prep / "improved-2.2.bofpatch").write_bytes(bundled_ips)
    if platform == "windows":
        for name in ("start_bof1r_recomp.ps1", "resources.rc"):
            shutil.copy2(ROOT / name, package)
        stage_tools(cache, prep)
        stage_python(prep, cache)
        run(cxx, "-std=c++20", "-O2", "-municode", "-mwindows", "-static",
            ROOT / "BOF1R.cpp", "-o", package / "BOF1R.exe", "-lcomdlg32", "-lgdi32", "-luser32", "-lshell32")
    else:
        shutil.copy2(ROOT / "scripts/setup-linux.sh", package / "scripts/setup-linux.sh")
        if platform == "macos":
            launcher = package / "BOF1R.command"
            launcher.write_text(
                '#!/bin/bash\n'
                'unset BASH_ENV\n'
                'launcher=$0\n'
                'while [[ -L "$launcher" ]]; do\n'
                '  target=$(readlink -- "$launcher") || exit 1\n'
                '  case "$target" in\n'
                '    /*) launcher=$target ;;\n'
                '    *) launcher="$(dirname -- "$launcher")/$target" ;;\n'
                '  esac\n'
                'done\n'
                'exec /bin/bash "$(dirname -- "$launcher")/scripts/setup-linux.sh" "$@"\n',
                encoding="utf-8",
            )
            launcher.chmod(0o755)
        else:
            run(cxx, "-std=c++20", "-O2", "-static", ROOT / "scripts/BOF1R-linux.cpp",
                "-o", package / "BOF1R.exe")
    listing = sorted(path for path in package.rglob("*") if path.is_file())
    (package / "SHA256SUMS.txt").write_text(
        "".join(f"{sha256(path)}  {path.relative_to(package).as_posix()}\n" for path in listing),
        encoding="utf-8",
    )
    suffix = "-private-rom-only" if improved_ips is not None else ""
    arch = "universal" if platform == "macos" else "x86_64"
    asset = out / f"BOF1R-{version}-{platform}-{arch}{suffix}.zip"
    with zipfile.ZipFile(asset, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.mkdir(f"{package.name}/game/")
        for path in sorted(package.rglob("*")):
            if path.is_file():
                # ZIP timestamps have no time zone. An extracted future timestamp
                # makes Ninja regenerate the build files repeatedly.
                entry = zipfile.ZipInfo.from_file(path, path.relative_to(folder))
                entry.date_time = (2000, 1, 1, 0, 0, 0)
                entry.compress_type = archive.compression
                with path.open("rb") as src, archive.open(entry, "w") as dst:
                    shutil.copyfileobj(src, dst)
    print(f"{sha256(asset)}  {asset.name}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("platform", choices=("windows", "linux", "macos"))
    parser.add_argument("--version", default="v0.1")
    parser.add_argument("--output", type=pathlib.Path, required=True)
    parser.add_argument("--cache", type=pathlib.Path, required=True)
    parser.add_argument("--source", type=pathlib.Path, default=ROOT)
    parser.add_argument("--cxx")
    patch_group = parser.add_mutually_exclusive_group()
    patch_group.add_argument("--bundle-improved-ips", type=pathlib.Path,
                             help="Verified Improved 2.2 IPS to bundle in the public player ZIP")
    patch_group.add_argument("--private-improved-ips", type=pathlib.Path,
                        help="Exact Improved 2.2 IPS for a private, ROM-only test package")
    args = parser.parse_args()
    ROOT = args.source.resolve()
    patch_path = args.bundle_improved_ips or args.private_improved_ips
    improved_ips = patch_path.read_bytes() if patch_path else None
    if improved_ips is not None and hashlib.sha256(improved_ips).hexdigest() != "12c1d3abb2fe33564dffce596ab95e62b2252223af7ec65e47ce1a7cfd3225b0":
        parser.error("The bundle requires the verified Breath of Fire Improved 2.2 IPS.")
    output, cache = args.output.resolve(), args.cache.resolve()
    output.mkdir(parents=True, exist_ok=True)
    cache.mkdir(parents=True, exist_ok=True)
    assemble(args.platform, args.version, output, cache, args.cxx or
             ("x86_64-w64-mingw32-g++" if args.platform == "windows" else "c++"),
             improved_ips if args.private_improved_ips else None,
             improved_ips if args.bundle_improved_ips else None)
