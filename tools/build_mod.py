"""Build the distributable mod package: mod/dist/<name>.zip

For Sarah. My first ever mod is dedicated to her.  (thx - machin.e)

The package holds only our own changes: the bytes of the playtested Normal build that differ
from the original 1.02 exe. No game files, and none of the original game's bytes.

  python tools/build_mod.py
"""
import contextlib, hashlib, io, json, os, shutil, subprocess, sys, tempfile, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import patch

VERSION = "0.1-beta"
BUILD = "normal"        # the playtested preset in patch.py; the only one shipped
NAME = "TribalRage-ModernSystemsMod"
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
SRC = os.path.join(ROOT, "mod", "src")
OUT = os.path.join(ROOT, "mod", "dist", f"{NAME}-{VERSION}")
ORIGINAL = os.path.join(ROOT, "extracted", "Tribal Rage", "TribalRage.exe")
WRAPPER = os.path.join(ROOT, "downloads", "cnc-ddraw")
INSTALLER = os.path.join(ROOT, "mod", "installer")
CSC = os.path.join(os.environ["WINDIR"], "Microsoft.NET", "Framework64", "v4.0.30319", "csc.exe")

def sha(data):
    return hashlib.sha256(data).hexdigest()

def runs(old, new):
    """[offset, hex] for every stretch of new bytes that differs from the old file."""
    out, i = [], 0
    differs = lambda k: k >= len(old) or old[k] != new[k]
    while i < len(new):
        if not differs(i):
            i += 1; continue
        j = i
        while j < len(new) and differs(j):
            j += 1
        out.append([i, new[i:j].hex()]); i = j
    return out

def apply(old, edits, size):
    data = bytearray(old[:size].ljust(size, b"\0"))
    for off, h in edits:
        b = bytes.fromhex(h); data[off:off + len(b)] = b
    return bytes(data)

def patch_data():
    original = open(ORIGINAL, "rb").read()
    (movie_off, movie_old, movie_new), = patch.edits("local-movies")
    res = {"version": VERSION, "originalSha256": sha(original), "originalSize": len(original),
           "cutscenes": [[movie_off, movie_new.hex()]]}
    real = patch.EXE
    with tempfile.TemporaryDirectory() as d:
        patch.EXE = os.path.join(d, "t.exe")
        try:
            shutil.copyfile(ORIGINAL, patch.EXE)
            with contextlib.redirect_stdout(io.StringIO()):
                patch.difficulty(BUILD)
                full = open(patch.EXE, "rb").read()
                patch.main(["revert", "local-movies"])
            plain = open(patch.EXE, "rb").read()
        finally:
            patch.EXE = real
    edits = runs(original, plain)
    assert apply(original, edits, len(plain)) == plain
    assert apply(original, edits + res["cutscenes"], len(full)) == full
    res.update(size=len(plain), edits=edits, sha256=sha(plain), sha256Cutscenes=sha(full))
    return res

if __name__ == "__main__":
    shutil.rmtree(OUT, ignore_errors=True)
    shutil.copytree(SRC, OUT)
    data = patch_data()
    with open(os.path.join(OUT, "files", "patches.json"), "w", newline="\n") as f:
        json.dump(data, f, indent=1)
    wrapper = os.path.join(OUT, "files", "cnc-ddraw")
    shutil.copytree(WRAPPER, wrapper, dirs_exist_ok=True)
    ini = os.path.join(wrapper, "ddraw.ini")
    text = open(ini, "rb").read()
    for old, new in ((b"savesettings=1", b"savesettings=0"), (b"resizable=true", b"resizable=false")):
        assert text.count(old) >= 1, old
        text = text.replace(old, new, 1)
    assert text == open(os.path.join(ROOT, "play", "game", "ddraw.ini"), "rb").read(), \
        "package ddraw.ini differs from the playtested one"
    open(ini, "wb").write(text)
    subprocess.run([CSC, "/nologo", "/target:winexe", "/optimize+", "/utf8output",
                    "/win32manifest:" + os.path.join(INSTALLER, "setup.manifest"),
                    "/out:" + os.path.join(OUT, "TribalRageModSetup.exe"),
                    "/r:System.Windows.Forms.dll", "/r:System.Drawing.dll", "/r:System.Core.dll",
                    os.path.join(INSTALLER, "Setup.cs")], check=True)
    archive = OUT + ".zip"
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
        for folder, _, names in os.walk(OUT):
            for n in names:
                p = os.path.join(folder, n)
                z.write(p, os.path.join(f"{NAME}-{VERSION}", os.path.relpath(p, OUT)))
    print(f"{BUILD}: {len(data['edits'])} changes")
    print(f"{archive}: {os.path.getsize(archive)} bytes, sha256 {sha(open(archive, 'rb').read())}")
