#!/usr/bin/env python3
"""Check the player ZIP layout, its manifest, and the Linux setup failure path."""
import hashlib
import os
import pathlib
import subprocess
import sys
import tempfile
import zipfile

root = "Breath of Fire Recomp/"
for supplied in sys.argv[1:]:
    asset = pathlib.Path(supplied)
    windows = "-windows-" in asset.name
    with zipfile.ZipFile(asset) as archive:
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
        boot = root + "BOF1R.exe"
        with archive.open(boot) as stream:
            assert stream.read(4).startswith(b"MZ" if windows else b"\x7fELF")
        assert [name for name in listing if name == boot] == [boot]

        if not windows:
            with tempfile.TemporaryDirectory() as temp:
                archive.extractall(temp)
                directory = pathlib.Path(temp) / root
                executable = directory / "BOF1R.exe"
                mode = archive.getinfo(boot).external_attr >> 16
                assert mode & 0o111
                executable.chmod(mode & 0o777)
                before = executable.read_bytes()
                for name in ("Breath of Fire (USA).gba", "Breath of Fire Improved 2.2.ips", "gba_bios.bin"):
                    (directory / name).write_bytes(b"Invalid fixture")
                environment = {key: value for key, value in os.environ.items()
                               if key not in {"DISPLAY", "WAYLAND_DISPLAY"}}
                failure = subprocess.run([executable], cwd=temp, env=environment, capture_output=True, text=True)
                assert failure.returncode != 0 and "setup.log" in failure.stderr, failure
                log = (directory / "LocalBuild/setup.log").read_text()
                assert "Unexpected SHA-1" in log
                assert executable.read_bytes() == before

                # Stand-ins exercise the launcher handoff without private game data.
                tools = pathlib.Path(temp) / "tools"
                tools.mkdir()
                for name, script in {
                    "python3": "exit 0\n",
                    "cmake": '''case "$1:$2" in
--build:*/recompiler)
    mkdir -p "$2"
    printf '#!/bin/sh\\nexit 0\\n' > "$2/gba_recompile"
    chmod +x "$2/gba_recompile"
    ;;
--build:*/build)
    stage="${2%/build}/bootstrap-staging/BOF1R.exe"
    printf '#!/bin/sh\\nprintf success > mock-game-started\\n' > "$stage"
    chmod +x "$stage"
    ;;
esac
''',
                }.items():
                    tool = tools / name
                    tool.write_text("#!/bin/sh\nset -eu\n" + script)
                    tool.chmod(0o755)
                environment["PATH"] = f"{tools}:{environment['PATH']}"
                subprocess.run([executable], cwd=temp, env=environment, check=True, capture_output=True)
                assert (directory / "mock-game-started").read_text() == "success"
                assert executable.read_bytes() != before
    print(f"{asset.name}: format, contents, and checksums verified")
