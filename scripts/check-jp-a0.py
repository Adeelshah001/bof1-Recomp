#!/usr/bin/env python3
"""Exercise the shipped Japanese palette guards without a ROM or BIOS."""
import argparse
import os
import pathlib
import subprocess
import zipfile

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("archive", type=pathlib.Path)
parser.add_argument("work", type=pathlib.Path)
args = parser.parse_args()
prefix = "Breath of Fire Recomp/preparation/gbarecomp/"
with zipfile.ZipFile(args.archive) as archive:
    for name in archive.namelist():
        if name.startswith(prefix):
            archive.extract(name, args.work)
engine = args.work / prefix
project = pathlib.Path(__file__).resolve().parents[1]
executable = args.work / "jp-a0-scope-check"
subprocess.run([os.environ.get("CXX", "c++"), "-std=c++20",
                *("-I" + str(engine / "src" / component) for component in ("runtime", "armv4t", "gba")),
                str(project / "tests/fixtures/jp-a0-scope.cpp"), "-o", str(executable)], check=True)
subprocess.run([executable], check=True)
print("Verified Japanese battle, field, and secondary-map palette guards on both BIOS paths, including fallback and bounds.")
