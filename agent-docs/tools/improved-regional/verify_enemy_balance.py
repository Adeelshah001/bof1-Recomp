"""Compare exact Improved 2.2 enemy rows and original battle initialization."""
import argparse
import hashlib
from pathlib import Path
from struct import pack, unpack

from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_R6, UC_ARM_REG_R7, UC_ARM_REG_SP

from audit_improved import HASHES, apply_reference, load
from verify_equipment import PREP, machine

TABLES = {"usa": 0x2D1698, **PREP["ENEMY_TABLE"]}
INIT = {
    "usa": (0x08085EE6, 0x08085FC0),
    "eu": (0x080EC65E, 0x080EC90A),
    "jp": (0x08085DF2, 0x08085ECC),
}
ROWS = (26, 49, 66, 76, 79, 81, 88, 121)
ACTOR, FRAME = 0x02001000, 0x02002000
REDUCTION_FLAG = {"usa": 0x03004F50, "eu": 0x03006B10, "jp": 0x03004F70}


def battle_fields(rom, profile, row, reduction):
    vm = machine(rom)
    entry, stop = INIT[profile]
    record = 0x08000000 + TABLES[profile] + row * 31
    vm.reg_write(UC_ARM_REG_SP, 0x03007000)
    vm.mem_write(REDUCTION_FLAG[profile], bytes([reduction]))
    if profile == "eu":
        vm.reg_write(UC_ARM_REG_R7, FRAME)
        vm.mem_write(FRAME + 8, pack("<I", ACTOR))
        vm.mem_write(FRAME + 24, pack("<I", record))
    else:
        vm.reg_write(UC_ARM_REG_R6, ACTOR)
        vm.reg_write(UC_ARM_REG_R7, record)
    vm.emu_start(entry | 1, stop, count=3000)
    assert vm.reg_read(UC_ARM_REG_PC) == stop
    return (*unpack("<HH", vm.mem_read(ACTOR + 0xF4, 4)),
            *unpack("<HH", vm.mem_read(ACTOR + 0x106, 4)),
            vm.mem_read(ACTOR + 0x10B, 1)[0])


def table(rom, profile):
    start = TABLES[profile]
    return rom[start:start + 128 * 31]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("usa", "ips", "europe", "japan"):
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    usa = load(args.usa, HASHES[0])
    donor, _ = apply_reference(usa, args.ips.read_bytes())
    assert hashlib.sha1(donor).hexdigest() == HASHES[1]
    stock_table, donor_table = table(usa, "usa"), table(donor, "usa")
    changes = [i for i, pair in enumerate(zip(stock_table, donor_table, strict=True))
               if pair[0] != pair[1]]
    assert len(changes) == 18 and set(i // 31 for i in changes) == set(ROWS)
    for profile, path, sha1 in (("eu", args.europe, HASHES[2]), ("jp", args.japan, HASHES[3])):
        stock = load(path, sha1)
        candidate = PREP["regional_preview"](stock, profile)
        if profile == "jp":
            PREP["fix_jp_level_99"](candidate)
        assert hashlib.sha1(candidate).hexdigest() == PREP["LEGACY_EXPECTED"][profile]
        baseline, patched = table(stock, profile), table(candidate, profile)
        assert {i for i, pair in enumerate(zip(baseline, patched, strict=True))
                if pair[0] != pair[1]} == set(changes)
        for row in ROWS:
            start, end = row * 31, (row + 1) * 31
            assert baseline[start:end] == stock_table[start:end]
            assert patched[start:end] == donor_table[start:end]
            for image, reference in ((stock, usa), (candidate, donor)):
                for reduction in (0, 1):
                    assert battle_fields(image, profile, row, reduction) == battle_fields(
                        reference, "usa", row, reduction), (profile, row, reduction)
    print("Exact 18-byte enemy overlay and 320 native battle field comparisons passed.")


if __name__ == "__main__":
    main()
