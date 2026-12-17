#!/usr/bin/env python3
"""Compose photos under a transparent frame and encode a cinematic slideshow.

Cinematic rules (references/cinematography.md): slow Ken Burns (1.03-1.10,
top-anchored feel via negative vertical drift), fake three-point lighting and
shallow depth of field as transparent gradients, crossfade between shots, and
optional last-frame exports for identity chaining (return_last_frame).

Usage:
  python3 build_slideshow.py --photos DIR --names a.jpg,b.jpg --frame FRAME.png \
      --out VIDEO.mp4 [--seconds 10 --fps 24 --fade 0.4] \
      [--no-kenburns] [--lighting] [--depth-blur] [--export-last-frames]
"""
import argparse
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ZMIN, ZMAX = 1.03, 1.10


def ease(t: float) -> float:
    """Cubic ease-out, matches Easing.out(Easing.cubic)."""
    t = min(max(t, 0.0), 1.0)
    return 1 - (1 - t) ** 3


def fake_lighting(im: Image.Image) -> Image.Image:
    """Transparent gradients: key light (diagonal top-left), warm back halo,
    fill via lifted shadows, bottom vignette."""
    w, h = im.size
    over = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(over)
    # key: diagonal white gradient
    for i in range(w):
        a = int(26 * (1 - i / w))
        d.line([(i, 0), (i, h)], fill=(255, 250, 240, a))
    # back halo: warm radial behind subject area (upper center)
    for i in range(h):
        a = int(30 * max(0.0, 1 - i / (h * 0.55)))
        d.line([(0, i), (w, i)], fill=(255, 226, 170, a))
    # vignette bottom
    for i in range(int(h * 0.55), h):
        a = int(64 * (i - h * 0.55) / (h * 0.45))
        d.line([(0, i), (w, i)], fill=(6, 18, 16, a))
    return Image.alpha_composite(im.convert("RGBA"), over).convert("RGB")


def fake_dof(im: Image.Image) -> Image.Image:
    """Shallow-DoF feel: sharp center band, blurred top and bottom edges."""
    w, h = im.size
    blurred = im.filter(ImageFilter.GaussianBlur(radius=6))
    mask = Image.new("L", (w, h), 255)
    d = ImageDraw.Draw(mask)
    for y in range(h):
        if y < h * 0.30:
            a = int(200 * (h * 0.30 - y) / (h * 0.30))
        elif y > h * 0.70:
            a = int(200 * (y - h * 0.70) / (h * 0.30))
        else:
            a = 0
        d.line([(0, y), (w, y)], fill=255 - a)
    return Image.composite(im, blurred, mask)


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
    p.add_argument("--no-kenburns", action="store_true")
    p.add_argument("--lighting", action="store_true")
    p.add_argument("--depth-blur", action="store_true")
    p.add_argument("--export-last-frames", action="store_true")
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

    # Pre-render slides at the max Ken Burns window + pan slack.
    pan = 42
    base_w, base_h = round(w * ZMAX + 2 * pan), round(h * ZMAX + 2 * pan)
    slides = []
    for name in names:
        im = Image.open(folder / name).convert("RGB")
        scale = max(base_w / im.width, base_h / im.height)
        nw, nh = round(im.width * scale), round(im.height * scale)
        im = im.resize((nw, nh), Image.LANCZOS)
        left, top = (nw - base_w) // 2, (nh - base_h) // 2
        im = im.crop((left, top, left + base_w, top + base_h))
        if a.depth_blur:
            im = fake_dof(im)
        if a.lighting:
            im = fake_lighting(im)
        im = im.convert("RGBA")
        im.alpha_composite(frame.resize((base_w, base_h), Image.LANCZOS))
        slides.append(im.convert("RGB"))

    seg = a.seconds / len(slides)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    last_dir = out.parent / "frames"
    if a.export_last_frames:
        last_dir.mkdir(parents=True, exist_ok=True)

    def render_at(slide: Image.Image, t: float) -> Image.Image:
        """Crop + resize the pre-scaled slide for Ken Burns time t (0..1)."""
        if a.no_kenburns:
            scale, tx, ty = 1.0, 0.0, 0.0
        else:
            scale = ZMIN + (ZMAX - ZMIN) * ease(t)
            tx = (1 - 2 * t) * pan
            ty = (2 * t - 1) * 10  # slight upward drift early (top-anchored feel)
        cw, ch = int(w * scale), int(h * scale)
        cx = base_w / 2 + tx
        cy = base_h / 2 + ty
        left = int(min(max(cx - cw / 2, 0), base_w - cw))
        top = int(min(max(cy - ch / 2, 0), base_h - ch))
        return slide.crop((left, top, left + cw, top + ch)).resize((w, h), Image.LANCZOS)

    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(a.fps),
        "-i", "-", "-an",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "22",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        total = round(a.fps * a.seconds)
        for i in range(total):
            t = i / a.fps
            k = min(int(t / seg), len(slides) - 1)
            local = (t - k * seg) / seg
            pic = render_at(slides[k], local)
            if k < len(slides) - 1 and local > 1 - a.fade / seg:
                alpha = (local - (1 - a.fade / seg)) / (a.fade / seg)
                nxt = render_at(slides[k + 1], 0.0)
                pic = Image.blend(pic, nxt, min(alpha, 1.0))
            proc.stdin.write(pic.tobytes())
        if a.export_last_frames:
            for k, name in enumerate(names):
                last = render_at(slides[k], 1.0)
                stem = Path(name).stem
                last.save(last_dir / f"last-{k + 1:02d}-{stem}.png")
    finally:
        proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise SystemExit(f"ffmpeg failed: {rc}")
    print("OK", out, out.stat().st_size, "bytes", len(slides), "slides",
          "kenburns" if not a.no_kenburns else "static",
          "+lighting" if a.lighting else "",
          "+depth-blur" if a.depth_blur else "")


if __name__ == "__main__":
    main()
