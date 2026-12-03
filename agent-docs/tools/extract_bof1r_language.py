#!/usr/bin/env python3
"""Export language samples from hash-verified local Breath of Fire GBA ROMs.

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
EU_SHA1 = "fdc7e7b6ab680229dcd159eb4dd7d1967b9e88ee"
JP_SHA1 = "b09dc97ab42f5e32dc6254d09b0b195295b24932"
USA_IMPROVED_SHA1 = "9344dcd2c815e6a5f54ead51dc45d734c3141506"
GLYPH_TILE_BASE = 0x231668
FONT_PALETTE = 0x14B9D4
GLYPHS = digits + ascii_uppercase + ascii_lowercase + ".-"
COLUMNS = 16
EU_FONT_BASE = 0x2F76A0
EU_PALETTE = 0x20B158
JP_FONT_BASE = 0x22F74C
JP_PALETTE = 0x149EF0
JP_MENU = {
    "scenario": 0x0FCBBE, "start_journey": 0x0FCBC3, "new_record": 0x0FCBCB,
    "copy_record": 0x0FCBD6, "erase_record": 0x0FCBE1, "record": 0x0FCBEB,
    "no_record": 0x0FCBEF, "text_speed": 0x0FCBF7, "dash": 0x0FCC01,
    "sound": 0x0FCC06, "music": 0x0FCC0B, "end": 0x0FCC12, "fast": 0x0FCC16,
    "normal_speed": 0x0FCC1A, "slow": 0x0FCC1E, "normal_dash": 0x0FCC22,
    "auto": 0x0FCC27, "stereo": 0x0FCC2B, "mono": 0x0FCC30, "on": 0x0FCC35,
    "off": 0x0FCC38, "hiragana": 0x14B13D, "attack": 0x14F0E0,
}
EU_ACCENTS = "ÆæàâçèéêëîïôùûäöüßÄÖÜ"
EU_LANGUAGES = {
    "en": (0x19FAE8, 0x188F48, 0x19FAD1),
    "fr": (0x1BBDB8, 0x1A1708, 0x1BBD9F),
    "de": (0x1D7558, 0x1BD9B8, 0x1D7544),
}
EU_SELECTOR = {
    "label_en": 0x183140, "label_fr": 0x183149, "label_de": 0x183150,
    "language_en": 0x183158, "language_fr": 0x183160, "language_de": 0x183169,
}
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


EU_TEXT_MAP = {**TEXT_MAP, **{0x69 + i: c for i, c in enumerate(EU_ACCENTS)}}
EU_FONT_CODES = {char: code for code, char in EU_TEXT_MAP.items()
                 if char in GLYPHS + EU_ACCENTS}
HIRAGANA = ("あいうえおかきくけこさしすせそたちつてとなにぬねのはひふへほ"
            "まみむめもやゆよらりるれろわをんゃゅょっぁぃぅぇぉゎ"
            "がぎぐげござじずぜぞだぢづでどばびぶべぼぱぴぷぺぽ")
KATAKANA = "".join(chr(ord(c) + 0x60) for c in HIRAGANA) + "ヴ"
JP_TEXT_MAP = {2: " ", 3: "\n", 0x46: "?", 0xF0: "ー"}
for start, chars in ((0x20, digits), (0x48, HIRAGANA), (0x99, KATAKANA)):
    JP_TEXT_MAP.update((start + i, char) for i, char in enumerate(chars))
JP_FONT_CODES = {c: index for index, c in JP_TEXT_MAP.items() if c not in " \n"}


def font_tile_offsets(char, base=GLYPH_TILE_BASE, codes=FONT_CODES):
    # Every row of 32 upper halves is followed by the corresponding lower row.
    logical = codes[char] - 0x20
    upper = base + ((logical & 31) + logical // 32 * 64) * 32
    return upper, upper + 0x400


def gba_palette(rom, offset):
    def expand(value):
        return (value << 3) | (value >> 2)

    return tuple(
        bytes((expand(color & 31), expand((color >> 5) & 31),
               expand((color >> 10) & 31), 255 if index else 0))
        for index, (color,) in enumerate(struct.iter_unpack("<H", rom[offset:offset + 32]))
    )


def export_font(rom, base=GLYPH_TILE_BASE, palette_offset=FONT_PALETTE,
                codes=FONT_CODES, chars=GLYPHS):
    width = COLUMNS * 8
    height = (len(chars) + COLUMNS - 1) // COLUMNS * 16
    pixels = bytearray(width * height * 4)
    palette = gba_palette(rom, palette_offset)
    glyph_map = {}
    for index, char in enumerate(chars):
        left, top = (index % COLUMNS) * 8, (index // COLUMNS) * 16
        upper, lower = font_tile_offsets(char, base, codes)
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


def decode_label(rom, offset, end, encoding=TEXT_MAP):
    # Menu/location labels are bounded, null-terminated strings. Dialogue is
    # not: this decoder must not be used on story scripts with control operands.
    terminator = rom.find(b"\0", offset, end)
    if terminator < 0:
        raise ValueError(f"Unterminated label at 0x{offset:X}.")
    return "".join(encoding.get(byte, f"<0x{byte:02X}>") for byte in rom[offset:terminator])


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
    opening, dialogue = dialogue_sample(rom, DIALOGUE_TABLE, DIALOGUE_RANGE)
    return {"title_options": menu, "locations": locations, "opening_dialogue": opening}, dialogue


def dialogue_sample(rom, table, valid, encoding=TEXT_MAP):
    offsets = [value[0] - 0x08000000 for value in struct.iter_unpack(
        "<I", rom[table:table + DIALOGUE_COUNT * 4])]
    if len(offsets) != DIALOGUE_COUNT or any(o not in valid for o in offsets):
        raise ValueError(f"Invalid dialogue pointer bank at 0x{table:X}.")
    # Beyond the six known opening records, preserve pointer IDs only.
    # Variable script opcodes can carry 00 operands, not just terminators.
    opening = []
    for index, start in enumerate(offsets[:6]):
        end = offsets[index + 1]
        if end <= start or any(c < 0x20 and c not in (2, 3, 9) for c in rom[start:end - 1]):
            raise ValueError(f"Unexpected control in opening dialogue entry {index}.")
        opening.append({"id": index, "offset": f"0x{start:X}",
                        "text": decode_label(rom, start, end, encoding).replace("<0x09>", "<PAGE>")})
    return opening, [f"0x{o:X}" for o in offsets]


def europe_report(rom):
    labels = [{"id": name, "offset": f"0x{off:X}", "text": decode_label(rom, off, off + 16, EU_TEXT_MAP)}
              for name, off in EU_SELECTOR.items()]
    text = {"original_language_selector": labels}
    indices = {}
    for locale, (table, start, last) in EU_LANGUAGES.items():
        text[locale], indices[locale] = dialogue_sample(rom, table, range(start, last + 1), EU_TEXT_MAP)
    return text, indices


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
        raise ValueError("Unsupported ROM size; expected a 4 MiB .gba file.")
    digest = hashlib.sha1(rom).hexdigest()
    profiles = {USA_STOCK_SHA1: "USA stock (ABFE)", USA_IMPROVED_SHA1: "USA Improved 2.2 (ABFE)",
                EU_SHA1: "Europe English/French/German (ABFX)", JP_SHA1: "Japan (ABFJ)"}
    if digest not in profiles:
        raise ValueError(f"Unsupported ROM revision (SHA-1 {digest}).")
    repo = Path(__file__).resolve().parents[2]
    if output.resolve().is_relative_to(repo):
        raise ValueError("Choose an output directory outside this repository.")
    report = {"rom_sha1": digest, "profile": profiles[digest]}
    files = {}
    if digest == JP_SHA1:
        sample = [{"id": key, "offset": f"0x{off:X}", "text": decode_label(rom, off, off + 40, JP_TEXT_MAP)}
                  for key, off in JP_MENU.items()]
        if any("<0x" in row["text"] for row in sample):
            raise ValueError("Unrecognized character in the verified Japanese menu sample.")
        # Export glyphs used by these labels plus a basic five-kana control sample.
        used = sorted(set("あいうえお" + "".join(row["text"] for row in sample)) & JP_FONT_CODES.keys(),
                      key=JP_FONT_CODES.__getitem__)
        png, glyphs = export_font(rom, JP_FONT_BASE, JP_PALETTE, JP_FONT_CODES, "".join(used))
        report.update(text={"menu_sample": sample}, font={"palette_offset": f"0x{JP_PALETTE:X}", "glyphs": glyphs},
                      status="Menu sample only; full dialogue and kanji not decoded.")
        files["font-atlas.png"] = png
    else:
        if digest == EU_SHA1:
            text, dialogue_index = europe_report(rom)
            png, glyphs = export_font(rom, EU_FONT_BASE, EU_PALETTE, EU_FONT_CODES, GLYPHS + EU_ACCENTS)
            palette_offset = EU_PALETTE
        else:
            text, dialogue_index = text_sample(rom)
            png, glyphs = export_font(rom)
            palette_offset = FONT_PALETTE
        report.update(text=text, dialogue_index=dialogue_index,
                      font={"palette_offset": f"0x{palette_offset:X}", "glyphs": glyphs})
        files["font-atlas.png"] = png
    files["language-sample.json"] = (json.dumps(report, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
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
    parser.add_argument("rom", type=Path, help="Local .gba, or ZIP containing one .gba")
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
