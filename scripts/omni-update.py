#!/usr/bin/env python3
"""Check the project's stable releases; verify and stage packages without altering player files."""
import argparse
import ctypes
from contextlib import contextmanager
import errno
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import platform
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request
import uuid
import zipfile

REPO = "Adeelshah001/bof1-Recomp"
API = f"https://api.github.com/repos/{REPO}/releases/latest"
GH = f"https://github.com/{REPO}/releases/download"
TAG = re.compile(r"v(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(?:\.(0|[1-9][0-9]*))?\Z")
SUM = re.compile(r"([0-9a-fA-F]{64}) [ *](.+)\Z")
MAX_ZIP = 1_250_000_000
ROOT_NAME = "Breath of Fire Recomp"
TITLE = "Breath of Fire Recomp Update"
IMPROVED_PATCH = "preparation/improved-2.2.bofpatch"
IMPROVED_SIZE = 155965
IMPROVED_SHA256 = "12c1d3abb2fe33564dffce596ab95e62b2252223af7ec65e47ce1a7cfd3225b0"


def version(tag):
    m = TAG.fullmatch(tag) if isinstance(tag, str) and len(tag) <= 24 else None
    return tuple(int(n or 0) for n in m.groups()) if m else None


def platform_asset():
    if sys.platform == "darwin":
        return "macos-universal", "BOF1R.command"
    if platform.machine().lower() in {"amd64", "x86_64"}:
        if os.name == "nt":
            return "windows-x86_64", "BOF1R.exe"
        if sys.platform.startswith("linux"):
            return "linux-x86_64", "BOF1R.exe"
    return None


def release_assets(release, current, target):
    tag = release.get("tag_name")
    new = version(tag)
    if not new or new <= current or release.get("draft") is not False or release.get("prerelease") is not False:
        return None
    asset = f"BOF1R-{tag}-{target}.zip"
    result = {}
    for item in release["assets"]:
        name = item.get("name")
        if name not in (asset, "SHA256SUMS.txt"):
            continue
        url = f"{GH}/{tag}/{name}"
        if item.get("browser_download_url") != url or name in result:
            raise ValueError("Unexpected or duplicate release asset")
        result[name] = url
    if len(result) != 2:
        return None
    return tag, asset, result[asset], result["SHA256SUMS.txt"]


def read_sums(payload, release=False):
    result = {}
    names = set()
    for line in payload.decode("utf-8", "strict").splitlines():
        match = SUM.fullmatch(line)
        if not match:
            raise ValueError("Malformed SHA256SUMS")
        digest, name = match.groups()
        if release:
            name = name.removeprefix("./")
        key = name.casefold()
        if key in names:
            raise ValueError("Duplicate checksum entry")
        result[name] = digest.lower()
        names.add(key)
    return result


def safe_path(value):
    parts = value.split("/")
    if any(not part or any(ord(c) < 32 or c in '\\:<>"|?*' for c in part) or part[-1] in ". " or part in (".", "..")
           or part.split(".", 1)[0].upper() in
           {"CON", "NUL", "PRN", "AUX", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}
           for part in parts):
        raise ValueError("Unsafe ZIP member")
    return tuple(parts)


def zip_member(item):
    if item.orig_filename != item.filename or item.flag_bits & 1:
        raise ValueError("Unsafe ZIP member")
    name = item.filename.removesuffix("/") if item.is_dir() else item.filename
    parts = safe_path(name)
    mode = stat.S_IFMT(item.external_attr >> 16)
    if parts[0] != ROOT_NAME or mode not in (0, stat.S_IFDIR if item.is_dir() else stat.S_IFREG):
        raise ValueError("Unexpected ZIP layout")
    return "/".join(parts[1:])


