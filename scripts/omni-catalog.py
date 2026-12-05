#!/usr/bin/env python3
"""List verified inputs and manage the last verified ready profile."""
import json
import os
import pathlib
import subprocess
import sys
import tempfile

root = pathlib.Path(sys.argv[1])
regions = ("usa", "eu", "jp")
preference = root / "LocalBuild/last-game.json"


def identify(path):
    if not path.is_file() or any(char in str(path) for char in "\r\n\t"):
        return None
    result = subprocess.run([sys.executable, str(root / "scripts/prepare-region.py"), "identify", str(path)],
                            capture_output=True, text=True)
    region = result.stdout.strip()
    return region if result.returncode == 0 and region in regions else None


def ready(region):
    if region not in regions:
        return False
    profile = root / "LocalBuild/profiles" / region
    exe = profile / ("BOF1R-game.exe" if os.name == "nt" else "BOF1R-game")
    return exe.is_file() and os.access(exe, os.X_OK) and (profile / "game.toml").is_file()


def remembered():
    if preference.is_symlink():
        return "stale"
    try:
        size = preference.stat().st_size
    except FileNotFoundError:
        return ""
    except OSError:
        return "stale"
    try:
        if preference.parent.is_symlink() or size > 32768:
            return "stale"
        data = json.loads(preference.read_text(encoding="utf-8"))
        region, source = data["region"], pathlib.Path(data["source"])
        if ready(region) and source.is_absolute() and identify(source) == region:
            return region
    except (KeyError, OSError, TypeError, ValueError):
        pass
    return "stale"


def remember(region, source):
    if not ready(region) or preference.is_symlink() or preference.parent.is_symlink():
        return
    if not source:
        source = (root / "LocalBuild/profiles" / region / "source-rom.txt").read_text(encoding="utf-8").rstrip("\r\n")
    source = pathlib.Path(source)
    if not source.is_absolute() or identify(source) != region:
        return
    value = json.dumps({"region": region, "source": str(source)}) + "\n"
    if (preference.is_file() and preference.stat().st_size == len(value)
            and preference.read_bytes() == value.encode("utf-8")):
        return
    pending = None
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", newline="\n", dir=preference.parent,
                                         prefix=".last-game-", delete=False) as output:
            pending = pathlib.Path(output.name)
            output.write(value)
        os.replace(pending, preference)
    finally:
        if pending is not None:
            pending.unlink(missing_ok=True)


mode = sys.argv[2:]
if mode and mode[0] in ("--remembered", "--remember"):
    try:
        if mode == ["--remembered"]:
            print(remembered())
        elif mode[0] == "--remember" and len(mode) in (2, 3):
            remember(mode[1], mode[2] if len(mode) == 3 else "")
    except (KeyError, OSError, TypeError, ValueError):
        pass  # Preferences are optional. A bad receipt cannot block play.
    sys.exit(0)


game = root / "game"
candidates = [root / "Breath of Fire (USA).gba", root / "Breath of Fire (USA).zip"]
if game.is_dir() and not game.is_symlink():
    candidates += sorted(game.iterdir())
for path in candidates:
    if not path.is_file() or path.is_symlink() or path.suffix.lower() not in (".gba", ".zip", ".bin"):
        continue
    if region := identify(path):
        if "--json" in sys.argv[2:]:
            print(json.dumps({"region": region, "path": str(path)}))
        else:
            print(f"{region}\t{path}")
