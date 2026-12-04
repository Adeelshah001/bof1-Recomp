"""Compare the real GBA eligibility routines at both exact regional profiles."""
import argparse
import hashlib
from pathlib import Path
import runpy

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_SP

ROOT = Path(__file__).resolve().parents[3]
PREP = runpy.run_path(str(ROOT / "scripts/prepare-region.py"))
USA_IMPROVED = "9344dcd2c815e6a5f54ead51dc45d734c3141506"
EXPECTED_FIELD_COUNT = 24
USA_GATE = 0x0805CBF8
JP_GATE = 0x0805CB40
EU_GATES = {0x1000: 0x080ABD04, 0x2000: 0x080ABD84}
JP_CLASS = 0x0805F4D0
PRICE_ROUTINES = {
    "usa": (0x0805CB84, 0x0805CBBC),
    "eu": (0x080A9D20, 0x080A9D9C),
    "jp": (0x0805CACC, 0x0805CB04),
}
SOUL_PRICES = {0x2010: 40000, 0x203A: 4135, 0x207D: 20000, 0x100F: 65535}
BLOCKED_EU = 0x80000000


def machine(rom):
    emulator = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
    for address, size in ((0x08000000, 0x400000), (0x02000000, 0x40000), (0x03000000, 0x8000)):
        emulator.mem_map(address, size)
    emulator.mem_write(0x08000000, bytes(rom))
    return emulator


def call(emulator, entry, item, actor, europe=False):
    if europe:
        emulator.mem_write(0x0200103C, bytes([actor]))
    for register, value in ((UC_ARM_REG_R0, item), (UC_ARM_REG_R1, 0x02001000 if europe else actor),
                            (UC_ARM_REG_SP, 0x03007000), (UC_ARM_REG_LR, 0x02000001)):
        emulator.reg_write(register, value)
    emulator.emu_start(entry | 1, 0x02000000, count=3000)
    assert emulator.reg_read(UC_ARM_REG_PC) == 0x02000000
    return emulator.reg_read(UC_ARM_REG_R0)


def require(profile, path):
    actual, rom = PREP["identify"](path)
    if actual != profile:
        raise ValueError(f"Expected clean {profile} ROM.")
    return rom


def check_region(region, stock, usa_stock, usa_improved, usa_guests):
    stock_guest = machine(stock)
    prepared = PREP["regional_preview"](stock, region)
    if region == "jp":
        PREP["fix_jp_level_99"](prepared)
    assert hashlib.sha1(prepared).hexdigest() == PREP["LEGACY_EXPECTED"][region]
    preview_guest = machine(prepared)
    fields = 0
    for kind, count, table, usa, field in zip(
        (0x2000, 0x1000), (160, 96), PREP["TABLES"][region][1], (0x21F67C, 0x220AFC), (12, 8), strict=True
    ):
        assert stock[table:table + count * 16] == usa_stock[usa:usa + count * 16]
        assert prepared[table:table + count * 16] == usa_improved[usa:usa + count * 16]
        for row in range(count):
            index = table + row * 16 + field
            reference = usa + row * 16 + field
            assert stock[index] == usa_stock[reference]
            assert prepared[index] == usa_improved[reference]
            fields += prepared[index] != stock[index]
            for actor in range(8):
                item = kind | row
                for usa_guest, regional_guest in zip(usa_guests, (stock_guest, preview_guest), strict=True):
                    expected = call(usa_guest, USA_GATE, item, actor)
                    if region == "eu":
                        got = call(regional_guest, EU_GATES[kind], item, actor, True) != BLOCKED_EU
                    else:
                        got = call(regional_guest, JP_GATE, item, actor)
                    assert got == expected, (region, hex(item), actor, expected, got)
    assert fields == EXPECTED_FIELD_COUNT
    # Real class return values: bows that formerly used both hands no
    # longer require it; Bo's HuntGL remains a permitted offhand item.
    for guest, expected in ((stock_guest, 1), (preview_guest, 0)):
        for row in (78, 86, 91):
            if region == "eu":
                assert call(guest, EU_GATES[0x1000], 0x1000 | row, 1, True) == expected
            else:
                assert call(guest, JP_CLASS, 0x1000 | row, 1) == expected
        if region == "eu":
            assert call(guest, EU_GATES[0x2000], 0x2052, 1, True) == 2
        else:
            assert call(guest, JP_GATE, 0x2052, 1) == 1
            assert call(guest, JP_CLASS, 0x2052, 1) == 2
    # Exercise the original guest’s buy/sell math at every legal quantity.
    for item, improved in SOUL_PRICES.items():
        for quantity in range(16):
            encoded = item | quantity << 8
            for guest, reference, unit in zip((stock_guest, preview_guest), usa_guests,
                                              (108, improved), strict=True):
                for divide, region_pc, usa_pc in zip((1, 2), PRICE_ROUTINES[region],
                                                      PRICE_ROUTINES["usa"], strict=True):
                    expected = (quantity * unit) // divide
                    assert call(guest, region_pc, encoded, 0) == expected
                    assert call(reference, usa_pc, encoded, 0) == expected
    print(f"{region}: equipment tables match Improved USA; 4,096 eligibility and 256 price comparisons passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("usa_stock", "usa_improved", "europe", "japan"):
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    usa_stock = require("usa", args.usa_stock)
    usa_improved = args.usa_improved.read_bytes()
    if hashlib.sha1(usa_improved).hexdigest() != USA_IMPROVED:
        raise SystemExit("Expected exact USA Improved 2.2 ROM.")
    usa_guests = (machine(usa_stock), machine(usa_improved))
    for region, path in (("eu", args.europe), ("jp", args.japan)):
        check_region(region, require(region, path), usa_stock, usa_improved, usa_guests)