def stage_zip(source, dest, tag, launcher):
    """Verify package contents and write only into a new updater-owned folder."""
    with zipfile.ZipFile(source) as archive:
        entries, seen = {}, set()
        expanded = 0
        for item in archive.infolist():
            name = zip_member(item)
            key = name.casefold()
            if key in seen:
                raise ValueError("Duplicate ZIP member")
            seen.add(key)
            if PurePosixPath(name).suffix.lower() == ".bofpatch" and (name != IMPROVED_PATCH or item.is_dir()):
                raise ValueError("Unexpected bundled patch path")
            if item.is_dir():
                continue
            if not name:
                raise ValueError("Missing ZIP package directory")
            entries[name] = item
            expanded += item.file_size
        if len(entries) > 30_000 or expanded > 3 * MAX_ZIP:
            raise ValueError("Update archive is too large")
        required = {"VERSION", launcher, "SHA256SUMS.txt", "scripts/omni-update.py",
                    "scripts/prepare-region.py", "profiles/eu.toml", "profiles/jp.toml"}
        if not required <= entries.keys() or entries["SHA256SUMS.txt"].file_size > 4_000_000:
            raise ValueError("Not an Omni update package")
        manifest = read_sums(archive.read(entries["SHA256SUMS.txt"]))
        if set(manifest) != set(entries) - {"SHA256SUMS.txt"}:
            raise ValueError("Package manifest does not cover archive")
        if entries["VERSION"].file_size != len(tag) + 1 or archive.read(entries["VERSION"]) != (tag + "\n").encode():
            raise ValueError("Update version mismatch")
        if IMPROVED_PATCH in entries and (
                entries[IMPROVED_PATCH].file_size != IMPROVED_SIZE
                or manifest[IMPROVED_PATCH] != IMPROVED_SHA256
                or hashlib.sha256(archive.read(entries[IMPROVED_PATCH])).hexdigest() != IMPROVED_SHA256):
            raise ValueError("Unexpected bundled Improved 2.2 patch identity")
        for name, item in entries.items():
            part = PurePosixPath(name)
            if (part.suffix.lower() in {".gba", ".sav", ".ips", ".7z"} or part.parts[0].lower() in
                    {"game", "game-data", "localbuild", "mods", "saves", "logs", "cache"} or
                    name in {"preparation/private-rom-only", "gba_bios.bin"}):
                raise ValueError("Update includes non-package data")
            path = dest.joinpath(*part.parts)
            path.parent.mkdir(parents=True, exist_ok=True)
            digest = hashlib.sha256()
            with archive.open(item) as raw, path.open("xb") as out:
                while chunk := raw.read(1 << 20):
                    digest.update(chunk)
                    out.write(chunk)
            if name in manifest and digest.hexdigest() != manifest[name]:
                raise ValueError("Package file did not match its checksum")
            if name == launcher and os.name != "nt":
                path.chmod(0o755)


class GitHubRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, msg, headers, url):
        target = urllib.parse.urlsplit(url)
        if (target.scheme != "https" or target.username or target.password or target.port not in (None, 443)
                or target.hostname not in {"github.com", "api.github.com", "release-assets.githubusercontent.com",
                                            "objects.githubusercontent.com"}):
            raise ValueError("Update redirect left GitHub")
        return super().redirect_request(request, fp, code, msg, headers, url)


def download(url, limit, path=None, *, timeout=8):
    deadline = time.monotonic() + 180
    opener = urllib.request.build_opener(GitHubRedirect)
    request = urllib.request.Request(url, headers={"User-Agent": "BOF1R-Omni"})
    with opener.open(request, timeout=timeout) as response:
        if path is None:
            data = response.read(limit + 1)
            if len(data) > limit:
                raise ValueError("Update response too large")
            return data
        count = 0
        digest = hashlib.sha256()
        with path.open("xb") as output:
            while chunk := response.read(1 << 20):
                count += len(chunk)
                if count > limit or time.monotonic() > deadline:
                    raise ValueError("Update download exceeded limit")
                output.write(chunk)
                digest.update(chunk)
        return digest.hexdigest()


