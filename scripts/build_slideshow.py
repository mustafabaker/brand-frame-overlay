#!/usr/bin/env python3
"""Compose photos under a transparent frame and encode a crossfaded slideshow.

Usage:
  python3 build_slideshow.py --photos DIR --names a.jpg,b.jpg --frame FRAME.png \
      --out VIDEO.mp4 [--seconds 10 --fps 24 --fade 0.4]
"""
import argparse
import subprocess
from pathlib import Path

from PIL import Image


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--photos", required=True)
    p.add_argument("--names", default="")
    p.add_argument("--frame", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--width", type=int, default=1080)
    p.add_argument("--height", type=int, default=1350)
    p.add_argument("--seconds", type=float, default=10.0)
    p.add_argument("--fps", type=int, default=24)
    p.add_argument("--fade", type=float, default=0.4)
    a = p.parse_args()

    folder = Path(a.photos)
    names = [n.strip() for n in a.names.split(",") if n.strip()]
    if not names:
        names = sorted(
            f.name for f in folder.iterdir()
            if f.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}
        )[:5]
    if len(names) < 2:
        raise SystemExit("need at least two photos")

    w, h = a.width, a.height
    frame = Image.open(a.frame).convert("RGBA")
    if frame.size != (w, h):
        frame = frame.resize((w, h), Image.LANCZOS)

    slides = []
    for name in names:
        im = Image.open(folder / name).convert("RGB")
        scale = max(w / im.width, h / im.height)
        nw, nh = round(im.width * scale), round(im.height * scale)
        im = im.resize((nw, nh), Image.LANCZOS)
        left, top = (nw - w) // 2, (nh - h) // 2
        im = im.crop((left, top, left + w, top + h)).convert("RGBA")
        im.alpha_composite(frame)
        slides.append(im.convert("RGB"))

    seg = a.seconds / len(slides)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(a.fps),
        "-i", "-", "-an",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "22",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for i in range(round(a.fps * a.seconds)):
            t = i / a.fps
            k = min(int(t / seg), len(slides) - 1)
            local = t - k * seg
            if k < len(slides) - 1 and local > seg - a.fade:
                alpha = (local - (seg - a.fade)) / a.fade
                pic = Image.blend(slides[k], slides[k + 1], min(alpha, 1.0))
            else:
                pic = slides[k]
            proc.stdin.write(pic.tobytes())
    finally:
        proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise SystemExit(f"ffmpeg failed: {rc}")
    print("OK", out, out.stat().st_size, "bytes", len(slides), "slides")


if __name__ == "__main__":
    main()
