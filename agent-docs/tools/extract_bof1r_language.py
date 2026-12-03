#!/usr/bin/env python3
"""Export a small language-data sample from a local Breath of Fire USA ROM.

The checked ROM profile is intentional: other revisions need their own
verified offsets and character/control mappings. Never commit the outputs.
"""
import argparse
import hashlib
import json
import struct
import zlib
import zipfile
from pathlib import Path
from string import ascii_lowercase, ascii_uppercase, digits

USA_STOCK_SHA1 = "b30533f68037b47d5439bab0182169e4a643a38d"
USA_IMPROVED_SHA1 = "9344dcd2c815e6a5f54ead51dc45d734c3141506"
GLYPH_TILE_BASE = 0x231668
FONT_PALETTE = 0x14B9D4
GLYPHS = digits + ascii_uppercase + ascii_lowercase + ".-"
COLUMNS = 16
ROM_SIZE = 4 * 1024 * 1024
MENU_LABELS = {
    "game_start": 0x0FBC7C, "new_game": 0x0FBC87, "copy": 0x0FBC90,
    "erase": 0x0FBC95, "number": 0x0FBC9B, "blank": 0x0FBC9F,
    "text_speed": 0x0FBCA5, "dash": 0x0FBCB0, "music": 0x0FBCBA,
    "end": 0x0FBCC0, "fast": 0x0FBCC4, "normal_speed": 0x0FBCC9,
    "slow": 0x0FBCCE, "regular_dash": 0x0FBCD3, "auto": 0x0FBCD8,
    "on": 0x0FBCE7, "off": 0x0FBCEA,
}
LOCATION_TEXT_RANGE = range(0x14EECC, 0x14F114)
LOCATION_TABLE = 0x14F114
LOCATION_COUNT = 64
DIALOGUE_TABLE = 0x117DD4
DIALOGUE_COUNT = 1792
DIALOGUE_RANGE = range(0x101234, DIALOGUE_TABLE)
TEXT_MAP = {
    2: " ", 3: "\n", 0x44: "/", 0x45: "!", 0x46: "?", 0x47: ">",
    0x62: "'", 0x63: ",", 0x64: ":", 0x65: "“", 0x66: "”", 0x67: "&",
    0x68: ";", 0xEF: ".", 0xF0: "-",
}
for start, chars in ((0x20, digits), (0x2A, ascii_uppercase), (0x48, ascii_lowercase)):
    TEXT_MAP.update((start + i, char) for i, char in enumerate(chars))


FONT_CODES = {char: code for code, char in TEXT_MAP.items() if char in GLYPHS}


