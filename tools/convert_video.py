"""Re-encode the game's Indeo 3 videos to Cinepak (play copy only; originals stay in extracted/).

  python tools/convert_video.py <path-to-ffmpeg.exe>
"""
import os, subprocess, sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
SRC = os.path.join(ROOT, "extracted", "Tribal Rage", "data")
DST = os.path.join(ROOT, "play", "game", "data")

def main_codec(path):
    """FourCC of the first video stream (later streams in these files are disabled alternates)."""
    head = open(path, "rb").read(65536)
    i = head.find(b"vids")
    j = head.find(b"strf", i)
    return head[j + 24:j + 28] if i >= 0 and j >= 0 else b""

if __name__ == "__main__":
    ffmpeg = sys.argv[1]
    for folder, _, names in os.walk(SRC):
        for name in names:
            src = os.path.join(folder, name)
            if not name.lower().endswith(".avi") or main_codec(src) != b"IV32":
                continue
            rel = os.path.relpath(src, SRC)
            dst = os.path.join(DST, rel)
            tmp = dst + ".new.avi"
            subprocess.run([ffmpeg, "-v", "error", "-y", "-i", src, "-map", "0:v:0", "-map", "0:a?",
                            "-c:v", "cinepak", "-pix_fmt", "rgb24", "-c:a", "copy", tmp], check=True)
            os.replace(tmp, dst)
            print(f"{rel}: {os.path.getsize(src)} -> {os.path.getsize(dst)} bytes, {main_codec(dst).decode()}")
