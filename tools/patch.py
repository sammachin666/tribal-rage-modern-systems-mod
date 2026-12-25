"""Reversible patches for the playable copy of TribalRage.exe (close the game first).

For Sarah. My first ever mod is dedicated to her.  (thx - machin.e)

  python tools/patch.py status
  python tools/patch.py apply  attack-odds
  python tools/patch.py revert attack-odds
  python tools/patch.py apply  waves [seconds]     ramping free AI attack waves (default one per 150 s)
  python tools/patch.py revert waves
  python tools/patch.py difficulty easy|normal|hard
"""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import waves

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
EXE = os.path.normpath(os.path.join(ROOT, "play", "game", "TribalRage.exe"))

def code(va, old, new):
    """A (file offset, original bytes, patched bytes) edit at a code address."""
    old, new = bytes.fromhex(old), bytes.fromhex(new)
    assert len(old) == len(new)
    return (va - 0x400C00, old, new)

# Buildings and mines compare current health (+0x4e) with half of the maximum (+0x4d).
# These rewrites compare with a quarter instead, which the game already does for one building.
def quarter(va, base):
    r = {"ecx": "41", "esi": "46", "ebp": "45"}[base]
    cur_first = {"ecx": "8a514e", "esi": "8a4e4e", "ebp": "8a4d4e"}[base]
    cmp = "3ad0" if base == "ecx" else "3ac8"
    return code(va, f"8a{r}4d {cur_first} d0e8 {cmp}", f"8a{r}4d c0e802 38{r}4e 90")

YELLOW = (
    quarter(0x403CE4, "esi"),                       # occupants are thrown out
    code(0x40423B, "8a464d 8a564e d0e8 3ad0", "8a464d c0e802 38464e 90"),   # building work
    code(0x404567, "8a564d 8a464e d0ea 3ac2", "8a564d c0ea02 38564e 90"),
    quarter(0x404E2B, "ebp"),                       # entering a building
) + tuple(quarter(va, "ecx") for va in             # room inside, one routine per building kind
          (0x405A50, 0x4077B0, 0x4087B0, 0x40B5C0, 0x40E010, 0x40FD30))

# Mines (CNanoMine update, VA 0x4109b0). A loaded mine pays 10 per tick; an empty one at full
# health surveys the ore around it for the next load; emptying a load drops it to a quarter
# health, so it had to be repaired before it would load again.
MINES = (
    # pay at any health above zero (the half-health limit becomes zero)
    code(0x410CD4, "8a464d 8a4e4e 8ad0 d0ea 3aca", "8b464d 8acc 8ad0 30d290 3aca"),
    code(0x410E15, "0f82e2020000", "909090909090"),    # load again without full health
    code(0x410D58, "884e4e", "909090"),                # no self-damage after a load
)

# Campaign battles: the player starts with at least this many credits (stored as credits x 10).
# Money left after a battle goes back to the campaign as usual.
START_CREDITS = 10000
_MIN = struct.pack("<I", START_CREDITS * 10).hex()
FLOOR = (
    code(0x418173, "7d04 33c0 eb0c 3d3f420f00 7e05 b83f420f00",           # attacking
         f"3d{_MIN} 7d05 b8{_MIN}" + "90" * 6),
) + tuple(code(va, "85c9 7d04 33c9 eb0d 81f93f420f00 7e05 b93f420f00",    # the other two set-ups
               f"81f9{_MIN} 7d05 b9{_MIN}" + "90" * 8) for va in (0x417B24, 0x418D3C))

# Menu panels are placed with empty "black frame" controls in the dialog templates. Modern Windows
# paints that frame grey. Each offset is the low byte of such a control's style: SS_BLACKFRAME (7)
# becomes SS_OWNERDRAW (13), which keeps the control but paints no border.
FRAMES = tuple((o, bytes([7]), bytes([13])) for o in (
    0xEDDF0, 0xEDE10, 0xEDE30, 0xEDE50, 0xEDE70, 0xEE114, 0xEE210, 0xEE230, 0xEE250, 0xEE270,
    0xEE47C, 0xEE49C, 0xEE4BC, 0xEE4DC, 0xEE674, 0xEE694, 0xEE6B4, 0xEE6D4, 0xEE778, 0xEE8E4,
    0xEECC8, 0xEECE8, 0xEED08, 0xEED28, 0xEED48, 0xEEDB8, 0xEF01C, 0xEF03C, 0xEF05C, 0xEF07C,
    0xEF09C, 0xEF118, 0xEF35C, 0xEF37C, 0xEF39C, 0xF1B3C, 0xF1B5C, 0xF1B7C, 0xF1B9C, 0xF1BBC,
    0xF1BDC, 0xEF4B0, 0xEF970, 0xEF990, 0xEF9B0, 0xEF9D0, 0xEFAA8, 0xF14D0, 0xF14F0, 0xF1510,
    0xF1530, 0xF1550, 0xF2294, 0xF22B4, 0xF22D4, 0xF22F4, 0xF2314, 0xF2334, 0xF31A4, 0xF31C4,
    0xF31E4, 0xF3204, 0xF33D0, 0xF353C, 0xF3764, 0xF3784, 0xF37A4, 0xF37C4, 0xF383C, 0xF3B98,
    0xF3BB8, 0xF3BD8, 0xF3D10, 0xF3D68, 0xF3DC0,))

