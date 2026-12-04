#!/usr/bin/env python3
"""Synthetic IPS clipping and profile contract checks; no player assets."""
import hashlib
import pathlib
import runpy
import tomllib

root = pathlib.Path(__file__).resolve().parents[1]
assets = runpy.run_path(str(root / "scripts/prepare-assets.py"))
regions = runpy.run_path(str(root / "scripts/prepare-region.py"))
ips = (b"PATCH" + b"\0\0\x08\0\x04ABCD" +
       b"\0\0\x10\0\0\0\x05Z" + b"EOF")
records = tuple(assets["ips_records"](ips, 32))
source = b"01234567"
assert regions["project_ips_group"](source, 10, records) == b"CD2345ZZ"
assert source == b"01234567"
destination = bytearray(b"[before]" + source + b"[after]")
sha = lambda data: hashlib.sha256(data).hexdigest()
group = (10, 8, len(source), sha(source), sha(b"CD2345ZZ"))
for invalid in ((group[0], group[1], group[2], sha(b"bad"), group[4]),
                (group[0], group[1], group[2], group[3], sha(b"bad"))):
    old = destination[:]
    try:
        regions["apply_verified_group"](destination, invalid, records, "test group")
    except ValueError:
        pass
    else:
        raise AssertionError("A mismatched group was accepted")
    assert destination == old
regions["apply_verified_group"](destination, group, records, "test group")
assert destination == b"[before]CD2345ZZ[after]"
whole = assets["apply_ips"](bytearray(32), ips)
assert whole[8:12] == b"ABCD" and whole[16:21] == b"ZZZZZ"
for bad in (ips[:-1], b"NOTIP" + ips[5:]):
    try:
        tuple(assets["ips_records"](bad, 32))
    except ValueError:
        pass
    else:
        raise AssertionError("Invalid IPS accepted")

runtime_patch = (root / "patches/gbarecomp-bof1r-omni-language.patch").read_text(encoding="utf-8")
for region, index in (("eu", 1), ("jp", 2)):
    profile = tomllib.loads((root / f"profiles/{region}.toml").read_text(encoding="utf-8"))
    expected = regions["EXPECTED"][region]
    assert profile["identity"]["sha1"] == profile["rom"]["sha1"] == expected
    assert profile["rom"]["path"] == f"game-data/omni-{region}-r3.gba"
    legacy = regions["LEGACY_EXPECTED"][region]
    assert expected != legacy
    before_market = {"eu": "a27c6dcbb51790fbe1552e805d1e2c7484533b98",
                     "jp": "fbf84644f8578ff95a07e500d08eb3c6fc8317dc"}[region]
    for identity in (expected, legacy, before_market):
        assert f'rom_sha1 == "{identity}" ? {index} :' in runtime_patch
print("Verified IPS edges, original USA application behavior and both regional profile identities.")
