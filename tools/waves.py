"""Machine code for the ramping AI waves (four hooks into the AI code).

Each AI player has a level clock, counted from the start or load of a level (pauses excluded).
The clock picks a stage from STAGES, which sets:
  - how many free Attack units arrive per wave, and the highest template they may use;
  - the highest Attack template the AI may buy for itself;
  - while the wave size is 0, the AI's own attack step is skipped altogether (build-up time).
Only every second wave may have a unit from a vehicle template, and only one. When the AI
buys such a template for itself it buys one instead of a batch of 1, 3 or 5.
A wave is skipped while that player already has size + 2 or more units in attack mode.
"""
import struct

# (starts at minute, units per wave, highest wave template, highest bought template)
# Templates 0-1 are foot units for every tribe; vehicles appear from 2 upwards.
STAGES = ((0, 0, 1, 1), (5, 1, 1, 1), (12, 2, 1, 1), (22, 2, 2, 2), (35, 3, 2, 2))

HOOK = 0x485A00                 # AI step entry: mov edx,[esp+4] ; push esi
GATE = 0x486681                 # attack step dice test: cmp ecx,ebp ; jg 0x486d20
BUY = 0x4869C7                  # attack template number: sar ebx,0x14 ; push ebx ; push eax
BATCH = 0x4869FC                # batch size: lea edi,[edx+edx+1] ; test edi,edi
CAVE = 0x54D000                 # a new section appended after .rsrc
SIZE = 0x1000                   # its size on disk and in memory
FILE_END = 0x10AE00             # length of the unmodified exe
GATE_CODE, BUY_CODE, TABLE, BATCH_CODE = 0x54D600, 0x54D680, 0x54D700, 0x54DB00
PICK, WAVES = 0x54DA00, 0x54DA40   # per player: template of the batch being bought; waves sent
# per-player state (16 dwords each), zero at load
SEEN, LAST, SEQ, SPAWNED, AGE, ROW, HQ, HOME = range(0x54D800, 0x54DA00, 0x40)

class Asm:
    def __init__(s, org): s.org, s.b, s.lab, s.fix = org, bytearray(), {}, []
    def __call__(s, hexs, *imm):
        s.b += bytes.fromhex(hexs)
        for v in imm: s.b += struct.pack("<I", v & 0xFFFFFFFF)
    def label(s, n): s.lab[n] = len(s.b)
    def j(s, op, target):                       # rel32 jump/call to a label or address
        s.b += bytes.fromhex(op); s.fix.append((len(s.b), target)); s.b += bytes(4)
    def done(s):
        for at, t in s.fix:
            dest = s.org + s.lab[t] if isinstance(t, str) else t
            s.b[at:at+4] = struct.pack("<i", dest - (s.org + at + 4))
        return bytes(s.b)