def font_tile_offsets(char):
    # Every row of 32 upper halves is followed by the corresponding lower row.
    logical = FONT_CODES[char] - 0x20
    upper = GLYPH_TILE_BASE + ((logical & 31) + logical // 32 * 64) * 32
    return upper, upper + 0x400


def gba_palette(rom, offset):
    def expand(value):
        return (value << 3) | (value >> 2)

    return tuple(
        bytes((expand(color & 31), expand((color >> 5) & 31),
               expand((color >> 10) & 31), 255 if index else 0))
        for index, (color,) in enumerate(struct.iter_unpack("<H", rom[offset:offset + 32]))
    )


def export_font(rom):
    width = COLUMNS * 8
    height = (len(GLYPHS) + COLUMNS - 1) // COLUMNS * 16
    pixels = bytearray(width * height * 4)
    palette = gba_palette(rom, FONT_PALETTE)
    glyph_map = {}
    for index, char in enumerate(GLYPHS):
        left, top = (index % COLUMNS) * 8, (index // COLUMNS) * 16
        upper, lower = font_tile_offsets(char)
        glyph_map[char] = {"x": left, "y": top, "width": 8, "height": 16,
                           "rom_tiles": [f"0x{upper:X}", f"0x{lower:X}"]}
        for y in range(16):
            row = (upper if y < 8 else lower) + (y % 8) * 4
            for x in range(8):
                color = (rom[row + x // 2] >> ((x % 2) * 4)) & 15
                target = ((top + y) * width + left + x) * 4
                pixels[target:target + 4] = palette[color]

    def chunk(tag, body):
        return struct.pack(">I", len(body)) + tag + body + struct.pack(">I", zlib.crc32(tag + body))

    raw = b"".join(b"\0" + pixels[i:i + width * 4] for i in range(0, len(pixels), width * 4))
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))
    return png, glyph_map


def decode_label(rom, offset, end):
    # Menu/location labels are bounded, null-terminated strings. Dialogue is
    # not: this decoder must not be used on story scripts with control operands.
    terminator = rom.find(b"\0", offset, end)
    if terminator < 0:
        raise ValueError(f"Unterminated label at 0x{offset:X}.")
    return "".join(TEXT_MAP.get(byte, f"<0x{byte:02X}>") for byte in rom[offset:terminator])


def text_sample(rom):
    menu = [
        {"id": key, "offset": f"0x{offset:X}", "text": decode_label(rom, offset, offset + 48)}
        for key, offset in MENU_LABELS.items()
    ]
    locations = []
    for index in range(LOCATION_COUNT):
        ptr, = struct.unpack_from("<I", rom, LOCATION_TABLE + 4 * index)
        offset = ptr - 0x08000000
        if offset not in LOCATION_TEXT_RANGE:
            raise ValueError(f"Location pointer {index} outside the verified text bank.")
        locations.append({"id": index, "offset": f"0x{offset:X}",
                          "text": decode_label(rom, offset, LOCATION_TEXT_RANGE.stop)})
    dialogue_offsets = []
    for index in range(DIALOGUE_COUNT):
        offset, = struct.unpack_from("<I", rom, DIALOGUE_TABLE + index * 4)
        offset -= 0x08000000
        if offset not in DIALOGUE_RANGE:
            raise ValueError(f"Invalid dialogue pointer {index}: 0x{offset:X}.")
        dialogue_offsets.append(offset)
    # The opening sample has plain Latin, newline and page-break only.
    # Leave the rest as an index until the parameterized script tokens
    # are verified; splitting at a 00 argument would truncate dialogue.
    opening = [
        {"id": index, "offset": f"0x{offset:X}",
         "text": decode_label(rom, offset, dialogue_offsets[index + 1]).replace("<0x09>", "<PAGE>")}
        for index, offset in enumerate(dialogue_offsets[:6])
    ]
    return ({"title_options": menu, "locations": locations, "opening_dialogue": opening},
            [f"0x{offset:X}" for offset in dialogue_offsets])


def read_rom(path):
    if path.suffix.lower() == ".zip":
        with zipfile.ZipFile(path) as archive:
            matches = [m for m in archive.infolist() if not m.is_dir()
                       and m.filename.lower().endswith(".gba")]
            if len(matches) != 1 or matches[0].file_size != ROM_SIZE:
                raise ValueError("ZIP must contain exactly one 4 MiB .gba.")
            with archive.open(matches[0]) as stream:
                return stream.read(ROM_SIZE + 1)
    with path.open("rb") as stream:
        return stream.read(ROM_SIZE + 1)


def extract(rom, output):
    if len(rom) != ROM_SIZE:
        raise ValueError("Unsupported ROM size; expected a 4 MiB USA .gba file.")
    digest = hashlib.sha1(rom).hexdigest()
    profiles = {USA_STOCK_SHA1: "USA stock (ABFE)", USA_IMPROVED_SHA1: "USA Improved 2.2 (ABFE)"}
    if digest not in profiles:
        raise ValueError(f"Unsupported ROM revision (SHA-1 {digest}).")
    repo = Path(__file__).resolve().parents[2]
    if output.resolve().is_relative_to(repo):
        raise ValueError("Choose an output directory outside this repository.")
    text, dialogue_index = text_sample(rom)
    png, glyphs = export_font(rom)
    report = {"rom_sha1": digest, "profile": profiles[digest], "text": text,
              "font": {"palette_offset": f"0x{FONT_PALETTE:X}", "glyphs": glyphs},
              "dialogue_index": dialogue_index}
    files = {"font-atlas.png": png, "language-sample.json":
             (json.dumps(report, indent=2, ensure_ascii=False) + "\n").encode("utf-8")}
    output.mkdir(parents=True, exist_ok=True)
    for name in files:
        if (output / name).exists():
            raise ValueError(f"{output / name} already exists; use a fresh output directory.")
    for name, data in files.items():
        with (output / name).open("xb") as stream:
            stream.write(data)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path, help="Local USA .gba, or ZIP containing one .gba")
    parser.add_argument("output", type=Path, help="Fresh local output directory, outside the repo")
    args = parser.parse_args()
    try:
        report = extract(read_rom(args.rom), args.output)
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        parser.error(str(exc))
    count = sum(len(bank) for bank in report["text"].values())
    glyphs = len(report["font"].get("glyphs", {}))
    print(f"Extracted {count} text entries and {glyphs} font glyphs into {args.output}")


if __name__ == "__main__":
    main()
