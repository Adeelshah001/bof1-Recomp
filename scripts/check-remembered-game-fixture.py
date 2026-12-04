#!/usr/bin/env python3
"""#7.3: exercise the actual POSIX launcher and remembered-profile catalog."""
from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent.parent
REGIONS = ("usa", "eu", "jp")
SOURCE = ROOT / "scripts/setup-linux.sh"


def fixture(root):
    def text(relative, value, executable=False):
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(value, encoding="utf-8")
        if executable:
            path.chmod(0o755)
        return path

    for region in REGIONS:
        text(f"LocalBuild/profiles/{region}/BOF1R-game",
             '#!/bin/sh\nprintf "%s/%s\\n" "$BOF1R_OMNI_REGION" "$BOF1R_OMNI_LANGUAGE"\n', True)
        text(f"LocalBuild/profiles/{region}/game.toml", f"synthetic {region} config\n")
        text(f"Saves/{region}.sav", f"synthetic {region} save\n")

    scripts = root / "scripts"
    scripts.mkdir()
    shutil.copyfile(SOURCE, scripts / SOURCE.name)
    shutil.copyfile(ROOT / "scripts/omni-catalog.py", scripts / "omni-catalog.py")
    text("scripts/prepare-region.py", "import pathlib, sys\n"
         "p=pathlib.Path(sys.argv[-1]); data = p.read_text().strip() if p.is_file() else ''\n"
         "print(data) if data in ('usa', 'eu', 'jp') else sys.exit(1)\n")
    for region in REGIONS:
        rom = text(f"game/{region}.gba", region)
        text(f"LocalBuild/profiles/{region}/source-rom.txt", str(rom) + "\n")
    text("scripts/omni-update.py", "import json, sys\n"
         "from pathlib import Path\n"
         "with (Path(sys.argv[1]) / 'updates.jsonl').open('a') as f:\n"
         "    print(json.dumps(sys.argv[2:]), file=f)\n")
    text("bin/uname", '#!/bin/sh\nprintf "%s\\n" "$FIXTURE_OS"\n', True)
    text("bin/zenity", '#!/bin/sh\n[ "$1" = --list ] || { printf "%s\\n" "$*" >&2; exit 1; }\n'
         'printf "zenity\\n" >>"$CHOOSER_LOG"; [ "$FIXTURE_CHOICE" != cancel ] || exit 1\nprintf "%s\\n" "$FIXTURE_CHOICE"\n', True)
    text("bin/osascript", '#!/bin/sh\ncase "$*" in *"choose from list"*) '
         'printf "osascript\\n" >>"$CHOOSER_LOG"; [ "$FIXTURE_CHOICE" != cancel ] || exit 1; printf "%s: fixture\\n" "$FIXTURE_CHOICE";; '
         '*) printf "%s\\n" "$*" >&2; exit 1;; esac\n', True)
    for name in ("cmake", "ninja", "c++"):
        text(f"bin/{name}", '#!/bin/sh\nprintf "unexpected tool\\n" >>"$BUILD_LOG"\nexit 99\n', True)
    python = shutil.which("python3")
    assert python
    (root / "bin/python3").symlink_to(python)

    env = {**os.environ, "PATH": f'{root / "bin"}:{os.environ["PATH"]}', "DISPLAY": ":fixture",
           "CHOOSER_LOG": str(root / "chooser.log"), "BUILD_LOG": str(root / "build.log"),
           "FIXTURE_CHOICE": "1"}
    for key in ("BOF1R_OMNI_HEADLESS", "BOF1R_OMNI_BUILD_ONLY", "BOF1R_OMNI_LANGUAGE"):
        env.pop(key, None)
    return env


def invoke(root, env, system, *args, extra_env=None):
    return subprocess.run(
        ["bash", str(root / "scripts/setup-linux.sh"), *args], capture_output=True, check=True,
        text=True, timeout=10, env={**env, "FIXTURE_OS": system, **(extra_env or {})},
    ).stdout.strip()


def hashes(root):
    paths = (*root.glob("Saves/*.sav"), *root.glob("LocalBuild/profiles/*/BOF1R-game"),
             *root.glob("LocalBuild/profiles/*/game.toml"), *root.glob("game/*.gba"))
    return {str(path.relative_to(root)): hashlib.sha256(path.read_bytes()).hexdigest() for path in paths}


