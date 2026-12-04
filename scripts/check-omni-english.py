#!/usr/bin/env python3
"""Exercise English ROM selection without a copyrighted ROM or GUI session."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile


# Keep the isolated fixture available for diagnosing failures.
root = Path(tempfile.mkdtemp(prefix="bof1r-english-fixture-"))
scripts = root / "scripts"
scripts.mkdir()
setup = scripts / "setup-linux.sh"
shutil.copyfile(Path(__file__).with_name("setup-linux.sh"), setup)
(scripts / "omni-catalog.py").write_text(
    'print("jp\\t/path/to/synthetic-JP.gba")\n', encoding="utf-8"
)
(scripts / "prepare-region.py").write_text(
    "import sys\nprint(sys.argv[-1].rsplit('/', 1)[-1].split('.')[0])\n", encoding="utf-8"
)
tools = root / "bin"
tools.mkdir()
zenity = tools / "zenity"
zenity.write_text(
    '#!/bin/sh\ncase "$1" in --file-selection) printf "%s\\n" "$FIXTURE_ROM";; *) printf "%s\\n" "$*" >&2;; esac\n',
    encoding="utf-8",
)
zenity.chmod(0o755)
for tool in ("cmake", "ninja", "c++"):
    path = tools / tool
    path.write_text('#!/bin/sh\nexit 99\n', encoding="utf-8")
    path.chmod(0o755)
env = {**os.environ, "PATH": f"{tools}:{os.environ['PATH']}", "DISPLAY": ":fixture"}
env.pop("BOF1R_OMNI_HEADLESS", None)
env.pop("BOF1R_OMNI_BUILD_ONLY", None)

def run(picked, *flags):
    result = subprocess.run(
        ["bash", str(setup), "--language", "en", *flags],
        env={**env, "FIXTURE_ROM": f"/path/to/{picked}.gba"}, capture_output=True, text=True, timeout=10,
    )
    assert result.returncode == 1, result
    return result.stderr

# The empty package guard is reached only after accepting the picked ROM and language.
for code in ("usa", "eu"):
    assert "Extract the complete release ZIP" in run(code), code
assert "does not contain that language" in run("jp")
assert "Selected ROM is usa, not eu" in run("usa", "--region", "eu")
print("English imports accept USA/EU from the picker even when only Japan is catalogued.")
