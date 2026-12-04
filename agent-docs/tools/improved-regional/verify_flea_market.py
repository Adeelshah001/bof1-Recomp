#!/usr/bin/env python3
"""Privately verify the three original Gobi offer selectors; write no ROMs."""
import argparse
import hashlib
from pathlib import Path
from struct import pack

from unicorn import UC_HOOK_MEM_READ
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_R4, UC_ARM_REG_R7, UC_ARM_REG_SP

from verify_equipment import USA_IMPROVED, machine, require

SIZE = 3 * 14 * 2
STOCK_SHA256 = "028721a27d1931de16207eff4cdc51fb83c4d0b520d5253fcade819a82baaa19"
IMPROVED_SHA256 = "75bd71058c8612d09a341bea9c9bf49ff98faf2fcbd00cc12faf6c45f820fde4"
# Offer block, entry, stop before text/name processing, stage byte, output word.
SELECTORS = {
    "usa": (0x100E74, 0x08061080, 0x080610BE, 0x03004861, 0x03004760),
    "eu": (0x188B88, 0x080B1EF4, 0x080B1FA0, 0x03005601, None),
    "jp": (0x101C60, 0x08061000, 0x0806103E, 0x03004881, 0x03004780),
}


def check_selector(rom, region, expected):
    base, entry, stop, stage, output = SELECTORS[region]
    emulator = machine(rom)
    reads = []
    source = 0x08000000 + base
    frame = 0x02001000  # EU uses a caller-provided frame; USA/JP use the merchant struct.
    emulator.hook_add(UC_HOOK_MEM_READ,
                      lambda _, access, address, size, value, ctx: reads.append((address, size)),
                      begin=source, end=source + SIZE - 1)
    for value, group in ((0, 2), (3, 2), (4, 1), (5, 0), (6, 2), (255, 2)):
        emulator.mem_write(stage, bytes([value]))
        for slot in range(14):
            reads.clear()
            emulator.mem_write(frame + 8, pack("<H", slot))
            emulator.reg_write(UC_ARM_REG_SP, 0x03007000)
            emulator.reg_write(UC_ARM_REG_R4, slot)
            emulator.reg_write(UC_ARM_REG_R7, output if output is not None else frame)
            emulator.emu_start(entry | 1, stop, count=128)
            offset = 2 * (14 * group + slot)
            assert emulator.reg_read(UC_ARM_REG_PC) == stop
            assert reads == [(source + offset, 2)], (region, value, slot, reads)
            assert emulator.mem_read(output if output is not None else frame + 10, 2) == expected[offset:offset + 2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("usa_stock", "usa_improved", "europe", "japan"):
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    donor = args.usa_improved.read_bytes()
    assert hashlib.sha1(donor).hexdigest() == USA_IMPROVED, "Expected exact USA Improved 2.2."
    base = SELECTORS["usa"][0]
    updated = donor[base:base + SIZE]
    assert hashlib.sha256(updated).hexdigest() == IMPROVED_SHA256
    for region, path in (("usa", args.usa_stock), ("eu", args.europe), ("jp", args.japan)):
        old = require(region, path)
        base = SELECTORS[region][0]
        stock = old[base:base + SIZE]
        assert hashlib.sha256(stock).hexdigest() == STOCK_SHA256
        assert old.find(stock) == old.rfind(stock) == base
        assert sum(a != b for a, b in zip(stock, updated, strict=True)) == 32
        assert sum(stock[i:i + 2] != updated[i:i + 2] for i in range(0, SIZE, 2)) == 18
        revision = donor if region == "usa" else old[:base] + updated + old[base + SIZE:]
        check_selector(old, region, stock)
        check_selector(revision, region, updated)
        print(f"{region}: 168 native offer selector checks passed; 18 of 42 slots changed.")


if __name__ == "__main__":
    main()