# name: one (file offset, original bytes, patched bytes) edit, or a tuple of them
PATCHES = {
    # AI attack step gate (VA 0x486678): roll rand(0..19) <= digit becomes rand(0..9) <= digit,
    # so the chance goes from (digit+1)/20 to (digit+1)/10. A5: 30% -> 60%, A9: 50% -> 100%.
    "attack-odds": (0x85A78,
                    bytes.fromhex("8d0c80 c1e102 c1f914"),
                    bytes.fromhex("8d0c80 c1e101 c1f914")),
    # AI target finder (VA 0x486181): skip the "can the AI see this unit?" jump (je at 0x486189),
    # so attack targets are chosen from all units, seen or not. Other filters are unchanged.
    "ai-sees-all": (0x85581,
                    bytes.fromhex("ff92e8000000 85c0 0f8492020000"),
                    bytes.fromhex("ff92e8000000 85c0 909090909090")),
    # Movie player (VA 0x430de1): build movie paths from the game folder (getter 0x403370) instead
    # of the disc folder (0x414d80), so converted videos are used. The disc check is untouched.
    "local-movies": (0x301E1,
                     bytes([0xE8]) + struct.pack("<i", 0x414D80 - 0x430DE6),
                     bytes([0xE8]) + struct.pack("<i", 0x403370 - 0x430DE6)),
    # AI mine step (VA 0x487ac2): roll rand(0..14) < digit becomes rand(0..29) < digit,
    # so the AI goes after mines half as often.
    "slow-mines": code(0x487ACA, "6bd20f", "6bd21e"),
    "yellow-health": YELLOW,
    "mine-damage": MINES,
    "start-funds": FLOOR,
    "no-menu-frames": FRAMES,
}

def edits(name):
    p = PATCHES[name]
    return (p,) if isinstance(p[0], int) else p

def state(data, name):
    found = {"original" if data[o:o + len(a)] == a else "patched" if data[o:o + len(b)] == b
             else "unrecognised" for o, a, b in edits(name)}
    return found.pop() if len(found) == 1 else "unrecognised"

def waves_state(data):
    edits = waves.headers(data)
    parts = [data[o:o + len(a)] for o, a, _ in edits]
    if len(data) == waves.FILE_END and parts == [a for _, a, _ in edits]:
        return "original"
    # the three header edits must be present; each hook may be absent (an older version of the patch)
    if (len(data) == waves.FILE_END + waves.SIZE and parts[:3] == [b for _, _, b in edits[:3]]
            and all(p in (a, b) for p, (_, a, b) in zip(parts[3:], edits[3:]))):
        return "patched"
    return "unrecognised"

def waves_patch(exe, verb, seconds):
    data = bytearray(open(exe, "rb").read())
    now = waves_state(data)
    if now == "unrecognised":
        sys.exit("bytes do not match this version of the game; nothing changed")
    for off, old, new in waves.headers(data):
        data[off:off + len(old)] = new if verb == "apply" else old
    del data[waves.FILE_END:]
    if verb == "apply":
        data += waves.blob(seconds)
    try:
        with open(exe, "r+b") as f:
            f.write(data); f.truncate()
    except PermissionError:
        sys.exit("could not write the exe - close Tribal Rage and try again")
    print(f"waves: {waves_state(open(exe, 'rb').read())}" + (f" (every {seconds}s)" if verb == "apply" else ""))

# All levels: working cutscenes, no grey menu boxes, mines ignore damage, other buildings work until a quarter health, the AI chases mines less, campaign start money.
# easy: otherwise the original AI. normal: it attacks more readily and can target unseen units.
# hard: it can target unseen units, with a build-up period, then free waves every 150 s that grow
#       as the level goes on (STAGES in waves.py) and a matching limit on the units the AI buys.
COMMON = ("yellow-health", "mine-damage", "slow-mines", "start-funds", "no-menu-frames",
          "local-movies")      # local-movies needs the converted videos (tools/convert_video.py)
LEVELS = {"easy": (COMMON, None), "normal": (COMMON + ("attack-odds", "ai-sees-all"), None),
          "hard": (COMMON + ("ai-sees-all",), 150)}

def difficulty(level):
    if level not in LEVELS:
        sys.exit("choose easy, normal or hard")
    on, seconds = LEVELS[level]
    data = open(EXE, "rb").read()
    names = COMMON + ("attack-odds", "ai-sees-all")
    if "unrecognised" in [state(data, n) for n in names] + [waves_state(data)]:
        sys.exit("bytes do not match this version of the game; nothing changed")
    for name in names:
        main(["apply" if name in on else "revert", name])
    waves_patch(EXE, "apply" if seconds else "revert", seconds or 0)
    print(f"difficulty: {level}")

def main(argv):
    if argv[:1] == ["difficulty"]:
        return difficulty(argv[1] if argv[1:] else "")
    if not argv or argv[0] not in ("status", "apply", "revert") or (argv[0] != "status" and argv[1:2] == []):
        sys.exit(__doc__)
    exe = EXE
    data = bytearray(open(exe, "rb").read())
    if argv[0] == "status":
        for name in PATCHES:
            print(f"{name}: {state(data, name)}")
        print(f"waves: {waves_state(data)}")
        return
    name = argv[1]
    if name == "waves":
        return waves_patch(exe, argv[0], int(argv[2]) if argv[2:] else 150)
    if name not in PATCHES:
        sys.exit(f"unknown patch '{name}'; available: {', '.join(PATCHES)}")
    now = state(data, name)
    if now == "unrecognised":
        sys.exit("bytes do not match this version of the game; nothing changed")
    try:
        with open(exe, "r+b") as f:
            for off, old, new in edits(name):
                f.seek(off); f.write(new if argv[0] == "apply" else old)
    except PermissionError:
        sys.exit("could not write the exe - close Tribal Rage and try again")
    print(f"{name}: {state(open(exe, 'rb').read(), name)}")

if __name__ == "__main__":
    main(sys.argv[1:])
