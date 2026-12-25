"""400x400 black-and-green pixel avatar (a mohawked cyborg skull). Writes to mod/moddb/.

  python tools/make_avatar.py
"""
import os
from PIL import Image, ImageDraw

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
OUT = os.path.join(ROOT, "mod", "moddb", "avatar-400.png")
BLACK, DARK, MID, GREEN, LIGHT = (0, 0, 0), (0, 52, 14), (0, 128, 32), (30, 230, 60), (180, 255, 180)

# left half of the skull (the right half is its mirror). . clear, 1 dark, 2 mid, 3 green, 4 light
HALF = """
.................3
...............3.3
...............333
.............3.333
.............33333
..............3333
...........3333333
.........333444433
.......33444333333
......334333333333
.....3343333333332
.....3433333333332
....33333333333332
....33333333333332
....33222222333332
....32111111233332
....31111111123332
....31111111113322
....31111111113322
....32111111133323
....33211112333213
....33322223333111
.....3333333332111
.....2333333333213
......223333333333
.......22233333333
.........233333333
.........232232232
.........232232232
.........221221221
..........33333333
...........2222222
""".split()

FONT = {"M": "10001 11011 10101 10001 10001", "A": "010 101 111 101 101", "C": "111 100 100 100 111",
        "H": "101 101 111 101 101", "I": "111 010 010 010 111", "N": "1001 1101 1011 1001 1001",
        ".": "0 0 0 0 1", "E": "111 100 111 100 111"}

SIZE = 50                                   # drawn at 50x50, each pixel becomes 8x8
im = Image.new("RGB", (SIZE, SIZE), BLACK)
px = im.load()

# a faint scatter of "data" pixels behind the skull, the same every run
for y in range(2, SIZE - 2):
    for x in range(2, SIZE - 2):
        if (x * 7919 + y * 104729) % 31 == 0:
            px[x, y] = DARK

colours = {"1": DARK, "2": MID, "3": GREEN, "4": LIGHT}
top, left = 4, SIZE // 2 - len(HALF[0])
for y, row in enumerate(HALF):
    full = row + row[::-1]
    solid = [i for i, c in enumerate(full) if c != "."]
    if solid and y > 5:                     # clear the scatter inside the outline
        for i in range(solid[0] - 1, solid[-1] + 2):
            px[left + i, top + y] = BLACK
    for i, c in enumerate(full):
        if c != ".":
            px[left + i, top + y] = colours[c]

# cyborg eye in the right-hand socket
cx, cy = SIZE - 1 - (left + 9), top + 17
for dy in range(-2, 3):
    for dx in range(-2, 3):
        if abs(dx) + abs(dy) <= 2:
            px[cx + dx, cy + dy] = LIGHT if abs(dx) + abs(dy) <= 1 else GREEN

# name underneath
word = "MACHIN.E"
widths = [len(FONT[ch].split()[0]) for ch in word]
x = (SIZE - sum(widths) - (len(word) - 1)) // 2
y0 = top + len(HALF) + 3
for yy in range(y0 - 1, y0 + 6):
    for xx in range(x - 1, SIZE - x + 1):
        px[xx, yy] = BLACK
for ch, w in zip(word, widths):
    for dy, row in enumerate(FONT[ch].split()):
        for dx, bit in enumerate(row):
            if bit == "1":
                px[x + dx, y0 + dy] = GREEN
    x += w + 1

ImageDraw.Draw(im).rectangle((0, 0, SIZE - 1, SIZE - 1), outline=MID)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
im.resize((400, 400), Image.NEAREST).save(OUT, optimize=True)
print(OUT, Image.open(OUT).size, os.path.getsize(OUT), "bytes")
