"""Black-and-green pixel header to match the avatar. Writes to mod/moddb/.

  python tools/make_header.py [width height]      default 950 150, ModDB's header size
"""
import contextlib, io, os, sys
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
with contextlib.redirect_stdout(io.StringIO()):
    import make_avatar as av            # the same skull and colours

# 5x7 letters, one number (5 bits) per row
FONT = {k: [int(v) for v in s.split()] for k, s in {
    "A": "14 17 17 31 17 17 17", "B": "30 17 17 30 17 17 30", "C": "14 17 16 16 16 17 14", "D": "30 17 17 17 17 17 30",
    "E": "31 16 16 30 16 16 31", "G": "14 17 16 23 17 17 15", "H": "17 17 17 31 17 17 17", "I": "31 4 4 4 4 4 31",
    "L": "16 16 16 16 16 16 31", "M": "17 27 21 21 17 17 17", "N": "17 25 25 21 19 19 17", "O": "14 17 17 17 17 17 14",
    "R": "30 17 17 30 20 18 17", "S": "15 16 16 14 1 1 30", "T": "31 4 4 4 4 4 4", "X": "17 17 10 4 10 17 17",
    "Y": "17 17 10 4 4 4 4", ".": "0 0 0 0 0 12 12", "-": "0 0 0 31 0 0 0", " ": "0 0 0 0 0 0 0"}.items()}

W, H = 475, 75          # doubled to give 950x150
im = Image.new("RGB", (W, H), av.BLACK)
px = im.load()

for y in range(2, H - 2):
    for x in range(2, W - 2):
        if (x * 7919 + y * 104729) % 53 == 0:
            px[x, y] = av.DARK

# desert mesas along the bottom: (left, top, width) of each flat-topped rock
for left, top, width in ((0, 66, 22), (34, 69, 18), (74, 63, 26), (136, 70, 40), (188, 67, 24),
                         (340, 66, 30), (398, 70, 22), (440, 62, 24)):
    for y in range(top, H):
        spread = (y - top) // 2
        for x in range(max(0, left - spread), min(W, left + width + spread)):
            px[x, y] = av.MID if y == top else av.DARK

# skull on the left, taken from the avatar (36 x 33) and doubled
art = Image.open(av.OUT).resize((av.SIZE, av.SIZE), Image.NEAREST).crop((7, av.top, 43, av.top + len(av.HALF)))
art = art.resize((art.width * 2, art.height * 2), Image.NEAREST)
mask = art.convert("L").point(lambda v: 255 if v else 0)
im.paste(art, (16, (H - art.height) // 2), mask)

def text(words, y, scale, colour, shadow):
    width = (6 * len(words) - 1) * scale
    x0 = 96 + (W - 112 - width) // 2          # centred in the space right of the skull
    d = ImageDraw.Draw(im)
    d.rectangle((x0 - 2, y - 2, x0 + width + scale, y + 7 * scale + 1), fill=av.BLACK)
    for offset, ink in ((max(1, scale // 2), shadow), (0, colour)):
        for k, ch in enumerate(words):
            for row, bits in enumerate(FONT[ch]):
                for col in range(5):
                    if bits >> (4 - col) & 1:
                        x, yy = x0 + (6 * k + col) * scale + offset, y + row * scale + offset
                        d.rectangle((x, yy, x + scale - 1, yy + scale - 1), fill=ink)

text("MACHIN.E", 12, 7, av.GREEN, av.MID)
ImageDraw.Draw(im).rectangle((0, 0, W - 1, H - 1), outline=av.MID)

size = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (950, 150)
scale = min(size[0] / W, size[1] / H)
art = im.resize((round(W * scale), round(H * scale)), Image.NEAREST)
canvas = Image.new("RGB", size, av.BLACK)
canvas.paste(art, ((size[0] - art.width) // 2, (size[1] - art.height) // 2))
out = os.path.join(av.ROOT, "mod", "moddb", f"header-{size[0]}x{size[1]}.png")
canvas.save(out, optimize=True)
print(out, canvas.size, os.path.getsize(out), "bytes")
