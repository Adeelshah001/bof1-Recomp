"""Compare native spell availability and announcements with exact Improved 2.2."""
import argparse
import hashlib
from pathlib import Path
from struct import pack

from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_SP

from audit_improved import HASHES, apply_reference, load
from verify_equipment import PREP, machine

# Level list offsets; guest entries for the announcement, ordinal lookup, and count.
PROFILES = {
    "usa": (0x2D3858, 0x08082630, 0x080987FC, 0x08081E54),
    "eu": (0x399890, 0x080E4D50, 0x0810E4A8, 0x080E1D9C),
    "jp": (0x2B517C, 0x08082540, 0x08098730, 0x08081D5C),
}
CONTEXT, ACTOR, MESSAGE, STOP = (0x02001000, 0x02002000, 0x02003000, 0x02004000)


def cases(rom, profile):
    _, announce, helper, count = PROFILES[profile]
    guest = machine(rom)
    if profile == "eu":
        # This fixture checks the event and ordinal, not rendered wording.
        guest.mem_write(0x03005C90, pack("<I", MESSAGE + 0x100) * 80)
        guest.mem_write(0x0202E0D0 + 4 * 0x60C, pack("<I", MESSAGE + 0x100))
    ordinals = []

    def capture(emu, _address, _size, _data):
        ordinals.append(emu.reg_read(UC_ARM_REG_R0))

    guest.hook_add(UC_HOOK_CODE, capture, begin=helper, end=helper)

    def call(entry, argument):
        guest.reg_write(UC_ARM_REG_R0, argument)
        guest.reg_write(UC_ARM_REG_SP, 0x03007E00)
        guest.reg_write(UC_ARM_REG_LR, STOP | 1)
        guest.emu_start(entry | 1, STOP, count=20000)
        assert guest.reg_read(UC_ARM_REG_PC) == STOP
        return guest.reg_read(UC_ARM_REG_R0)

    results = {}
    for actor in range(8):
        for level in range(1, 100):
            ordinals.clear()
            guest.mem_write(CONTEXT, bytes(0x80))
            guest.mem_write(CONTEXT + 0x1C, pack("<I", MESSAGE))
            guest.mem_write(CONTEXT + 0x4C, pack("<I", ACTOR))
            guest.mem_write(ACTOR + 0x3C, bytes([actor]))
            guest.mem_write(ACTOR + 0xF2, bytes([level]))
            guest.mem_write(MESSAGE, bytes(16))
            announced = call(announce, CONTEXT)
            assert announced in (0, 1)
            assert (bytes(guest.mem_read(MESSAGE, 2)) == b"\x09\x02") == bool(announced)
            assert len(ordinals) == announced, (profile, actor, level, announced, ordinals)
            ordinal = tuple(ordinals)
            results[actor, level] = ordinal, call(count, ACTOR) if actor in (2, 7) else None
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("usa", "ips", "europe", "japan"):
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    usa = load(args.usa, HASHES[0])
    donor, _ = apply_reference(usa, args.ips.read_bytes())
    assert hashlib.sha1(donor).hexdigest() == HASHES[1]
    base, *_ = PROFILES["usa"]
    table = usa[base:base + 60]
    assert donor[base:base + 60] == table
    baseline = cases(usa, "usa")
    assert cases(donor, "usa") == baseline
    assert [baseline[7, lv] for lv in (20, 26, 27, 28, 40, 41)] == [
        ((15,), 16), ((21,), 22), ((), 22), ((22,), 23), ((30,), 31), ((), 31),
    ]
    for profile, path, expected in (("eu", args.europe, HASHES[2]), ("jp", args.japan, HASHES[3])):
        stock = load(path, expected)
        base, *_ = PROFILES[profile]
        assert stock[base:base + 60] == table
        candidate = PREP["regional_preview"](stock, profile)
        if profile == "jp":
            PREP["fix_jp_level_99"](candidate)
        assert hashlib.sha1(candidate).hexdigest() == PREP["LEGACY_EXPECTED"][profile]
        assert candidate[base:base + 60] == table
        assert cases(stock, profile) == baseline
        assert cases(candidate, profile) == baseline
    print("4,950 native announcement and spell-count comparisons match stock USA.")


if __name__ == "__main__":
    main()
