#!/usr/bin/env python3
"""Exercise the production Windows PowerShell launcher with a synthetic update."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import tomllib
import zipfile

REPO = Path(__file__).resolve().parent.parent
SHELL = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
TARGET = "windows-x86_64"
BUILD_STUB = """param([switch]$OmniBuild, [string]$Region, [string]$RomPath)
$ErrorActionPreference = 'Stop'
if (-not $OmniBuild -or $env:BOF1R_OMNI_BUILD_ONLY -ne '1' -or
    -not (Test-Path -LiteralPath $RomPath -PathType Leaf)) { exit 3 }
$p = Join-Path $PSScriptRoot "LocalBuild/profiles/$Region"
New-Item -ItemType Directory -Path $p -Force | Out-Null
Copy-Item -LiteralPath $env:BOF1R_FIXTURE_UPDATED -Destination (Join-Path $p 'BOF1R-game.exe')
[IO.File]::WriteAllText((Join-Path $p 'SDL2.dll'), 'same SDL')
[IO.File]::WriteAllLines((Join-Path $p 'game.toml'), @('[save]', 'path = "Saves/unused.sav"'))
"""
RUN_LAUNCHER = r"""param([string]$Launcher, [string]$Result)
$ErrorActionPreference = 'Stop'
if ($PSVersionTable.PSVersion.Major -ne 5 -or $PSVersionTable.PSVersion.Minor -ne 1) {
    throw 'This fixture must run on the same Windows PowerShell 5.1 as BOF1R.exe.'
}
# Record the wrapper selection and independently observe the process that actually starts.
function Start-Process {
    param([string]$FilePath, [string]$WorkingDirectory)
    if (Test-Path -LiteralPath $Result) { throw 'Game was launched twice.' }
    $env:BOF1R_FIXTURE_OBSERVATION = "$Result.observed"
    $child = Microsoft.PowerShell.Management\Start-Process -FilePath $FilePath -WorkingDirectory $WorkingDirectory -PassThru -Wait
    if ($child.ExitCode -ne 0) { throw "Activation probe exited $($child.ExitCode)" }
    $selected = @{
        exe=$FilePath; cwd=$WorkingDirectory; root=$env:BOF1R_OMNI_ROOT
        app=$env:BOF1R_OMNI_APP; config=$env:BOF1R_OMNI_GAME_CONFIG
        region=$env:BOF1R_OMNI_REGION; language=$env:BOF1R_OMNI_LANGUAGE
    }
    [IO.File]::WriteAllText($Result, ($selected | ConvertTo-Json -Compress))
}
& $Launcher -OmniLaunch -Region usa -Language en
"""


def fixture(root, launcher, runner, *, failed=False, legacy=False, installed="v0.4.6", target="v0.4.7"):
    profile = root / "LocalBuild/profiles/usa"
    work = root / "LocalBuild/update/omni"
    stage = work / "download"
    package = stage / "Breath of Fire Recomp"
    original = {
        "BOF1R-game.exe": (runner.parent / "original.exe").read_bytes(), "SDL2.dll": b"same SDL",
        "game.toml": b'[save]\npath = "Saves/existing adventure.sav"\n',
        "Saves/existing adventure.sav": b"existing adventure", "config.ini": b"old settings",
    }
    for name, data in original.items():
        p = profile / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
    (root / "VERSION").write_text(installed + "\n", encoding="ascii")
    scripts = root / "scripts"
    scripts.mkdir()
    shutil.copyfile(REPO / "scripts/omni-update.py", scripts / "omni-update.py")
    (scripts / "omni-catalog.py").touch()  # The installed USA profile is already selectable.
    installed_launcher = root / "start_bof1r_recomp.ps1"
    shutil.copyfile(launcher, installed_launcher)
    rom = root / "Synthetic source.gba"
    rom.write_bytes(b"not a real ROM")
    (profile / "source-rom.txt").write_text(str(rom), encoding="utf-8")
    package.mkdir(parents=True)
    archive = stage / f"BOF1R-{target}-{TARGET}.zip"
    files = {"VERSION": (target + "\n").encode("ascii"), "BOF1R.exe": b"", "scripts/omni-update.py": b"",
             "scripts/prepare-region.py": b"", "profiles/eu.toml": b"", "profiles/jp.toml": b"",
             "start_bof1r_recomp.ps1": (("exit 9\n" if failed else BUILD_STUB).encode("ascii"))}
    manifest = "".join(f"{hashlib.sha256(data).hexdigest()}  {name}\n" for name, data in files.items())
    with zipfile.ZipFile(archive, "w") as z:
        for name, data in {**files, "SHA256SUMS.txt": manifest.encode("ascii")}.items():
            z.writestr(f"Breath of Fire Recomp/{name}", data)
    (work / f"verified-{target}-{TARGET}.json").write_text(json.dumps({
        "package": str(package), "archive": str(archive), "sha256": hashlib.sha256(archive.read_bytes()).hexdigest(),
    }), encoding="utf-8")
    env = {k: v for k, v in os.environ.items() if k not in (
        "BOF1R_NO_UPDATE_CHECK", "BOF1R_OMNI_HEADLESS", "BOF1R_OMNI_BUILD_ONLY",
    )}
    env["BOF1R_FIXTURE_UPDATED"] = str(runner.parent / "updated.exe")
    for run in range(2):
        (work / "last-check").touch()  # No network; only local activation is under test.
        result = root / f"launch-{run}.json"
        finished = subprocess.run([str(SHELL), "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
                                   "-File", str(runner), str(installed_launcher), str(result)],
                                  env=env, capture_output=True, text=True, timeout=60)
        assert not finished.returncode, (finished.stdout, finished.stderr)
        picked = json.loads(result.read_text(encoding="utf-8"))
        assert (Path(picked["root"]), Path(picked["cwd"]), picked["region"], picked["language"]) == (
            root, profile, "usa", "en")
        ready = profile / f"active-{target}.json"
        if failed:
            assert not ready.exists()
        else:
            activation = json.loads(ready.read_text(encoding="utf-8"))
            cfg = tomllib.loads(Path(activation["config"]).read_text(encoding="utf-8"))
            assert Path(cfg["save"]["path"]) == profile / "Saves/existing adventure.sav"
        if failed or legacy:
            assert (Path(picked["exe"]), Path(picked["app"]), picked["config"]) == (
                profile / "BOF1R-game.exe", root, None), picked
            if legacy:
                assert "The update was not activated; using previous game." in finished.stdout
        else:
            assert {k: Path(picked[k]) for k in ("app", "exe", "config")} == {
                k: Path(v) for k, v in activation.items()}
            assert (Path(picked["app"]) / "VERSION").read_bytes() == (target + "\n").encode("ascii")
            assert "The update was not activated" not in finished.stdout
        observed_path, observed_binary, observed_version = Path(str(result) + ".observed").read_text(encoding="utf-8-sig").splitlines()
        expected_binary = "original" if failed or legacy else "updated"
        expected_version = installed if failed or legacy else target
        assert Path(observed_path) == Path(picked["exe"])
        assert (observed_binary, observed_version) == (expected_binary, expected_version)
        assert Path(observed_path).read_bytes() == (runner.parent / (expected_binary + ".exe")).read_bytes()
        # Native writer emits progress only for the first build attempt.
        assert ("##PHASE 25-90 Building verified update" in finished.stdout) == (run == 0), finished.stdout
        assert len(list(work.glob(f"activate-{target}-*"))) == 1, "Cached launch rebuilt the update"
        assert all((profile / name).read_bytes() == data for name, data in original.items())
    print(f"Windows PowerShell 5.1: {root.name} first/cached launch and original save verified.")


workspace = Path(tempfile.mkdtemp(dir=os.environ.get("RUNNER_TEMP"), prefix="BOF1R handoff "))
# The probe runs in its own process and reads the activated package's VERSION.
compiler = Path(os.environ["SystemRoot"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
source = workspace / "probe.cs"
source.write_text(r"""
using System;
using System.Diagnostics;
using System.IO;
class Probe {
    static void Main() {
#if UPDATED
        const string identity = "updated";
#else
        const string identity = "original";
#endif
        string app = Environment.GetEnvironmentVariable("BOF1R_OMNI_APP");
        string result = Environment.GetEnvironmentVariable("BOF1R_FIXTURE_OBSERVATION");
        File.WriteAllLines(result, new string[] { Process.GetCurrentProcess().MainModule.FileName,
            identity, File.ReadAllText(Path.Combine(app, "VERSION")).Trim() });
    }
}
""", encoding="ascii")
for binary in ("original", "updated"):
    subprocess.run([str(compiler), "/nologo", "/define:" + binary.upper(),
                    "/out:" + str(workspace / (binary + ".exe")), str(source)], check=True)
runner = workspace / "probe.ps1"
runner.write_text(RUN_LAUNCHER, encoding="ascii")
launcher = REPO / "start_bof1r_recomp.ps1"
if len(sys.argv) > 1:
    historical = Path(sys.argv[1]).resolve()
    fixture(workspace / "historical launcher", historical, runner, legacy=True)
    # Verify the optional in-place recovery on an existing v0.4.6 install, not only new releases.
    first, stop = b"                if ($updated) {\n", b"        $env:BOF1R_OMNI_LAUNCHER"
    old = historical.read_bytes()
    current = launcher.read_bytes().replace(b"\r\n", b"\n")
    assert all(s.count(key) == 1 for s in (old, current) for key in (first, stop))
    compatibility = workspace / "v0.4.6-compatible.ps1"
    compatibility.write_bytes(old[:old.index(first)] + current[current.index(first):current.index(stop)] + old[old.index(stop):])
    fixture(workspace / "existing install handoff", compatibility, runner)
    print("Compatibility script SHA-256:", hashlib.sha256(compatibility.read_bytes()).hexdigest())
fixture(workspace / "verified update café", launcher, runner)
fixture(workspace / "failed update", launcher, runner, failed=True)

# Versioned transition cases use the same synthetic executable-selection probe.
fixture(workspace / "v047 repaired café", launcher, runner, installed="v0.4.7", target="v0.4.8")
fixture(workspace / "next candidate café", launcher, runner, installed="v0.4.8", target="v0.4.9")

if len(sys.argv) == 4:
    released_47, released_48 = map(Path, sys.argv[2:])
    fixture(workspace / "unrepaired v047", released_47, runner, legacy=True, installed="v0.4.7", target="v0.4.8")
    fixture(workspace / "released hotfix", released_48, runner, installed="v0.4.7", target="v0.4.8")
    fixture(workspace / "released v048", released_48, runner, installed="v0.4.8", target="v0.4.9")
