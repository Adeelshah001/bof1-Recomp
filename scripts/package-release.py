#!/usr/bin/env python3
"""Assemble both platform ZIPs from pinned source and verified tools."""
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
    "live-widescreen-toggle", "bof1r-fixes", "bof1r-wide-perf",
)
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


def fetch_tools(cache):
    results = []
    for reference, digest in WIN_TOOLS:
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
    if platform == "linux":
        toml = cache / "tomlplusplus"
        git_cache(toml, "marzer/tomlplusplus", TOML)
        export(toml, TOML, prep / "tomlplusplus", "LICENSE", "toml.hpp")


def assemble(platform, version, out, cache, cxx):
    with tempfile.TemporaryDirectory(prefix="bof1r-", dir=out) as folder:
        package = pathlib.Path(folder) / "Breath of Fire Recomp"
        prep = package / "preparation"
        prepare_sources(prep, cache, platform)
        for name in ("CMakeLists.txt", "game.toml", "config.ini"):
            shutil.copy2(ROOT / name, package)
        # The self-updater (src/update_check.h) reads its own version
        # from this stamp; it is part of the checksummed listing below.
        (package / "VERSION").write_text(version + "\n", encoding="utf-8")
        shutil.copytree(ROOT / "src", package / "src")
        shutil.copy2(ROOT / "docs/player-setup.txt", package / "README.txt")
        if platform == "windows":
            for name in ("start_bof1r_recomp.ps1", "resources.rc"):
                shutil.copy2(ROOT / name, package)
            cli, sdl, compiler, cmake, ninja = fetch_tools(cache)
            for item in (cli, sdl, compiler):
                shutil.copy2(item, prep)
            with zipfile.ZipFile(cmake) as archive:
                archive.extractall(prep)
            (prep / cmake.stem).rename(prep / "cmake")
            with zipfile.ZipFile(ninja) as archive:
                archive.extract("ninja.exe", prep)
            shutil.copy2(ROOT / "docs/ninja-license.txt", prep / "ninja-license.txt")
            run(cxx, "-std=c++20", "-O2", "-municode", "-mwindows", "-static",
                ROOT / "BOF1R.cpp", "-o", package / "BOF1R.exe", "-lcomdlg32", "-lgdi32", "-luser32")
        else:
            (package / "scripts").mkdir()
            for name in ("setup-linux.sh", "prepare-assets.py"):
                shutil.copy2(ROOT / "scripts" / name, package / "scripts" / name)
            run(cxx, "-std=c++20", "-O2", "-static", ROOT / "scripts/BOF1R-linux.cpp",
                "-o", package / "BOF1R.exe")
        listing = sorted(path for path in package.rglob("*") if path.is_file())
        (package / "SHA256SUMS.txt").write_text(
            "".join(f"{sha256(path)}  {path.relative_to(package).as_posix()}\n" for path in listing),
            encoding="utf-8",
        )
        asset = out / f"BOF1R-{version}-{platform}-x86_64.zip"
        with zipfile.ZipFile(asset, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            for path in sorted(package.rglob("*")):
                if path.is_file():
                    archive.write(path, path.relative_to(folder))
        print(f"{sha256(asset)}  {asset.name}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("platform", choices=("windows", "linux"))
    parser.add_argument("--version", default="v0.1")
    parser.add_argument("--output", type=pathlib.Path, required=True)
    parser.add_argument("--cache", type=pathlib.Path, required=True)
    parser.add_argument("--source", type=pathlib.Path, default=ROOT)
    parser.add_argument("--cxx")
    args = parser.parse_args()
    ROOT = args.source.resolve()
    output, cache = args.output.resolve(), args.cache.resolve()
    output.mkdir(parents=True, exist_ok=True)
    cache.mkdir(parents=True, exist_ok=True)
    assemble(args.platform, args.version, output, cache, args.cxx or
             ("x86_64-w64-mingw32-g++" if args.platform == "windows" else "c++"))
