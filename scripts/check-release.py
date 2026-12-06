#!/usr/bin/env python3
"""Check player ZIP contents and exercise the current host’s Omni routes."""
import hashlib
import os
import pathlib
import runpy
import subprocess
import sys
import tempfile
import tomllib
import zipfile
from unittest.mock import MagicMock, Mock, patch

def check_preview_updates():
    updater_path = pathlib.Path(__file__).with_name("omni-update.py")
    check = runpy.run_path(str(updater_path))["check"]
    for tag, private in (("v0.0-omni-preview", False), ("v0.4.0", True)):
        stamp, marker = Mock(), Mock()
        stamp.is_file.return_value = True
        stamp.read_text.return_value = tag + "\n"
        marker.exists.return_value = private
        package = MagicMock()
        package.__truediv__.side_effect = {
            "VERSION": stamp, "preparation/private-rom-only": marker,
        }.__getitem__
        for manual in (False, True):
            dialog = Mock()
            blocked = Mock(side_effect=AssertionError("Preview contacted the updater"))
            with patch.dict(check.__globals__, dialog=dialog, download=blocked), patch.dict(os.environ, {}, clear=True):
                check(package, manual)
            assert dialog.called == manual
            blocked.assert_not_called()


root = "Breath of Fire Recomp/"
check_preview_updates()
require_bundle = "--require-bundled-improved" in sys.argv[1:]
for supplied in (arg for arg in sys.argv[1:] if arg != "--require-bundled-improved"):
    asset = pathlib.Path(supplied)
    windows = "-windows-" in asset.name
    with zipfile.ZipFile(asset) as archive:
        macos = "-macos-" in asset.name
        listing = set(archive.namelist())
        manifest_path = root + "SHA256SUMS.txt"
        manifest = dict(
            tuple(reversed(line.split("  ", 1)))
            for line in archive.read(manifest_path).decode().splitlines()
        )
        game_folder = root + "game/"
        if game_folder in listing:
            assert archive.getinfo(game_folder).is_dir()
        assert listing - {game_folder} == {root + name for name in manifest} | {manifest_path}
        private_rom_only = "-private-rom-only" in asset.name
        if not private_rom_only and "preparation/improved-2.2.bofpatch" not in manifest:
            instructions = archive.read(root + "README.txt")
            assert b"setup-only preview" in instructions and b"cannot build the game" in instructions
        if require_bundle:
            bundled_patch = "preparation/improved-2.2.bofpatch"
            assert not private_rom_only and "preparation/private-rom-only" not in manifest
            assert manifest.get(bundled_patch) == "12c1d3abb2fe33564dffce596ab95e62b2252223af7ec65e47ce1a7cfd3225b0"
            instructions = archive.read(root + "README.txt")
            assert b"ThegreatBen" in instructions
            setup = "start_bof1r_recomp.ps1" if windows else "scripts/setup-linux.sh"
            launcher_code = archive.read(root + setup)
            assert b"improved-2.2.bofpatch" in launcher_code
            assert b"Select the Improved patch" not in launcher_code
        for name, digest in manifest.items():
            path = pathlib.PurePosixPath(name)
            assert not path.is_absolute() and ".." not in path.parts
            # The private ROM-only package deliberately bundles the
            # Improved patch inside preparation/; it is the one .ips
            # a manifest may ever list.
            bundled_patch = private_rom_only and name == "preparation/Breath of Fire Improved 2.2.ips"
            assert path.suffix.lower() not in {".gba", ".sav", ".7z", ".ips"} or bundled_patch
            assert path.name != "gba_bios.bin" and "game-data" not in path.parts
            with archive.open(root + name) as stream:
                assert hashlib.file_digest(stream, "sha256").hexdigest() == digest, name
        runtime = archive.read(root + "preparation/gbarecomp/src/runtime/runtime.cpp")
        for region, index in (("eu", 1), ("jp", 2)):
            identity = tomllib.loads(archive.read(root + f"profiles/{region}.toml").decode())["identity"]["sha1"]
            assert f'rom_sha1 == "{identity}" ? {index} :'.encode() in runtime, region
        boot = root + ("BOF1R.command" if macos else "BOF1R.exe")
        with archive.open(boot) as stream:
            magic = b"MZ" if windows else b"#!" if macos else b"\x7fELF"
            assert stream.read(4).startswith(magic)
        required = {
            "scripts/prepare-region.py", "scripts/prepare-assets.py", "scripts/omni-catalog.py", "scripts/omni-update.py",
            "scripts/cache-codegen.py",
            "profiles/eu.toml", "profiles/jp.toml", "preparation/open-gba-bios.bin",
            "preparation/open_bios.reference.toml",
        }
        assert manifest["preparation/tomlplusplus/toml.hpp"] == "6b5172ad4dd6519aec67b919181fa7a38a2234131e5b2afa232dfe444819783e"
        if windows:
            required.update(("preparation/python/python.exe", "resources.rc", "icon.ico", "preparation/bof1r-icon.o"))
        else:
            required.add("scripts/setup-linux.sh")
            assert archive.getinfo(boot).external_attr >> 16 & 0o111
        assert required <= manifest.keys(), required - manifest.keys()

        if macos:
            # This tests the packaged shell wrapper independently of the Mac build toolchain.
            fixture = pathlib.Path(tempfile.mkdtemp(prefix="bof1r-mac-launcher-"))
            executable = pathlib.Path(archive.extract(boot, fixture))
            executable.chmod(0o755)
            scripts = executable.parent / "scripts"
            scripts.mkdir()
            (scripts / "setup-linux.sh").write_text('printf "%s" "$1"\n', encoding="utf-8")
            desktop = fixture / "fixture desktop"
            desktop.mkdir()
            shortcut = desktop / "BOF1R.command"
            shortcut.symlink_to(pathlib.Path("..") / executable.relative_to(fixture))
            started = subprocess.run([shortcut, "forwarded argument"], cwd=desktop,
                                     capture_output=True, text=True, timeout=10)
            assert started.returncode == 0 and started.stdout == "forwarded argument", started

        matching_host = (not windows and not macos and sys.platform.startswith("linux") or
                         macos and sys.platform == "darwin")
        if matching_host:
            with tempfile.TemporaryDirectory() as temp:
                for name in [boot, root + "VERSION"] + [root + name for name in required if name.startswith("scripts/")]:
                    archive.extract(name, temp)
                executable = pathlib.Path(temp) / boot
                executable.chmod(0o755)
                before = executable.read_bytes()
                directory = executable.parent
                invalid = directory / "not a ROM.gba"
                invalid.write_bytes(b"Invalid fixture")
                environment = {**os.environ, "BOF1R_OMNI_HEADLESS": "1", "BOF1R_NO_UPDATE_CHECK": "1"}

                def run(*args):
                    return subprocess.run([executable, *args], cwd=temp, env=environment,
                                          capture_output=True, text=True, timeout=20)

                unknown = run("--regoin=eu")
                assert unknown.returncode == 2 and "Unknown launcher option" in unknown.stderr, unknown
                missing = run("--rom=")
                assert missing.returncode == 2 and "Missing value" in missing.stderr, missing
                failed = run("--rom=" + str(invalid))
                assert failed.returncode == 1 and "Not a verified clean" in failed.stderr, failed
                assert not (directory / "LocalBuild").exists(), "Invalid ROM started a build"

                # A marker in the extracted fixture proves the launcher
                # invoked the actual helper, not just returned success.
                probe = directory / "scripts/omni-update.py"
                with probe.open("a", encoding="utf-8") as stream:
                    stream.write("\nif '--manual' in sys.argv: print('OMNI_MANUAL_FIXTURE')\n")
                checked = run("--check-update")
                assert checked.returncode == 0 and "OMNI_MANUAL_FIXTURE" in checked.stdout, checked
                assert not (directory / "LocalBuild").exists(), "Checking for updates built profiles"

                for region in ("usa", "eu", "jp"):
                    profile = directory / "LocalBuild/profiles" / region
                    profile.mkdir(parents=True)
                    (profile / "game.toml").touch()
                    child = profile / "BOF1R-game"
                    child.write_text(
                        '#!/bin/sh\n'
                        'printf "%s:%s:%s" "$BOF1R_OMNI_REGION" "$BOF1R_OMNI_LANGUAGE" "$BOF1R_OMNI_LAUNCHER"\n',
                        encoding="utf-8",
                    )
                    with child.open("a") as script:
                        script.write('for arg do printf "[%s]" "$arg"; done\n')
                    child.chmod(0o755)

                for flags, result in (
                    (("--language", "en"), "usa:en"),
                    (("--region", "eu", "--language", "en"), "eu:en"),
                    (("--region=eu", "--language=fr"), "eu:fr"),
                    (("--language", "de"), "eu:de"),
                    (("--language", "ja"), "jp:ja"),
                ):
                    selected = run(*flags)
                    assert selected.returncode == 0 and selected.stdout == f"{result}:{executable}", selected
                passed = run("--region=eu", "--", "--frames", "two words")
                assert passed.stdout == f"eu::{executable}[--frames][two words]", passed
                invalid_locale = run("--region", "jp", "--language", "fr")
                assert invalid_locale.returncode != 0 and "does not contain that language" in invalid_locale.stderr
                assert executable.read_bytes() == before, "Omni replaced its launcher"
    print(f"{asset.name}: format, contents, and checksums verified")