def step_code(interval):
    a = Asm(CAVE)
    a("60")                                     # pushad
    a("8b5c2424"); a("8b742428")                # ebx = now (ms), esi = player id
    a("83fe0f"); a.j("0f87", "done")
    a("8bcb"); a("2b0cb5", SEEN); a("891cb5", SEEN)        # ecx = ms since last call
    a("81f9", 10000); a.j("0f87", "reset")      # long gap or clock went back: new level / load
    a("010cb5", AGE)
    a.label("home")
    a("69fe", 0xAC)                             # edi = player record offset
    a("c704b5", HOME, 0)
    a("ffb7", 0x51D200); a("ffb7", 0x51D1FC); a("b9", 0x52AD68); a.j("e8", 0x49D9F0)
    a("85c0"); a.j("0f8e", "stage")             # eax = unit on the home cell
    a("8b0c85", 0x52AD68); a("85c9"); a.j("0f84", "stage")
    a("0fb6514c 3bd6"); a.j("0f85", "stage")    # must be our own ...
    a("50 51"); a("68", 0x4E78B0); a.j("e8", 0x4BF42A); a("59 5a")
    a("85c0"); a.j("0f84", "stage")             # ... building (HQ still standing)
    a("8914b5", HOME)
    a("8b04b5", HQ); a("890cb5", HQ)
    a("85c0"); a.j("0f84", "stage")
    a("3bc1"); a.j("0f84", "stage")
    a("c704b5", AGE, 0); a("c704b5", LAST, 0); a("c704b5", SEQ, 0)  # a different HQ: new level
    a.label("stage")
    a("8b04b5", AGE); a("b9", TABLE + 16 * (len(STAGES) - 1))
    a.label("find"); a("3b01"); a.j("0f83", "found"); a("83e910"); a.j("e9", "find")
    a.label("found"); a("890cb5", ROW)
    a("8b7904"); a("85ff"); a.j("0f84", "done")             # edi = wave size
    a("2b04b5", LAST); a("3d", interval * 1000); a.j("0f82", "done")
    a("833cb5", HOME); a("00"); a.j("0f84", "done")
    a("8b04b5", AGE); a("8904b5", LAST)
    # count this player's living attackers (mode 3), the same way the game's attack step does
    a("57")                                     # keep the wave size
    a("bb", 1); a("33ff")                       # ebx = unit slot, edi = attackers
    a.label("count")
    a("3b1d", 0x52B168); a.j("0f8f", "counted")
    a("8b0c9d", 0x52AD68); a("85c9"); a.j("0f84", "skip")
    a("0fb6414c 3bc6"); a.j("0f85", "skip")
    a("8b01 ff90", 0x140); a("83f803"); a.j("0f85", "skip")
    a("47")
    a.label("skip"); a("43"); a.j("e9", "count")
    a.label("counted")
    a("58")                                     # eax = wave size
    a("8d4802 3bf9"); a.j("0f8d", "done")       # enough pressure already: wait another interval
    a("69fe", 0xAC)
    a("ff35", 0x4EB168)                         # keep the RNG state
    a("83ec10 8bec")                            # locals: name, target, count, i
    a("8b14b5", HOME)
    a("8d450c 50 8d4508 50 8d4504 50 52"); a.j("e8", 0x4860F0)   # uses [ebp+8] as scratch
    a("85c0"); a.j("0f8e", "fin")
    a("894504")                                 # target unit
    a("ff04b5", WAVES)
    a("8b0cb5", ROW); a("8b4904 894d08")        # count = wave size
    a("c7450c", 0)
    a("8bcd"); a.j("e8", 0x4BF424)              # CString()
    a.label("loop")
    a("8b450c 3b4508"); a.j("0f8d", "end")
    a("8b04b5", SEQ); a("ff04b5", SEQ)
    a("8b0cb5", ROW); a("8b4908")                           # ecx = row's highest template
    # a vehicle template (2 and up) only for the first unit of every second wave
    a("837d0c00"); a.j("0f85", "foot"); a("83f901"); a.j("0f86", "foot")
    a("8b14b5", WAVES); a("f7c2", 1); a.j("0f85", "foot")
    a("8bc2 d1e8 49 33d2 f7f1 83c202 52"); a.j("e9", "chosen")      # template 2..max in turn
    a.label("foot"); a("83f901"); a.j("0f86", "pick"); a("b9", 1)
    a.label("pick"); a("41 33d2 f7f1 52")                   # template 0..1
    a.label("chosen")
    a("8b87", 0x51D20C); a("ff3485", 0x51C04C); a("68", 0x4E7CA0); a("55")
    a.j("e8", 0x4BF40C); a("83c410")            # name.Format("%s\Attack%02d", tribe, n)
    a("ffb7", 0x51D21C); a("c787", 0x51D21C, 0x40000000)     # wave units are free
    a("56 51 8bcc 55"); a.j("e8", 0x4BF3FA)     # (CString by value, player)
    a("b9", 0x52AD68); a.j("e8", 0x49E4C0)
    a("8f87", 0x51D21C)                         # restore funds
    a("85c0"); a.j("0f8e", "next")
    a("8b0c85", 0x52AD68); a("85c9"); a.j("0f84", "next")
    a("ff04b5", SPAWNED)
    a("51 6a00 ff7504 6afe 8b01 ff5058")        # order: attack target
    a("59 6a03 8b01 ff90", 0x13C)               # mode: attacker
    a.label("next"); a("ff450c"); a.j("e9", "loop")
    a.label("end"); a("8bcd"); a.j("e8", 0x4BF3EE)
    a.label("fin"); a("83c410"); a("8f05", 0x4EB168)
    a.label("done"); a("61 8b542404 56"); a.j("e9", HOOK + 5)
    a.label("reset")
    for array in (AGE, LAST, SEQ, HQ):
        a("c704b5", array, 0)
    a.j("e9", "home")
    return a.done()

