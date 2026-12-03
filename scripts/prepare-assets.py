#!/usr/bin/env python3
"""Verify local input bytes and prepare the patched game data."""
import hashlib
import pathlib
import sys
import zipfile

STOCK = "Breath of Fire (USA).gba"
PATCH = "Breath of Fire Improved 2.2.ips"
BIOS = "gba_bios.bin"
PATCHED = "bof1_improved_usa.gba"


def verify(data, sha1, name):
    if hashlib.sha1(data).hexdigest() != sha1:
        raise ValueError(f"Unexpected SHA-1 for {name}.")
    return data


def apply_ips(rom, patch):
    if not patch.startswith(b"PATCH"):
        raise ValueError("Invalid IPS header.")
    offset = 5
    while offset + 3 <= len(patch):
        if patch[offset:offset + 3] == b"EOF" and offset + 3 == len(patch):
            return rom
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
        if not size or len(data) != size or position + size > len(rom):
            break
        rom[position:position + size] = data
    raise ValueError("Invalid or truncated IPS record.")


def prepare(source, destination, patch_path, rom_path=None):
    if rom_path is None:
        archive = source / "Breath of Fire (USA).zip"
        rom_path = archive if archive.is_file() else source / STOCK
    if rom_path.suffix.lower() == ".zip":
        with zipfile.ZipFile(rom_path) as zipped:
            stock = zipped.read(STOCK)
    elif rom_path.suffix.lower() == ".gba":
        stock = rom_path.read_bytes()
    else:
        raise ValueError("Select a .gba ROM or .zip archive.")
    rom = verify(stock, "b30533f68037b47d5439bab0182169e4a643a38d", STOCK)
    patch = verify(patch_path.read_bytes(), "bae4a2bbbef02b780f90af9ac3bc8c35a0112289", PATCH)
    private = (source / "preparation/private-rom-only").is_file()
    bios_name = "open-gba-bios.bin" if private else BIOS
    bios_path = source / "preparation" / bios_name if private else source / bios_name
    bios_hash = ("2e41f9d30ecdf1c4540edf89ac16f49bf327edb7" if private
                 else "300c20df6731a33952ded8c436f7f186d25d3492")
    bios = verify(bios_path.read_bytes(), bios_hash, bios_name)
    patched = verify(apply_ips(bytearray(rom), patch), "9344dcd2c815e6a5f54ead51dc45d734c3141506", PATCHED)
    destination.mkdir(parents=True, exist_ok=True)
    for name, data in ((PATCHED, patched), (bios_name, bios)):
        target = destination / name
        if target.exists():
            verify(target.read_bytes(), hashlib.sha1(data).hexdigest(), target)
        else:
            with target.open("xb") as output:
                output.write(data)


if __name__ == "__main__":
    try:
        prepare(*(pathlib.Path(argument) for argument in sys.argv[1:]))
    except (OSError, KeyError, ValueError, zipfile.BadZipFile) as error:
        sys.exit(str(error))
