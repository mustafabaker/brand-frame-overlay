#!/usr/bin/env python3
"""Smart batch crop of photos to a target size (default Instagram 1080x1350).

Method (never a blind center crop):
  1. face detection (OpenCV haarcascade) -> subject = faces;
  2. no faces -> gradient-energy map (Sobel) -> subject = busy centroid;
  3. rule of thirds: snap the subject center to the 1/3 or 2/3 line of the
     crop window, with a safety margin so hair/shoulders stay inside;
  4. auto-contrast + mild unsharp mask.
Writes crops + crop-report.csv (photo, method, left, max_left, offset, snap).

Usage:
  python3 smart_crop.py --photos DIR --out DIR [--report crop.csv]
      [--width 1080 --height 1350]
"""
import argparse
import csv
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageFilter, ImageOps

CASCADE = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--photos", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--report", default="crop-report.csv")
    p.add_argument("--width", type=int, default=1080)
    p.add_argument("--height", type=int, default=1350)
    p.add_argument("--subject-weight", type=float, default=1.0,
                   help="face weighting exponent: 0=equal faces, 1=by area (default), 2=dominant face")
    a = p.parse_args()

    src = Path(a.photos)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    W, H = a.width, a.height
    cascade = cv2.CascadeClassifier(CASCADE)

    rows = []
    for f in sorted(src.iterdir()):
        if f.suffix.lower() not in {".jpg", ".jpeg", ".png", ".webp"}:
            continue
        if "contact" in f.stem.lower() and "sheet" in f.stem.lower():
            continue
        im = Image.open(f).convert("RGB")
        scale = H / im.height
        nw, nh = round(im.width * scale), round(im.height * scale)
        im = im.resize((nw, nh), Image.LANCZOS)
        left_lo, left_hi = 0, nw - W
        left = nw // 2 - W // 2
        method, snap = "center", "none"
        subject_share = 0.0

        small = cv2.cvtColor(np.array(im.resize((nw // 3, nh // 3))), cv2.COLOR_RGB2GRAY)
        faces = cascade.detectMultiScale(small, scaleFactor=1.1, minNeighbors=5,
                                         minSize=(36, 36))
        if len(faces):
            fs = sorted(((x * 3, y * 3, w * 3, h * 3) for x, y, w, h in faces),
                        key=lambda r: r[2] * r[3], reverse=True)

            def fit(subset, margin):
                lo = max(x + w + margin - W for x, y, w, h in subset)
                hi = min(x - margin for x, y, w, h in subset)
                if lo > hi:
                    return None, None
                # subject weighting: weight each face by area**exp, so the
                # dominant subject pulls the center (exp 0 = equal faces)
                pairs = [((x + w / 2), (w * h)) for x, y, w, h in subset]
                ws = [area ** a.subject_weight for _, area in pairs]
                ctr = int(sum(c * wt for (c, _), wt in zip(pairs, ws)) / max(1e-9, sum(ws)))
                return min(max(ctr - W // 2, lo), hi), ctr

            if len(fs) >= 2 and abs((fs[0][0] + fs[0][2] / 2) - (fs[1][0] + fs[1][2] / 2)) > 0.55 * W:
                kept = 1
            else:
                kept = 2
            margin = int(0.18 * W) if kept == 2 else int(0.30 * W)
            kept = min(kept, len(fs))
            left, ctr = fit(fs[:kept], margin)
            if left is None:
                kept = 1
                left, ctr = fit(fs[:1], margin)
            if left is None:
                left, ctr = nw // 2 - W // 2, None
            method = f"faces:{len(fs)}/kept:{kept}"
            total_area = sum(w * h for _, _, w, h in fs)
            subject_share = sum(w * h for _, _, w, h in fs[:kept]) / max(1, total_area)
            # rule of thirds: subject center sits on the 1/3 or 2/3 line
            if ctr is not None:
                targets = [left + W // 3, left + 2 * W // 3]
                snap_left = min(targets, key=lambda t: abs(t - ctr))
                if left_lo <= snap_left - 0 <= left_hi and snap_left >= left_lo and snap_left <= left_hi:
                    left, snap = snap_left, "thirds"
        else:
            g = np.array(im.resize((nw // 4, nh // 4)).convert("L"), dtype=np.float32)
            energy = cv2.Sobel(g, cv2.CV_32F, 1, 0) ** 2 + cv2.Sobel(g, cv2.CV_32F, 0, 1) ** 2
            energy = cv2.GaussianBlur(energy, (21, 21), 0)
            ys, xs = np.where(energy > energy.mean())
            if len(xs):
                ctr = int(np.mean(xs) * 4)
                left = ctr - W // 2
                method = "saliency"
                targets = [left + W // 3, left + 2 * W // 3]
                snap_left = min(targets, key=lambda t: abs(t - ctr))
                if snap_left >= left_lo and snap_left <= left_hi:
                    left, snap = snap_left, "thirds"

        left = min(max(left, left_lo), left_hi)
        im = im.crop((left, 0, left + W, nh))
        im = ImageOps.autocontrast(im, cutoff=1)
        im = im.filter(ImageFilter.UnsharpMask(radius=1.5, percent=60, threshold=3))
        im.save(out / f.name, "JPEG", quality=88, optimize=True)
        rows.append([f.name, method, left, nw - W, left / max(1, nw - W), snap,
                     a.subject_weight, round(subject_share, 3)])

    report = Path(a.report)
    with open(report, "w", newline="") as fh:
        wcsv = csv.writer(fh)
        wcsv.writerow(["photo", "method", "crop_left_px", "max_left_px", "offset_ratio", "snap",
                       "weight_exp", "subject_share"])
        wcsv.writerows(rows)

    from collections import Counter
    print("OK", len(rows), "photos ->", out)
    print("methods:", dict(Counter(r[1] for r in rows)))
    print("snaps:", dict(Counter(r[5] for r in rows)))


if __name__ == "__main__":
    main()
