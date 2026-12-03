#!/usr/bin/env python3
"""List verified inputs without modifying them."""
import json
import pathlib
import subprocess
import sys

root = pathlib.Path(sys.argv[1])
game = root / "game"
candidates = [root / "Breath of Fire (USA).gba", root / "Breath of Fire (USA).zip"]
if game.is_dir() and not game.is_symlink():
    candidates += sorted(game.iterdir())
for path in candidates:
    if not path.is_file() or path.is_symlink() or path.suffix.lower() not in (".gba", ".zip", ".bin"):
        continue
    if any(char in str(path) for char in "\r\n\t"):
        continue
    result = subprocess.run([sys.executable, str(root / "scripts/prepare-region.py"), "identify", str(path)],
                            capture_output=True, text=True)
    region = result.stdout.strip()
    if result.returncode == 0 and region in ("usa", "eu", "jp"):
        if "--json" in sys.argv[2:]:
            print(json.dumps({"region": region, "path": str(path)}))
        else:
            print(f"{region}\t{path}")