def gate_code():
    a = Asm(GATE_CODE)                          # eax is free here; ebp = attack digit
    a("8b442448"); a("8b0485", ROW); a("85c0"); a.j("0f84", "dice")
    a("83780400"); a.j("0f84", 0x486D20)        # build-up stage: no attack step at all
    a.label("dice"); a("3bcd"); a.j("0f8f", 0x486D20); a.j("e9", GATE + 8)
    return a.done()

def buy_code():
    a = Asm(BUY_CODE)                           # ebx = template number about to be bought
    a("c1fb14 52"); a("8b54244c"); a("8b1495", ROW); a("85d2"); a.j("0f84", "out")
    a("3b5a0c"); a.j("0f8e", "out"); a("8b5a0c")
    a.label("out"); a("8b54244c"); a("891c95", PICK); a("5a 53 50"); a.j("e9", BUY + 5)
    return a.done()

def batch_code():
    a = Asm(BATCH_CODE)                         # eax is free here; edi = units to buy
    a("8d7c1201"); a("8b442448"); a("833c85", PICK); a("02"); a.j("0f8c", "keep"); a("bf", 1)
    a.label("keep"); a("85ff"); a.j("e9", BATCH + 6)
    return a.done()

def jump(at, to, length):
    return (b"\xe9" + struct.pack("<i", to - (at + 5))).ljust(length, b"\x90")

HOOKS = ((HOOK, bytes.fromhex("8b54240456"), CAVE),
         (GATE, bytes.fromhex("3bcd0f8f97060000"), GATE_CODE),
         (BUY, bytes.fromhex("c1fb145350"), BUY_CODE),
         (BATCH, bytes.fromhex("8d7c120185ff"), BATCH_CODE))

def headers(data):
    """(offset, original, new) edits: the extra section's PE headers and the three hooks."""
    pe = struct.unpack_from("<I", data, 0x3C)[0]
    opt = pe + 24
    row = opt + struct.unpack_from("<H", data, pe + 20)[0] + 4 * 40      # fifth section row
    assert row + 40 <= struct.unpack_from("<I", data, opt + 60)[0], "no room in the headers"
    section = struct.pack("<8sIIIIIIHHI", b".wave", SIZE, CAVE - 0x400000, SIZE, FILE_END,
                          0, 0, 0, 0, 0xE0000060)                        # code, read, write, execute
    return [(pe + 6, struct.pack("<H", 4), struct.pack("<H", 5)),
            (opt + 56, struct.pack("<I", 0x14D000), struct.pack("<I", 0x14E000)),
            (row, bytes(40), section)] + [
            (at - 0x401000 + 0x400, old, jump(at, to, len(old))) for at, old, to in HOOKS]

def blob(interval):
    image = bytearray(SIZE)
    table = b"".join(struct.pack("<4I", m * 60000, size, wave, buy) for m, size, wave, buy in STAGES)
    for at, end, part in ((CAVE, GATE_CODE, step_code(interval)), (GATE_CODE, BUY_CODE, gate_code()),
                          (BUY_CODE, TABLE, buy_code()), (TABLE, SEEN, table),
                          (BATCH_CODE, CAVE + SIZE, batch_code())):
        assert at + len(part) <= end
        image[at - CAVE:at - CAVE + len(part)] = part
    return bytes(image)
