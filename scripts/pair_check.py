#!/usr/bin/env python3
"""Paired-view QA: compare a source and its edited version (transfer of the
360-JEPA lesson: free supervision comes from paired views of the same subject,
and already-visible content must be re-checked after every transform).

Modes (auto-detected by extension):
  image  --src ORIG.jpg --dst EDITED.png [--expect-size 1080x1350]
         [--frame FRAME.png]
         checks: output size, transform actually applied (bytes differ),
         and if a transparent frame PNG is given: frame pixels land on the
         border while the center stays untouched.
  text   --src DRAFT.md --dst FINAL.md
         checks: every number, email and domain visible in the source still
         appears in the target; heading counts match.

Exit 0 = PASS, 1 = FAIL. Use --report FILE.json for machine-readable output.
Pillow + stdlib only.
"""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

from PIL import Image, ImageChops

IMG_EXT = {".jpg", ".jpeg", ".png", ".webp"}
NUM_RE = re.compile(r"\d[\d\s.\-]*\d|\d+")
MAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
DOM_RE = re.compile(r"\b[\w-]+\.(?:com|net|org|io|ai|co)\b")


def checksum_report(name, ok, detail):
    return {"check": name, "ok": bool(ok), "detail": detail}


def box_mean(diff, cx, cy, r=10):
    w, h = diff.size
    box = diff.crop((max(0, cx - r), max(0, cy - r), min(w, cx + r), min(h, cy + r)))
    return sum(box.convert("L").point(lambda v: v).getdata()) / max(1, len(box.convert("L").getdata()))



def check_image(src, dst, expect, frame_path, frame_color="#E8D4AC"):
    checks = []
    s_im = Image.open(src)
    d_im = Image.open(dst)
    if expect and expect.lower() != "none":
        ew, eh = (int(v) for v in expect.lower().split("x"))
        checks.append(checksum_report(
            "output_size", d_im.size == (ew, eh),
            f"dst={d_im.size} expected=({ew},{eh}) src={s_im.size}"))
    else:
        checks.append(checksum_report("output_size", True, f"dst={d_im.size} src={s_im.size}"))
    hs = hashlib.sha256(Path(src).read_bytes()).hexdigest()
    hd = hashlib.sha256(Path(dst).read_bytes()).hexdigest()
    checks.append(checksum_report("transform_applied", hs != hd,
                                  "dst bytes differ from src" if hs != hd else "IDENTICAL bytes — no transform"))
    if frame_path:
        fr = Image.open(frame_path).convert("RGBA")
        if fr.size != d_im.size:
            fr = fr.resize(d_im.size, Image.LANCZOS)
        comp = d_im.convert("RGBA").copy()
        comp.alpha_composite(fr)
        diff = ImageChops.difference(comp.convert("RGB"), d_im.convert("RGB"))
        w, h = d_im.size
        border_pts = [(w // 2, int(h * 0.019)), (int(w * 0.024), h // 2), (int(w * 0.976), h // 2)]
        # Distance from the expected frame color: frames render the cream/gold
        # border on top of any photo, so the closest pixel in each border box
        # should be near that color. (Re-composite diff alone cannot tell —
        # re-applying a frame to an already-framed image changes nothing.)
        fc = tuple(int(frame_color.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
        import numpy as _np
        arr = _np.asarray(d_im.convert("RGB")).astype(int)
        dists = []
        for x, y in border_pts:
            box = arr[max(0, y - 6):y + 7, max(0, x - 6):x + 7]
            d2 = ((box - _np.array(fc)) ** 2).sum(axis=2)
            dists.append(float(d2.min() ** 0.5))
        center_box = diff.crop((int(w * 0.3), int(h * 0.3), int(w * 0.7), int(h * 0.7)))
        center_data = center_box.convert("L").tobytes()
        center_mean = sum(center_data) / max(1, len(center_data))
        checks.append(checksum_report("frame_on_border", max(dists) < 40,
                                      f"cream distance={[round(v,1) for v in dists]} (want all <40)"))
        checks.append(checksum_report("center_untouched", center_mean < 8,
                                      f"center mean diff={center_mean:.2f}"))
    return checks


def norm_nums(text):
    return {" ".join(m.split()) for m in NUM_RE.findall(text)}


def check_text(src, dst):
    s = Path(src).read_text(encoding="utf-8", errors="ignore")
    d = Path(dst).read_text(encoding="utf-8", errors="ignore")
    checks = []
    missing_nums = sorted(norm_nums(s) - norm_nums(d))
    checks.append(checksum_report("numbers_preserved", not missing_nums,
                                  "all source numbers present" if not missing_nums else f"missing: {missing_nums[:8]}"))
    missing_mail = sorted(set(MAIL_RE.findall(s)) - set(MAIL_RE.findall(d)))
    checks.append(checksum_report("emails_preserved", not missing_mail,
                                  "all source emails present" if not missing_mail else f"missing: {missing_mail}"))
    missing_dom = sorted(set(DOM_RE.findall(s)) - set(DOM_RE.findall(d)))
    checks.append(checksum_report("domains_preserved", not missing_dom,
                                  "all source domains present" if not missing_dom else f"missing: {missing_dom}"))
    hs = sum(1 for ln in s.splitlines() if ln.startswith("#"))
    hd = sum(1 for ln in d.splitlines() if ln.startswith("#"))
    checks.append(checksum_report("headings_match", hs == hd, f"src={hs} dst={hd}"))
    return checks


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--src", required=True)
    p.add_argument("--dst", required=True)
    p.add_argument("--expect-size", default="1080x1350")
    p.add_argument("--frame", default="")
    p.add_argument("--frame-color", default="#E8D4AC")
    p.add_argument("--report", default="")
    a = p.parse_args()

    ext = Path(a.src).suffix.lower()
    if ext in IMG_EXT:
        mode = "image"
        checks = check_image(a.src, a.dst, a.expect_size, a.frame or None, a.frame_color)
    else:
        mode = "text"
        checks = check_text(a.src, a.dst)

    verdict = all(c["ok"] for c in checks)
    for c in checks:
        print(f"{'PASS' if c['ok'] else 'FAIL'}  {c['check']}: {c['detail']}")
    print("VERDICT:", "PASS" if verdict else "FAIL", f"({mode} pair)")
    if a.report:
        payload = {"mode": mode, "src": a.src, "dst": a.dst,
                   "verdict": "PASS" if verdict else "FAIL", "checks": checks}
        Path(a.report).write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0 if verdict else 1


if __name__ == "__main__":
    sys.exit(main())
