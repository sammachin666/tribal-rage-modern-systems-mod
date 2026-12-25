"""Reader for Tribal Rage .DTA containers (.UNW/.UNV/.UNB/.BFD ...).

Layout: ".DTA", u32 index offset, payloads, index.
Compressed payload: repeated chunks of u16 length + body; body[0] 0x40 = packed.
Packed stream: BE 16-bit flag word (MSB first); literal, back-copy or run.
Index: u32 count, u32 sort flag, then 88-byte entries.
"""
import struct, sys

def lz(buf):
    out = bytearray(); i = 0
    while i < len(buf):
        ctl = buf[i] << 8 | buf[i+1]; i += 2
        for bit in range(15, -1, -1):
            if i >= len(buf): break
            if not ctl >> bit & 1:
                out.append(buf[i]); i += 1; continue
            a, b = buf[i], buf[i+1]; i += 2
            d = a << 4 | b >> 4
            if d:
                for _ in range((b & 15) + 3): out.append(out[-d])
            else:                                   # run-length token
                n = ((b & 15) << 8 | buf[i]) + 16
                out += bytes([buf[i+1]]) * n; i += 2
    return bytes(out)

def entries(f):
    assert f[:4] == b".DTA"
    p = struct.unpack_from("<I", f, 4)[0]
    count = struct.unpack_from("<I", f, p)[0]; p += 8
    for k in range(count):
        e = f[p+88*k:p+88*k+88]
        name = e[:64].split(b"\0")[0].decode("latin1")
        comp, csize, rsize, off = struct.unpack_from("<IIII", e, 64)
        yield name, comp, off, csize, rsize

def read(path):
    f = open(path, "rb").read()
    res = {}
    for name, comp, off, csize, rsize in entries(f):
        raw = f[off:off+csize]
        if comp:
            out = bytearray(); i = 0
            while i < len(raw) and len(out) < rsize:
                n = struct.unpack_from("<H", raw, i)[0]
                body = raw[i+2:i+2+n]; i += 2 + n
                out += lz(body[2:]) if body[0] == 0x40 else body[2:]
            raw = bytes(out)
        res[name] = (raw, rsize, comp)
    return res

if __name__ == "__main__":
    for name, (raw, rsize, comp) in read(sys.argv[1]).items():
        print(name, "comp", comp, "got", len(raw), "expected", rsize)
        if len(sys.argv) > 2: print(raw[:int(sys.argv[2])])
