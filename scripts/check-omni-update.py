#!/usr/bin/env python3
"""Smoke-test a stable Omni update with a fully synthetic release and save."""
import errno
import hashlib
import io
import json
import os
from contextlib import redirect_stdout
from pathlib import Path
import runpy
import tempfile
from unittest.mock import Mock, patch
import zipfile

api = runpy.run_path(str(Path(__file__).with_name("omni-update.py")))
check = api["check"]
activate = api["prepare_activation"]
target, launcher = api["platform_asset"]()
assert target in {"linux-x86_64", "macos-universal"}, "This fixture uses the POSIX shell build route."

dialog = api["dialog"]
prompt = Mock(return_value=Mock(returncode=0))
with patch.dict(os.environ, {"DISPLAY": ":fixture"}, clear=True), \
     patch.dict(dialog.__globals__, subprocess=Mock(run=prompt)), \
     patch("shutil.which", return_value="/fixture/zenity"):
    assert dialog("-fixture", ask=True)
    command = prompt.call_args.args[0]
    assert command[0] == ("osascript" if target == "macos-universal" else "zenity")
    assert command[-2:] == (["--", "-fixture"] if target == "macos-universal" else ["--text", "-fixture"])

tag = "v0.4.1"
asset = f"BOF1R-{tag}-{target}.zip"
url = f"{api['GH']}/{tag}"
files = {
    "VERSION": (tag + "\n").encode(), launcher: b"fixture launcher",
    "scripts/omni-update.py": b"", "scripts/prepare-region.py": b"",
    "profiles/eu.toml": b"", "profiles/jp.toml": b"",
    "scripts/setup-linux.sh": b'''#!/bin/bash
set -e
test "$BOF1R_OMNI_BUILD_ONLY" = 1
test -d "$BOF1R_OMNI_INPUT_ROOT"
profile=LocalBuild/profiles/$2
mkdir -p "$profile"
printf 'new game' > "$profile/BOF1R-game"
chmod +x "$profile/BOF1R-game"
printf '[save]\npath = "Saves/unused.sav"\n' > "$profile/game.toml"
''',
}
def release_archive(contents, manifest_overrides=None):
    manifest = {name: hashlib.sha256(data).hexdigest() for name, data in contents.items()}
    manifest.update(manifest_overrides or {})
    sums = "".join(f"{digest}  {name}\n" for name, digest in manifest.items()).encode()
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as zipped:
        for name, data in {**contents, "SHA256SUMS.txt": sums}.items():
            zipped.writestr(f"{api['ROOT_NAME']}/{name}", data)
    return stream.getvalue()


archive = release_archive(files)
digest = hashlib.sha256(archive).hexdigest()
release = {"tag_name": tag, "draft": False, "prerelease": False,
           "assets": [{"name": name, "browser_download_url": f"{url}/{name}"}
                      for name in (asset, "SHA256SUMS.txt")]}


def download(address, limit, path=None, *, timeout=8):
    if address == api["API"]:
        assert timeout == 4
        return json.dumps(release).encode()
    if address.endswith("/SHA256SUMS.txt"):
        return f"{digest}  ./{asset}\n".encode()
    assert address == f"{url}/{asset}"
    with path.open("xb") as output:
        output.write(archive)
    return digest


# Keep the scratch test files so a failure can be inspected.
root = Path(tempfile.mkdtemp(prefix="bof1r-update-fixture-"))
publish = api["publish_activation_file"]
source, target_file = root / "staged-activation.json", root / "active-activation.json"
source.write_bytes(b"next")
def windows_rename(src, dst):
    if dst.exists():
        raise FileExistsError(dst)
    src.rename(dst)

for code in (1, 50):
    unsupported = OSError("hard links not supported")
    unsupported.winerror = code
    windows = Mock(name="windows_os", link=Mock(side_effect=unsupported), rename=Mock(side_effect=windows_rename))
    windows.name = "nt"
    destination = target_file.with_suffix(f".{code}.json")
    with patch.dict(publish.__globals__, os=windows):
        publish(source, destination)
        assert destination.read_bytes() == b"next"
        source.write_bytes(b"retry")
        try:
            publish(source, destination)
        except FileExistsError:
            assert destination.read_bytes() == b"next"
            assert source.read_bytes() == b"retry"
        else:
            raise AssertionError("Activation overwrote an existing receipt")
    # Restore only the scratch fixture for the other error case.
    source.write_bytes(b"next")

windows.link.side_effect = FileExistsError(target_file)
windows.rename.reset_mock()
with patch.dict(publish.__globals__, os=windows):
    try:
        publish(source, target_file)
    except FileExistsError:
        windows.rename.assert_not_called()
    else:
        raise AssertionError("Hard-link collision was not propagated")

# Exercise the real native no-clobber rename while simulating an unsupported hard link.
posix_dest = target_file.with_suffix(".posix.json")
with patch.object(os, "link", side_effect=OSError(errno.EOPNOTSUPP, "mock exFAT")):
    publish(source, posix_dest)
    assert posix_dest.read_bytes() == b"next"
    source.write_bytes(b"retry")
    try:
        publish(source, posix_dest)
    except FileExistsError:
        assert source.read_bytes() == b"retry" and posix_dest.read_bytes() == b"next"
    else:
        raise AssertionError("Native exclusive rename clobbered the original")

