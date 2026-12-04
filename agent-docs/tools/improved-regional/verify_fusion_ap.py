"""Check Karn's native fusion AP gate and deduction against exact Improved 2.2."""
import argparse
import hashlib
from pathlib import Path
from struct import pack, unpack

from unicorn import UC_HOOK_CODE
from unicorn.arm_const import (UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0,
                              UC_ARM_REG_R4, UC_ARM_REG_R5, UC_ARM_REG_R7,
                              UC_ARM_REG_SP)

from audit_improved import HASHES, apply_reference, load
from verify_equipment import PREP, machine

STOCK, IMPROVED = (10, 15, 25, 40), (20, 10, 30, 40)
FRAME, STOP = 0x02001000, 0x02004000
# AP-confirm slice: entry, successful charge, rejection, Karn record address.
PROFILES = {
    "usa": (0x080657E0, 0x08065834, 0x08065880, 0x03002AB0),
    "eu": (0x080B9A6E, 0x080B9AA4, 0x080B9B30, 0x030037E0),
    "jp": (0x0806577C, 0x080657D0, 0x0806581C, 0x03002AD0),
}


def cases(rom, profile, expected, locale=None):
    guest = machine(rom)
    entry, accepted, rejected, actor = PROFILES[profile]

    def hook(emu, address, _size, _data):
        if address in (STOP, accepted, rejected):
            emu.emu_stop()
        elif locale is not None and address == 0x08044B28:
            emu.reg_write(UC_ARM_REG_R0, locale)
            emu.reg_write(UC_ARM_REG_PC, emu.reg_read(UC_ARM_REG_LR))

    guest.hook_add(UC_HOOK_CODE, hook)

    def run(address):
        guest.reg_write(UC_ARM_REG_SP, 0x03007E00)
        guest.reg_write(UC_ARM_REG_LR, STOP | 1)
        guest.emu_start(address | 1, STOP, count=1000)
        return guest.reg_read(UC_ARM_REG_PC)

    if locale is not None:
        # The real EU loader copies the selected language's AP table into RAM.
        assert run(0x080C1A3C) == STOP
        copied = bytes(guest.mem_read(0x03006A3A, 0x31))[::16]
        assert tuple(copied) == expected, (locale, copied)

    for fusion, cost in enumerate(expected):
        for ap in (cost - 1, cost, cost + 1):
            guest.mem_write(actor + 0xFA, pack("<H", ap))
            guest.mem_write(FRAME, pack("<II", actor, fusion))
            guest.reg_write(UC_ARM_REG_R4, fusion)
            guest.reg_write(UC_ARM_REG_R5, actor)
            guest.reg_write(UC_ARM_REG_R7, FRAME)
            where = (profile, locale, fusion, ap, cost)
            assert run(entry) == (accepted if ap >= cost else rejected), where
            left, = unpack("<H", bytes(guest.mem_read(actor + 0xFA, 2)))
            assert left == (ap - cost if ap >= cost else ap), (where, left)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("usa", "ips", "europe", "japan"):
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    usa = load(args.usa, HASHES[0])
    donor, _ = apply_reference(usa, args.ips.read_bytes())
    assert hashlib.sha1(donor).hexdigest() == HASHES[1]
    cases(usa, "usa", STOCK)
    cases(donor, "usa", IMPROVED)
    for profile, path, sha1 in (("eu", args.europe, HASHES[2]),
                               ("jp", args.japan, HASHES[3])):
        stock = load(path, sha1)
        candidate = PREP["regional_preview"](stock, profile)
        if profile == "jp":
            PREP["fix_jp_level_99"](candidate)
        assert hashlib.sha1(candidate).hexdigest() == PREP["LEGACY_EXPECTED"][profile]
        for locale in ((1, 2, 3) if profile == "eu" else (None,)):
            cases(stock, profile, STOCK, locale)
            cases(candidate, profile, IMPROVED, locale)
    print("120 native fusion AP acceptance and charge cases passed.")


if __name__ == "__main__":
    main()