def check_tty_modes():
    root = Path(tempfile.mkdtemp(prefix="bof1r-remembered-tty-"))
    env = {**fixture(root), "FIXTURE_OS": "Linux", "DISPLAY": "", "WAYLAND_DISPLAY": ""}
    for region in ("eu", "jp"):
        (root / f"LocalBuild/profiles/{region}").rename(root / f"offline-{region}")
        (root / f"game/{region}.gba").rename(root / f"{region}.gba")
    before = hashes(root)

    def run(extra=None, answer=b""):
        master, slave = os.openpty()
        try:
            if answer:
                os.write(master, answer)
            return subprocess.run(["bash", str(root / "scripts/setup-linux.sh")], stdin=slave,
                                  env={**env, **(extra or {})}, timeout=10, capture_output=True,
                                  text=True, check=True)
        finally:
            os.close(slave)
            os.close(master)

    receipt = root / "LocalBuild/last-game.json"
    assert run({"BOF1R_OMNI_HEADLESS": "1"}).stdout.strip() == "usa/"
    assert not receipt.exists(), "Headless with a TTY must never record a selection"
    stale = b'{"region":"eu","source":"/missing/synthetic-eu.gba"}\n'
    receipt.write_bytes(stale)
    assert run({"BOF1R_OMNI_HEADLESS": "1"}).stdout.strip() == "usa/"
    assert run({"BOF1R_OMNI_BUILD_ONLY": "1"}).stdout == ""
    assert receipt.read_bytes() == stale, "Internal TTY modes must skip a stale receipt"
    interactive = run(answer=b"0\n")
    assert "Choose a game:" in interactive.stderr and interactive.stdout.strip() == "usa/"
    assert json.loads(receipt.read_bytes())["region"] == "usa"
    assert hashes(root) == before and not (root / "build.log").exists()
    print("TTY: headless/build-only ignore preferences; normal interactive selection still remembers.")


def main():
    for system, dialog in (("Linux", "zenity"), ("Darwin", "osascript")):
        root = Path(tempfile.mkdtemp(prefix=f"bof1r-remembered-{system.lower()}-"))
        env = fixture(root)
        before = hashes(root)
        preference = root / "LocalBuild/last-game.json"
        chooser = root / "chooser.log"
        assert not preference.exists()
        assert invoke(root, env, system) == "eu/"
        receipt = preference.read_bytes()
        assert json.loads(receipt) == {"region": "eu", "source": str(root / "game/eu.gba")}
        assert invoke(root, env, system) == "eu/"
        assert preference.read_bytes() == receipt
        assert chooser.read_text().splitlines() == [dialog]

        # Game-menu, headless, staging, and updater paths never replace the preference.
        assert invoke(root, env, system, "--language", "ja") == "jp/ja"
        assert invoke(root, env, system, "--region", "eu", "--language", "fr") == "eu/fr"
        assert invoke(root, env, system, "--region", "jp", extra_env={"BOF1R_OMNI_HEADLESS": "1"}) == "jp/"
        assert invoke(root, env, system, "--region", "jp", extra_env={"BOF1R_OMNI_BUILD_ONLY": "1"}) == ""
        assert invoke(root, env, system, "--check-update") == ""
        assert preference.read_bytes() == receipt
        assert chooser.read_text().splitlines() == [dialog]
        assert hashes(root) == before

        # An explicit player choice wins, and persists once its verified profile is ready.
        assert invoke(root, env, system, "--rom", str(root / "game/jp.gba")) == "jp/"
        assert json.loads(preference.read_bytes())["region"] == "jp"
        assert invoke(root, env, system) == "jp/"
        assert chooser.read_text().splitlines() == [dialog]

        # Losing the original ROM still leaves its ready build selectable offline.
        # Reject the stale default, choose JP again, and don't require a compiler or rewrite its receipt.
        moved = root / "jp.gba"
        (root / "game/jp.gba").rename(moved)
        receipt = preference.read_bytes()
        assert invoke(root, env, system, extra_env={"FIXTURE_CHOICE": "2"}) == "jp/"
        assert preference.read_bytes() == receipt
        assert chooser.read_text().splitlines() == [dialog, dialog]

        # Only USA remains. A stale JP receipt still requires an explicit selection.
        for region in ("eu", "jp"):
            (root / f"LocalBuild/profiles/{region}").rename(root / f"offline-{region}")
        (root / "game/eu.gba").rename(root / "eu.gba")
        before_stale = hashes(root)
        assert invoke(root, env, system, extra_env={"FIXTURE_CHOICE": "cancel"}) == ""
        assert preference.read_bytes() == receipt
        assert chooser.read_text().splitlines() == [dialog, dialog, dialog]
        assert invoke(root, env, system, extra_env={"FIXTURE_CHOICE": "0"}) == "usa/"
        assert json.loads(preference.read_bytes())["region"] == "usa"
        assert invoke(root, env, system) == "usa/"
        assert chooser.read_text().splitlines() == [dialog, dialog, dialog, dialog]
        assert hashes(root) == before_stale

        # A malformed local receipt is recoverable; no receipt at all keeps first-launch behavior.
        preference.write_bytes(b"\\xFF")
        assert invoke(root, env, system, extra_env={"FIXTURE_CHOICE": "0"}) == "usa/"
        assert json.loads(preference.read_bytes())["region"] == "usa"
        preference.rename(root / "explicitly-removed-preference.json")
        assert invoke(root, env, system) == "usa/"
        assert chooser.read_text().splitlines() == [dialog] * 5
        assert not (root / "build.log").exists()
        calls = [json.loads(line) for line in (root / "updates.jsonl").read_text().splitlines()]
        assert calls.count(["--manual"]) == 1
        assert [call[1] for call in calls if call[:1] == ["--activate"]] == [
            "eu", "eu", "jp", "eu", "jp", "jp", "jp", "jp", "usa", "usa", "usa", "usa",
        ]
        print(f"{system}: remembered launch, explicit overrides, offline/cancel/stale fallback, "
              "and no compiler/save changes passed.")

    check_tty_modes()
    print("Both real launcher-script branches passed with synthetic binaries and stubbed platform dialogs.")


if __name__ == "__main__":
    main()