def dialog(message, ask=False):
    if os.environ.get("BOF1R_OMNI_HEADLESS") == "1":
        print(message)
        return False
    if os.name == "nt":
        return ctypes.windll.user32.MessageBoxW(None, message, TITLE, 0x24 if ask else 0x40) == 6
    if sys.platform == "darwin":
        command = ["osascript", "-e", "on run argv",
                   "-e", ('display alert "Breath of Fire Recomp Update" message (item 1 of argv) '
                          + ('buttons {"Later", "Download"} default button "Download" cancel button "Later"' if ask else "")),
                   "-e", "end run", "--", message]
    elif shutil.which("zenity") and (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
        command = ["zenity", "--question" if ask else "--info", "--title", TITLE, "--text", message]
    else:
        print(message)
        return False
    return subprocess.run(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0


def request_retry(journal):
    if journal.is_symlink():
        raise ValueError("Update retry journal is a symbolic link")
    with journal.open("ab") as output:
        output.write(uuid.uuid4().hex.encode("ascii") + b"\n")


def begin_attempt(marker, retry=None):
    if retry is not None and retry.is_file():
        token = None
        with retry.open("rb") as journal:
            for line in journal:
                if re.fullmatch(rb"[0-9a-f]{32}\n", line):
                    token = line[:-1].decode("ascii")
        if token:
            # A unique, exclusive marker works even if the filesystem rounds both times alike.
            marker = marker.with_name(f"{marker.name}-{token}")
    try:
        with marker.open("xb"):
            pass
    except FileExistsError:
        return False
    return True


def check(root, manual):
    if os.environ.get("BOF1R_NO_UPDATE_CHECK") == "1" or (not manual and os.environ.get("BOF1R_OMNI_HEADLESS") == "1"):
        return
    stamp = root / "VERSION"
    if not stamp.is_file():
        if manual:
            dialog("Updates are not offered for unstamped development builds.")
        return
    current_tag = stamp.read_text(encoding="utf-8").strip()
    current = version(current_tag)
    app = os.environ.get("BOF1R_OMNI_APP")
    if manual and app and (Path(app) / "VERSION").is_file() and current:
        running_tag = (Path(app) / "VERSION").read_text(encoding="utf-8").strip()
        if (running := version(running_tag)) and running > current:
            current_tag, current = running_tag, running
    if current is None or (root / "preparation/private-rom-only").exists():
        if manual:
            dialog("This preview won’t be replaced with a stable release.")
        return
    target = platform_asset()
    if not target:
        if manual:
            dialog("No automatic update package is available for this platform.")
        return
    # Store only updater-owned download/check data. Existing player files are never opened for writing.
    work = root / "LocalBuild/update/omni"
    last = work / "last-check"
    if not manual and last.exists() and time.time() - last.stat().st_mtime < 90:
        return
    if not manual:
        work.mkdir(parents=True, exist_ok=True)
        last.touch()
    try:
        latest = release_assets(json.loads(download(API, 1_000_000, timeout=8 if manual else 4)), current, target[0])
        if not latest:
            if manual:
                dialog("No newer stable Omni package was found for this platform.")
            return
        tag, asset, asset_url, sums_url = latest
        receipt = work / f"verified-{tag}-{target[0]}.json"
        if receipt.is_file():
            if manual and dialog(f"{tag} is already verified. Retry applying it the next time you launch?", ask=True):
                request_retry(receipt.with_suffix(".retry"))
            return
        if manual and not dialog(f"{tag} is available (installed: {current_tag}).\n\nDownload it for this platform? Manual packages: https://github.com/{REPO}/releases/tag/{tag}\n"
                      "Your current installation, ROMs, saves, and settings won’t be changed.", ask=True):
            return
        work.mkdir(parents=True, exist_ok=True)
        payload = read_sums(download(sums_url, 65_536), release=True)
        if asset not in payload:
            raise ValueError("No checksum for this package")
        digest = payload[asset]
        attempt = work / f"attempt-download-{tag}-{target[0]}-{digest}"
        if not begin_attempt(attempt) and not manual:
            return
        if os.name == "nt":
            print("##PHASE 5-20 Downloading verified update", flush=True)
        staged = Path(tempfile.mkdtemp(prefix=f"{tag}-", dir=work))
        source = staged / asset
        if download(asset_url, MAX_ZIP, source) != digest:
            raise ValueError("Update archive checksum did not match")
        package = staged / ROOT_NAME
        stage_zip(source, package, tag, target[1])
        with receipt.open("x", encoding="utf-8") as output:
            json.dump({"package": str(package), "archive": str(source), "sha256": payload[asset]}, output)
        if manual:
            dialog(f"{tag} has been verified and staged. It will be applied the next time you launch, "
                   "as long as the original ROM is available. The current game was not changed.")
    except (OSError, RuntimeError, ValueError, KeyError, TypeError, zipfile.BadZipFile) as error:
        print(f"Omni update: {error}", file=sys.stderr)
        if manual:
            dialog("The update service or package could not be verified. The installed game was not changed.")



@contextmanager
def activation_lock(path):
    with path.open("ab+") as lock:
        if os.name == "nt":
            import msvcrt
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def prepared_package(root, path, target, tag):
    work = root / "LocalBuild/update/omni"
    raw = json.loads(path.read_text(encoding="utf-8"))
    package, archive = (Path(raw[k]) for k in ("package", "archive"))
    if (package.name != ROOT_NAME or package.parent.parent.resolve() != work.resolve() or
            archive.parent != package.parent or archive.name != f"BOF1R-{tag}-{target}.zip" or
            not archive.is_file() or not package.is_dir() or package.is_symlink()):
        raise ValueError("Update receipt escaped staging")
    expected = raw["sha256"]
    if not isinstance(expected, str) or not re.fullmatch(r"[0-9a-f]{64}", expected):
        raise ValueError("Invalid update receipt checksum")
    return package, archive, expected


def prepare_activation(root, region, source_rom=None):
    """Build a verified update beside the existing game, retaining the same data directory."""
    if any(os.environ.get(key) == "1" for key in
           ("BOF1R_NO_UPDATE_CHECK", "BOF1R_OMNI_HEADLESS", "BOF1R_OMNI_BUILD_ONLY")):
        return None
    stamp = root / "VERSION"
    if not stamp.is_file() or (root / "preparation/private-rom-only").exists():
        return None
    current = version(stamp.read_text(encoding="utf-8").strip())
    target = platform_asset()
    if not current or not target:
        return None
    work = root / "LocalBuild/update/omni"
    suffix = ".exe" if os.name == "nt" else ""
    profile = root / "LocalBuild/profiles" / region
    if not (profile / f"BOF1R-game{suffix}").is_file():
        return None
    candidates = []
    for receipt in work.glob(f"verified-*-{target[0]}.json"):
        tag = receipt.name.removeprefix("verified-").removesuffix(f"-{target[0]}.json")
        if (new := version(tag)) and new > current:
            candidates.append((new, tag, receipt))
    if not candidates:
        return None
    def ready(tag):
        marker = profile / f"active-{tag}.json"
        if not marker.is_file():
            return None
        data = json.loads(marker.read_text(encoding="utf-8"))
        package, exe, config = (Path(data[key]) for key in ("app", "exe", "config"))
        if (package.parent.parent.resolve() != work.resolve() or package.name != ROOT_NAME
                or exe.parent != profile or not exe.name.startswith(f"BOF1R-game-{tag}-")
                or config.parent != profile or not config.name.startswith(f"game-{tag}-")
                or not exe.is_file() or not config.is_file()):
            return None
        return package, exe, config

    # If a newer build fails, keep a previous good activation or the unchanged base game.
    candidates.sort(reverse=True)
    fallback = None
    for _, tag, _ in candidates:
        if result := ready(tag):
            fallback = result
            break
    _, tag, receipt = candidates[0]
    if result := ready(tag):
        return result
    try:
        return activate(root, region, source_rom, profile, suffix, target, receipt, tag, ready) or fallback
    except (OSError, RuntimeError, ValueError, KeyError, subprocess.SubprocessError, zipfile.BadZipFile) as error:
        print(f"Omni update kept the previous release: {error}", file=sys.stderr)
        return fallback


def publish_activation_file(source, destination):
    try:
        os.link(source, destination)
    except OSError as error:
        # FAT/exFAT can reject hard links. Never use a clobbering rename here.
        if os.name == "nt":
            if getattr(error, "winerror", None) not in (1, 50):
                raise
            os.rename(source, destination)
            return
        if error.errno not in (errno.EPERM, errno.EOPNOTSUPP, errno.ENOSYS):
            raise
        libc = ctypes.CDLL(None, use_errno=True)
        src, dst = os.fsencode(source), os.fsencode(destination)
        if sys.platform == "linux" and hasattr(libc, "renameat2"):
            result = libc.renameat2(-100, src, -100, dst, 1)  # AT_FDCWD, RENAME_NOREPLACE
        elif sys.platform == "darwin" and hasattr(libc, "renamex_np"):
            result = libc.renamex_np(src, dst, 4)  # RENAME_EXCL
        else:
            raise
        if result != 0:
            code = ctypes.get_errno()
            raise OSError(code, os.strerror(code), source, None, destination)


def activate(root, region, source_rom, profile, suffix, target, receipt, tag, ready):
    work = root / "LocalBuild/update/omni"
    _, archive, expected = prepared_package(root, receipt, target[0], tag)
    if source_rom is None:
        source = profile / "source-rom.txt"
        if source.is_file():
            source_rom = Path(source.read_text(encoding="utf-8").rstrip("\r\n"))
    if source_rom is None or not source_rom.is_file():
        catalog = subprocess.run([sys.executable, str(root / "scripts/omni-catalog.py"), str(root), "--json"],
                                 text=True, capture_output=True, check=True, timeout=15)
        for line in catalog.stdout.splitlines():
            candidate = json.loads(line)
            if candidate["region"] == region:
                source_rom = Path(candidate["path"])
                break
    if source_rom is None or not source_rom.is_file():
        return None
    with activation_lock(work / "activate.lock"):
        if result := ready(tag):
            return result
        attempt = profile / f"attempt-activate-{tag}-{expected}"
        if not begin_attempt(attempt, receipt.with_suffix(".retry")):
            return None
        # Recheck the exact archive before executing any script from the download.
        with archive.open("rb") as raw:
            digest = hashlib.sha256()
            while chunk := raw.read(1 << 20):
                digest.update(chunk)
        if digest.hexdigest() != expected:
            raise ValueError("Staged archive checksum did not match")
        verified = Path(tempfile.mkdtemp(prefix=f"activate-{tag}-", dir=work)) / ROOT_NAME
        stage_zip(archive, verified, tag, target[1])
        env = {**os.environ, "BOF1R_NO_UPDATE_CHECK": "1", "BOF1R_OMNI_BUILD_ONLY": "1",
               "BOF1R_OMNI_INPUT_ROOT": str(root)}
        if os.name == "nt":
            shell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
            command = [str(shell), "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
                       "-File", str(verified / "start_bof1r_recomp.ps1"), "-OmniBuild",
                       "-Region", region, "-RomPath", str(source_rom)]
        else:
            command = ["bash", str(verified / "scripts/setup-linux.sh"), "--region", region, "--rom", str(source_rom)]
        log = verified.parent / "build.log"
        if os.name == "nt":
            print("##PHASE 25-90 Building verified update alongside the current install", flush=True)
        with log.open("xb") as output:
            subprocess.run(command, cwd=verified, env=env, stdout=output, stderr=subprocess.STDOUT,
                           check=True, timeout=900)
        new_profile = verified / "LocalBuild/profiles" / region
        game = new_profile / f"BOF1R-game{suffix}"
        if os.name == "nt":
            installed = profile / "SDL2.dll"
            new_dll = new_profile / "SDL2.dll"
            if not installed.is_file() or installed.read_bytes() != new_dll.read_bytes():
                raise ValueError("SDL2 changed; use the verified package side by side")
        current_config = (profile / "game.toml").read_text(encoding="utf-8")
        old_save = re.search(r'(?ms)^\[save\]\s*$\n(.*?)(?=^\[|\Z)', current_config)
        old_path = re.search(r'(?m)^path = (".*")$', old_save[1]) if old_save else None
        if not old_path:
            raise ValueError("Could not preserve the installed save path")
        save_path = (profile / Path(json.loads(old_path[1]))).resolve()
        lines = (new_profile / "game.toml").read_text(encoding="utf-8").splitlines()
        section = ""
        for i, line in enumerate(lines):
            if line.startswith("["):
                section = line.strip("[]")
            elif section in {"rom", "bios", "save"} and line.startswith("path = "):
                relative = Path(json.loads(line.removeprefix("path = ")))
                if section == "save":
                    resolved = save_path
                else:
                    resolved = new_profile / relative
                lines[i] = "path = " + json.dumps(resolved.as_posix(), ensure_ascii=False)
        # The existing game and its save/config/mod directories are never replaced. Publish
        # the activation receipt last; profiles with any interrupted staging are not selected.
        with (verified.parent / "active-profile-config").open("x", encoding="utf-8") as output:
            output.write("\n".join(lines) + "\n")
        token = verified.parent.name.rsplit("-", 1)[-1]
        binary = profile / f"BOF1R-game-{tag}-{token}{suffix}"
        config = profile / f"game-{tag}-{token}.toml"
        publish_activation_file(verified.parent / "active-profile-config", config)
        publish_activation_file(game, binary)
        with (verified.parent / "activation.json").open("x", encoding="utf-8") as output:
            json.dump({"app": str(verified), "exe": str(binary), "config": str(config)}, output)
        publish_activation_file(verified.parent / "activation.json", profile / f"active-{tag}.json")
        return verified, binary, config

if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("--manual", action="store_true")
    cli.add_argument("--activate", choices=("usa", "eu", "jp"))
    cli.add_argument("--rom", type=Path)
    cli.add_argument("--json", action="store_true")
    args = cli.parse_args()
    try:
        if args.activate:
            result = prepare_activation(args.root.resolve(), args.activate, args.rom)
            if result:
                paths = tuple(map(str, result))
                print(json.dumps(paths) if args.json else "\t".join(paths))
        else:
            check(args.root.resolve(), args.manual)
    except (OSError, RuntimeError, ValueError, KeyError, subprocess.SubprocessError, zipfile.BadZipFile) as error:
        print(f"Omni update: {error}", file=sys.stderr)
