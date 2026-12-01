#!/usr/bin/env python3
"""Drive a BOF1R --tcp-observe instance: frames, keys, screenshots, IO dumps."""
import json, socket, struct, sys

KEYS = dict(A=0x001, B=0x002, SELECT=0x004, START=0x008, RIGHT=0x010,
            LEFT=0x020, UP=0x040, DOWN=0x080, R=0x100, L=0x200)

class Client:
    def __init__(self, port=8931):
        self.sock = socket.create_connection(("127.0.0.1", port), timeout=30)
        self.rfile = self.sock.makefile("r", encoding="utf-8", newline="\n")
    def call(self, **payload):
        self.sock.sendall((json.dumps(payload) + "\n").encode())
        line = self.rfile.readline()
        if not line: raise EOFError("server closed")
        return json.loads(line)
    def run(self, n, *pressed):
        v = 0x3FF
        for k in pressed: v &= ~KEYS[k]
        return self.call(cmd="run_frames", n=n, value=v)
    def shot(self, path, presentation=True):
        r = self.call(cmd="presentation_screenshot" if presentation else "screenshot")
        assert r.get("ok"), r
        w, h = r["w"], r["h"]
        rgb = bytes.fromhex(r["data"])
        rows = []
        for y in range(h):
            row = rgb[y*w*3:(y+1)*w*3]
            px = b"".join(row[x*3:x*3+3] + b"\xff" for x in range(w))
            rows.append(px)
        import zlib
        def chunk(t, d):
            c = t + d
            return struct.pack(">I", len(d)) + c + struct.pack(">I", zlib.crc32(c) & 0xFFFFFFFF)
        raw = b"".join(b"\x00" + r_ for r_ in rows)
        png = (b"\x89PNG\r\n\x1a\n"
               + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
               + chunk(b"IDAT", zlib.compress(raw))
               + chunk(b"IEND", b""))
        open(path, "wb").write(png)
        return w, h
    def io(self):
        r = self.call(cmd="read_io", addr=0x04000000, len=0x60)
        b = bytes.fromhex(r["data"])
        u16 = lambda o: struct.unpack_from("<H", b, o)[0]
        return dict(dispcnt=u16(0x00), bgcnt=[u16(0x08+i*2) for i in range(4)],
                    hofs=[u16(0x10+i*4) & 0x1FF for i in range(4)],
                    vofs=[u16(0x12+i*4) & 0xFF for i in range(4)])
    def iwram(self, addr, n):
        r = self.call(cmd="read_iwram", addr=addr, len=n)
        return bytes.fromhex(r["data"])

def qualify(io, extra_left=22, extra_right=22, per_layer=True):
    """field_view.h qualify() re-implemented (scene checks excluded)."""
    if io["dispcnt"] != 0x1F00 or io["bgcnt"][0] != 0x4405: return 0
    def margins(cam):
        s = 0
        if cam >= extra_left: s |= 1
        if cam + 240 + extra_right <= 512: s |= 2
        return s
    sides = margins(io["hofs"][0])
    if per_layer:
        for layer in range(1, 4):
            if not (io["dispcnt"] & (0x100 << layer)): continue
            if ((io["bgcnt"][layer] >> 14) & 3) != 1: continue
            sides &= margins(io["hofs"][layer])
    return sides

if __name__ == "__main__":
    c = Client(int(sys.argv[1]) if len(sys.argv) > 1 else 8931)
    print(c.call(cmd="ping"))
