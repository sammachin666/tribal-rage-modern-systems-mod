"""ModDB preview images: the disc's cover painting beside the mod's title. Writes to mod/moddb/.

  python tools/make_preview.py
"""
import io, os, struct
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
OUT = os.path.join(ROOT, "mod", "moddb")
GREEN, YELLOW, PALE, BACK = (40, 230, 40), (245, 225, 40), (200, 215, 200), (10, 12, 10)

def cover():
    """Bitmap 129 inside the disc's AUTORUN.exe, 512x512."""
    b = open(os.path.join(ROOT, "extracted", "AUTORUN.exe"), "rb").read()
    pe = struct.unpack_from("<I", b, 0x3c)[0]
    count, opt = struct.unpack_from("<H", b, pe + 6)[0], struct.unpack_from("<H", b, pe + 20)[0]
    va = struct.unpack_from("<I", b, pe + 24 + 96 + 16)[0]
    base = next(raw for _, v, _, raw in (struct.unpack_from("<IIII", b, pe + 24 + opt + 40 * k + 8)
                                         for k in range(count)) if v == va)
    def entries(o):
        n = sum(struct.unpack_from("<HH", b, base + o + 12))
        return [struct.unpack_from("<II", b, base + o + 16 + 8 * k) for k in range(n)]
    def find(o, ident):
        return next(v & 0x7fffffff for k, v in entries(o) if ident is None or k == ident)
    data = find(find(find(0, 2), 129), None)
    rva, size = struct.unpack_from("<II", b, base + data)
    dib = b[base + rva - va:base + rva - va + size]
    head, bpp = struct.unpack_from("<I", dib)[0], struct.unpack_from("<H", dib, 14)[0]
    colours = struct.unpack_from("<I", dib, 32)[0] or (1 << bpp if bpp <= 8 else 0)
    bmp = b"BM" + struct.pack("<IHHI", 14 + len(dib), 0, 0, 14 + head + 4 * colours) + dib
    return Image.open(io.BytesIO(bmp)).convert("RGB")

def font(name, size):
    return ImageFont.truetype(os.path.join(os.environ["WINDIR"], "Fonts", name), size)

def preview(width, height):
    im = Image.new("RGB", (width, height), BACK)
    im.paste(cover().resize((height, height), Image.LANCZOS), (0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle((height, 0, height + 5, height), fill=GREEN)
    left, room = height + 6, width - height - 6
    s = height / 720

    def line(text, y, face, size, colour):
        size = int(size * s)
        while font(face, size).getlength(text) > room * 0.88:
            size -= 1
        d.text((left + room / 2, y * s), text, font=font(face, size), fill=colour, anchor="mm")

    line("MODERN", 120, "impact.ttf", 120, GREEN)
    line("SYSTEMS", 240, "impact.ttf", 120, GREEN)
    line("MOD", 360, "impact.ttf", 120, GREEN)
    for k, text in enumerate(("Cutscenes restored", "Grey menu borders removed", "Rebalanced AI, mines and buildings")):
        line(text, 462 + 46 * k, "segoeuib.ttf", 34, PALE)
    line("thx - machin.e", 648, "segoeuib.ttf", 40, YELLOW)
    return im

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for name, size in (("preview-16x9.png", (1280, 720)), ("preview-4x3.png", (1024, 768))):
        if name.endswith("4x3.png"):
            # same layout, narrower: the painting gives up some height so the text keeps its room
            wide = preview(1024, 576)
            image = Image.new("RGB", size, BACK)
            image.paste(wide, (0, (size[1] - wide.height) // 2))
        else:
            image = preview(*size)
        image.save(os.path.join(OUT, name))
        print(os.path.join(OUT, name), image.size)
