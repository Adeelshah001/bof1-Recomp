#!/usr/bin/env python3
"""Decode a battle ground map (BG2 tilemap) from a captured upload stream.

Trace #5 (2026-12-01) proved the ground's path: the scene builder
0x080294A8 appends VRAM-upload commands to a stream buffer at EWRAM
0x02005810; the converter 0x0802A02C rewrites the payloads in place
to GBA tilemap format; the frame drainer 0x080298F0 DMAs them to
VRAM. This script replays the stream exactly like the drainer
(type-1 bulk copies + type-0x40 column writes) into a 64 KB VRAM
image and extracts the BG2 map at VRAM 0x0800.

Input: a binary dump of EWRAM starting at 0x02005810 (e.g. captured
on the rig with read_ewram at battle entry, see
tools/trace5/stream_validate.py). NOT a from-ROM decoder: the
builder's bit-packed ROM stream grammar (descriptor table
0x080F9244, this scene = descriptor 6, ptrC 0x0830E6D4) is not yet
replicated — see BATTLE_BUILDER_TRACE.md trace #5.

Validation (2026-12-01): replaying tools/trace5/stream_at_flip.bin
reproduces the entryproof VRAM 0x0800 map with 0/2048 bytes differ.

Usage: decode_ground.py <stream.bin> [out.bin] [--vram <vram.bin>]
"""
import struct
import sys


def replay(stream: bytes) -> bytearray:
    """Replay upload commands from the stream at offset 2.

    Command: u16 mode, u16 size_bytes, u16 dest_vram_offset, then
    size_bytes of payload. mode 0x80 = bulk copy to consecutive
    VRAM; any other mode = column write: payload[i] -> dest + 64*i
    (one cell per tilemap row). stream[0] is the pending count and
    is skipped. The stack-pattern side writes of the real drainer
    target VRAM 0x2000+ / a second base and never touch 0x0800.
    """
    vram = bytearray(0x10000)
    pos = 2
    while pos + 6 <= len(stream):
        mode, size, dest = struct.unpack_from('<HHH', stream, pos)
        payload = stream[pos + 6:pos + 6 + size]
        if len(payload) < size:
            break
        if mode == 0x80:
            if dest <= 0x4000:
                vram[dest:dest + size] = payload
        else:
            for i in range(size >> 1):
                d = dest + 64 * i
                if d + 2 <= 0x10000:
                    vram[d:d + 2] = payload[i * 2:i * 2 + 2]
        pos += 6 + size
    return vram


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    stream = open(args[0], 'rb').read()
    ground = bytes(replay(stream)[0x800:0x1000])
    out = args[1] if len(args) > 1 else 'ground.bin'
    open(out, 'wb').write(ground)
    print(f'wrote {out}: BG2 ground map, 2048 bytes')
    if '--vram' in sys.argv:
        ref = open(sys.argv[sys.argv.index('--vram') + 1], 'rb').read()
        d = sum(1 for a, b in zip(ground, ref[0x800:0x1000]) if a != b)
        print(f'vs VRAM dump 0x0800 block: {d}/2048 bytes differ')


if __name__ == '__main__':
    main()
