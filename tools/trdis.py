"""Small x86 helper for TribalRage.exe (needs capstone in tools/pylib).

  python tools/trdis.py xref <hexVA>        instructions whose operands mention VA
  python tools/trdis.py fn <hexVA> [count]  disassemble from VA
  python tools/trdis.py calls <hexVA>       callers of VA
"""
import sys, struct, os, re
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "pylib"))
import capstone

EXE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "extracted", "Tribal Rage", "TribalRage.exe")
B = open(EXE, "rb").read()
pe = struct.unpack_from("<I", B, 0x3c)[0]
ns = struct.unpack_from("<H", B, pe+6)[0]; ohs = struct.unpack_from("<H", B, pe+20)[0]
oh = pe+24; BASE = struct.unpack_from("<I", B, oh+28)[0]
S = [struct.unpack_from("<IIII", B, oh+ohs+40*i+8) for i in range(ns)]   # vsize, va, rsize, raw
def off(va):
    r = va-BASE
    for vs, v, rs, ro in S:
        if v <= r < v+rs: return ro+r-v
def cstr(va):
    o = off(va)
    if o is None: return None
    m = re.match(rb"[\x20-\x7e\t\r\n]{3,}(?=\0)", B[o:o+200])
    return m.group().decode() if m else None
def imports():
    r = struct.unpack_from("<I", B, oh+104)[0]; o = off(BASE+r); res = {}
    while True:
        ilt, _, _, nm, iat = struct.unpack_from("<IIIII", B, o); o += 20
        if not nm: return res
        dll = B[off(BASE+nm):].split(b"\0")[0].decode(); p = off(BASE+(ilt or iat)); k = 0
        while True:
            v = struct.unpack_from("<I", B, p+4*k)[0]
            if not v: break
            n = "#%d" % (v & 0xffff) if v >> 31 else B[off(BASE+v)+2:].split(b"\0")[0].decode()
            res[BASE+iat+4*k] = dll.split(".")[0] + "!" + n; k += 1
IMP = imports()
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
TEXT_VA = BASE+S[0][1]; TEXT_END = TEXT_VA+S[0][0]

def sweep():
    va = TEXT_VA
    while va < TEXT_END:
        last = None
        for i in md.disasm(B[off(va):off(va)+TEXT_END-va], va):
            yield i; last = i
        va = (last.address+last.size if last else va)+1

def note(i):
    out = []
    for h in re.findall(r"0x[0-9a-f]{6,8}", i.op_str):
        v = int(h, 16)
        if v in IMP: out.append(IMP[v])
        elif v >= 0x4ca000 and cstr(v): out.append(repr(cstr(v)))
        elif i.mnemonic == "call" and off(v) and B[off(v):off(v)+2] == b"\xff\x25":
            out.append(IMP.get(struct.unpack_from("<I", B, off(v)+2)[0], ""))
    return "  ; " + " ".join(out) if out else ""

if __name__ == "__main__":
    cmd, va = sys.argv[1], int(sys.argv[2], 16)
    if cmd == "fn":
        n = int(sys.argv[3]) if len(sys.argv) > 3 else 120
        for k, i in enumerate(md.disasm(B[off(va):off(va)+n*16], va)):
            if k >= n: break
            print(f"{i.address:08x}  {i.mnemonic:6} {i.op_str}{note(i)}")
    else:
        pat = re.compile(r"(?<![0-9a-f])0x%x(?![0-9a-f])" % va)
        for i in sweep():
            if pat.search(i.op_str) and (cmd == "xref" or i.mnemonic in ("call", "jmp")):
                print(f"{i.address:08x}  {i.mnemonic} {i.op_str}")
