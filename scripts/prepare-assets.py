#!/usr/bin/env python3
"""Verify local input bytes and prepare the patched game data."""
import hashlib
import lzma
import runpy
import pathlib
import sys
import urllib.request
import zipfile

STOCK = "Breath of Fire (USA).gba"
PATCH = "Breath of Fire Improved 2.2.ips"
BIOS = "gba_bios.bin"
PATCHED = "bof1_improved_usa.gba"
PATCH_SHA1 = "bae4a2bbbef02b780f90af9ac3bc8c35a0112289"
ARCHIVE_URL = "https://retrohackers.net/hacks/gba/patches/%5B3214%5DBreath%20of%20Fire%20Improved.7z"
ARCHIVE_SHA256 = "bfca7f88dfa461a42b9a9b324d1ab26c63f218d03ee90d92d4fc48367267eeca"
ARCHIVE_SIZE = 79008


def verify(data, sha1, name):
    if hashlib.sha1(data).hexdigest() != sha1:
        raise ValueError(f"Unexpected SHA-1 for {name}.")
    return data


def download_improved():
    request = urllib.request.Request(ARCHIVE_URL, headers={
        "Referer": "https://retrohackers.net/hack-details.php?id=3214",
        "User-Agent": "BOF1R-Omni/1.0",
    })
    for attempt in range(2):
        try:
            with urllib.request.urlopen(request, timeout=12) as response:
                archive = response.read(ARCHIVE_SIZE + 1)
            break
        except OSError as error:
            if attempt:
                raise ValueError(
                    "Could not download Improved 2.2. The release packager could not reach the mirror."
                ) from error
    if len(archive) != ARCHIVE_SIZE or hashlib.sha256(archive).hexdigest() != ARCHIVE_SHA256:
        raise ValueError("The Improved 2.2 download did not match the verified archive. No patch was applied.")
    # The hash-pinned 7z has one LZMA2 stream per member; read only the first (not Sara Edition).
    patch = lzma.decompress(archive[32:32 + 74765], format=lzma.FORMAT_RAW,
                            filters=[{"id": lzma.FILTER_LZMA2, "dict_size": 192 * 1024}])
    return verify(patch, PATCH_SHA1, PATCH)


def ips_records(patch, rom_size):
    if not patch.startswith(b"PATCH"):
        raise ValueError("Invalid IPS header.")
    offset = 5
    while offset + 3 <= len(patch):
        if patch[offset:offset + 3] == b"EOF" and offset + 3 == len(patch):
            return
        if offset + 5 > len(patch):
            break
        position = int.from_bytes(patch[offset:offset + 3], "big")
        size = int.from_bytes(patch[offset + 3:offset + 5], "big")
        offset += 5
        if size:
            data = patch[offset:offset + size]
            offset += size
        else:
            if offset + 3 > len(patch):
                break
            size = int.from_bytes(patch[offset:offset + 2], "big")
            data = patch[offset + 2:offset + 3] * size
            offset += 3
        if not size or len(data) != size or position + size > rom_size:
            break
        yield position, data
    raise ValueError("Invalid or truncated IPS record.")


def apply_ips(rom, patch):
    for position, data in ips_records(patch, len(rom)):
        rom[position:position + len(data)] = data
    return rom

def prepare(source, destination, patch_path, rom_path=None):
    if rom_path is None:
        archive = source / "Breath of Fire (USA).zip"
        rom_path = archive if archive.is_file() else source / STOCK
    classify = runpy.run_path(str(pathlib.Path(__file__).with_name("prepare-region.py")))["identify"]
    region, rom = classify(rom_path)
    if region != "usa":
        raise ValueError("Expected the clean USA ROM.")
    patch = verify(patch_path.read_bytes(), PATCH_SHA1, PATCH)
    use_open_bios = ((source / "preparation/open-gba-bios.bin").is_file()
                     or (source / "preparation/private-rom-only").is_file())
    bios_name = "open-gba-bios.bin" if use_open_bios else BIOS
    bios_path = source / "preparation" / bios_name if use_open_bios else source / bios_name
    bios_hash = ("2e41f9d30ecdf1c4540edf89ac16f49bf327edb7" if use_open_bios
                 else "300c20df6731a33952ded8c436f7f186d25d3492")
    bios = verify(bios_path.read_bytes(), bios_hash, bios_name)
    patched = verify(apply_ips(bytearray(rom), patch), "9344dcd2c815e6a5f54ead51dc45d734c3141506", PATCHED)
    destination.mkdir(parents=True, exist_ok=True)
    for name, data in ((PATCHED, patched), (bios_name, bios)):
        target = destination / name
        try:
            with target.open("xb") as output:
                output.write(data)
        except FileExistsError:
            if target.is_symlink() or target.stat().st_size != len(data) or target.read_bytes() != data:
                raise ValueError(f"Existing {target.name} does not match this build. It was not changed.")


if __name__ == "__main__":
    try:
        if len(sys.argv) == 3 and sys.argv[1] == "--fetch-for-packaging":
            patch = download_improved()
            with pathlib.Path(sys.argv[2]).open("xb") as out:
                out.write(patch)
        else:
            prepare(*(pathlib.Path(argument) for argument in sys.argv[1:]))
    except (OSError, KeyError, ValueError, TypeError, lzma.LZMAError, zipfile.BadZipFile) as error:
        sys.exit(str(error))