begin_attempt = api["begin_attempt"]
request_retry = api["request_retry"]
attempt, retry = root / "attempt", root / "retry"
assert begin_attempt(attempt)
assert not begin_attempt(attempt)
assert not begin_attempt(attempt, retry)
os.utime(attempt, ns=(2_000_000_000, 2_000_000_000))
for attempts in (1, 2):
    for _ in range(attempts):
        request_retry(retry)
    os.utime(retry, ns=(2_000_000_000, 2_000_000_000))
    assert retry.stat().st_mtime_ns == attempt.stat().st_mtime_ns
    assert begin_attempt(attempt, retry)
    assert not begin_attempt(attempt, retry)
assert len(list(root.glob("attempt-*"))) == 2, "Rapid retry clicks should coalesce"

stage = api["stage_zip"]
patch_name = api["IMPROVED_PATCH"]
synthetic = b"x" * api["IMPROVED_SIZE"]
synthetic_hash = hashlib.sha256(synthetic).hexdigest()
for label, name, content, overrides, expected in (
    ("wrong-digest", patch_name, synthetic, {}, "patch identity"),
    ("wrong-size", patch_name, synthetic[:-1], {patch_name: api["IMPROVED_SHA256"]}, "patch identity"),
    ("spoofed-manifest", patch_name, synthetic, {patch_name: api["IMPROVED_SHA256"]}, "patch identity"),
    ("wrong-path", "extra.bofpatch", synthetic, {}, "patch path"),
    ("case-alias", patch_name.upper(), synthetic, {}, "patch path"),
    ("patch-directory", patch_name + "/", b"", {}, "patch path"),
    ("raw-ips", "preparation/extra.ips", b"dummy", {}, "non-package data"),
):
    destination = root / label
    try:
        stage(io.BytesIO(release_archive({**files, name: content}, overrides)), destination, tag, launcher)
    except ValueError as error:
        assert expected in str(error), error
        if label != "raw-ips":
            assert not destination.exists(), "Rejected bundle was extracted"
    else:
        raise AssertionError(f"Fixture {label} staged successfully")
with patch.dict(stage.__globals__, IMPROVED_SHA256=synthetic_hash):
    destination = root / "verified-bundle"
    stage(io.BytesIO(release_archive({**files, patch_name: synthetic})), destination, tag, launcher)
    assert (destination / patch_name).read_bytes() == synthetic

profile = root / "LocalBuild/profiles/eu"
original = {"BOF1R-game": b"old game", "game.toml": b'[save]\npath = "Saves/my save.sav"\n',
            "Saves/my save.sav": b"my save", "config.ini": b"my settings", "mods/example": b"my mod"}
for name, data in original.items():
    path = profile / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
(root / "VERSION").write_text("v0.4.0\n", encoding="utf-8")
rom = root / "Synthetic ROM.gba"
rom.write_bytes(b"not a game")

# A manual terminal check reports the installed and available versions without
# staging an update, creating a retry marker or suppressing the next GUI check.
notice = io.StringIO()
metadata_only = Mock(return_value=json.dumps(release).encode())
with patch.dict(os.environ, {"BOF1R_OMNI_HEADLESS": "1"}, clear=True), \
     patch.dict(check.__globals__, download=metadata_only), redirect_stdout(notice):
    check(root, manual=True)
    check(root, manual=False)
metadata_only.assert_called_once()
assert tag in notice.getvalue() and "v0.4.0" in notice.getvalue() and "/releases/tag/" in notice.getvalue()
assert not (root / "LocalBuild/update/omni").exists()

with patch.dict(os.environ, {}, clear=True):
    no_prompt = Mock(side_effect=AssertionError("Stable startup required a prompt"))
    with patch.dict(check.__globals__, download=download, dialog=no_prompt):
        check(root, manual=False)
    activation = api["activate"]
    broken_build = Mock(side_effect=RuntimeError("synthetic build failure"))
    with patch.object(activation.__globals__["subprocess"], "run", broken_build):
        assert activate(root, "eu", rom) is None
        assert activate(root, "eu", rom) is None
        assert broken_build.call_count == 1, "A failed archive rebuilt on the next launch"
    work = root / "LocalBuild/update/omni"
    request_retry(work / f"verified-{tag}-{target}.retry")
    app, game, config = activate(root, "eu", rom)
    assert game.read_bytes() == b"new game"
    assert b"Saves/my save.sav" in config.read_bytes()
    assert activate(root, "jp", rom) is None
    receipts = root / "LocalBuild/update/omni"
    bad = receipts / f"verified-v0.4.2-{target}.json"
    bad.write_text("{}", encoding="utf-8")
    assert activate(root, "eu", rom) == (app, game, config)
assert all((profile / name).read_bytes() == data for name, data in original.items())
assert (root / "VERSION").read_text(encoding="utf-8") == "v0.4.0\n"
print(f"Omni verified {target} bundled patch validation, synthetic activation, stable fallback, and existing file preservation.")
