"""Source-only experiment: extract five FR/DE opening lines from a verified local EU ROM."""
import argparse
import hashlib
import struct
import zipfile
from pathlib import Path

import extract_bof1r_language as src

CART = 0x08000000
TAIL = 0x3FF000
COUNT = 5
ACCENTS = set(range(0x69, 0x69 + len(src.EU_ACCENTS)))
DIGEST = {
    "fr": "c125cacd737f20e5726665d1ddbff5801a085bec51239a2d00db1cf2b371511b",
    "de": "25aaa12573b5a9ed9a4d5b8f8baa2cbe99dd309492882b7214152d1265ead3d1",
}


def lines(rom, table, bank):
    offsets = [ptr - CART for ptr in struct.unpack_from("<6I", rom, table)]
    if offsets != sorted(set(offsets)) or any(offset not in bank for offset in offsets):
        raise ValueError("Opening dialogue pointer outside its text bank")
    entries = [rom[a:b] for a, b in zip(offsets, offsets[1:])]
    for entry in entries:
        if not (1 < len(entry) <= 256 and entry[-1] == 0 and
                all(code in src.EU_TEXT_MAP or code == 9 for code in entry[:-1])):
            raise ValueError("Invalid opening text or unverified control code")
    return entries


def codes(text):
    return sorted(set(text) & ACCENTS)


def tiles(code, base):
    return src.font_tile_offsets(src.EU_TEXT_MAP[code], base, src.EU_FONT_CODES)


def build_pack(donor, locale):
    if hashlib.sha1(donor).hexdigest() != src.EU_SHA1 or locale not in DIGEST:
        raise ValueError("Use an exact retail EU ROM and fr or de")
    table, first, last = src.EU_LANGUAGES[locale]
    entries = lines(donor, table, range(first, last + 1))
    text = b"".join(entries)
    glyphs = b"".join(donor[o:o + 32] for c in codes(text) for o in tiles(c, src.EU_FONT_BASE))
    result = b"BOF1OPEN1" + locale.encode("ascii") + struct.pack("<5H", *map(len, entries)) + text + glyphs
    if hashlib.sha256(result).hexdigest() != DIGEST[locale]:
        raise ValueError("Extracted pack integrity check failed")
    return result


def reference_view(usa, donor, locale):
    # Independent fixture oracle: source the authorized rows directly from the donor.
    if hashlib.sha1(usa).hexdigest() != src.USA_IMPROVED_SHA1:
        raise ValueError("Expected exact USA Improved 2.2")
    table, start, end = src.EU_LANGUAGES["en"]
    if lines(usa, src.DIALOGUE_TABLE, src.DIALOGUE_RANGE) != lines(donor, table, range(start, end + 1)):
        raise ValueError("Source IDs have different English text")
    result = bytearray(usa)
    pos = TAIL
    table, start, end = src.EU_LANGUAGES[locale]
    entries = lines(donor, table, range(start, end + 1))
    for i, line in enumerate(entries):
        if any(usa[pos:pos + len(line)]):
            raise ValueError("New message would overwrite occupied cartridge data")
        result[pos:pos + len(line)] = line
        struct.pack_into("<I", result, src.DIALOGUE_TABLE + 4*i, CART + pos)
        pos += len(line)
    for c in codes(b"".join(entries)):
        for u, e in zip(tiles(c, src.GLYPH_TILE_BASE), tiles(c, src.EU_FONT_BASE)):
            result[u:u + 32] = donor[e:e + 32]
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("donor", type=Path)
    p.add_argument("locale", choices=DIGEST)
    p.add_argument("private_output", type=Path)
    args = p.parse_args()
    try:
        if args.private_output.resolve().is_relative_to(Path(__file__).resolve().parents[2]):
            raise ValueError("Write the player-derived file outside the repository")
        data = build_pack(src.read_rom(args.donor), args.locale)
        with args.private_output.open("xb") as stream:
            stream.write(data)
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        p.error(str(exc))
