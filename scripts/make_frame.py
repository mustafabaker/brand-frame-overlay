#!/usr/bin/env python3
"""Generate three editable, self-contained SVG frames from a brand logo.

Usage:
  python3 make_frame.py --logo LOGO.png --out DIR [--name RAWNAQ] [--sub "EVENTS · JEDDAH"]
Defaults match RawNAQ; override every brand value for another client.
"""
import argparse
import base64
import html
import json
import mimetypes
import sys
from pathlib import Path

TEMPLATE = ('<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
            'viewBox="0 0 {w} {h}" direction="ltr" data-frame="{n}">\n{body}\n</svg>\n')


def data_uri(path):
    mime = mimetypes.guess_type(path)[0] or "image/png"
    return f"data:{mime};base64," + base64.b64encode(Path(path).read_bytes()).decode()


def footer(n, args, w, h, opacity="0.94"):
    x = 56
    right = w - 56
    return f"""
<defs><linearGradient id="band{n}" x1="0" y1="0" x2="0" y2="1">
<stop offset="0" stop-color="{args.ink}" stop-opacity="0"/>
<stop offset="0.42" stop-color="{args.ink}" stop-opacity="{opacity}"/>
<stop offset="1" stop-color="{args.ink}" stop-opacity="{opacity}"/>
</linearGradient></defs>
<rect x="0" y="{h - 270}" width="{w}" height="270" fill="url(#band{n})"/>
<path d="M{x} {h - 238} H{right}" stroke="{args.cream}" stroke-width="2" opacity=".75"/>
<text x="{x}" y="{h - 170}" fill="{args.cream}" font-family="DejaVu Sans, sans-serif" font-size="44" font-weight="bold" letter-spacing="5">{html.escape(args.name)}</text>
<text x="{x}" y="{h - 124}" fill="{args.gold}" font-family="DejaVu Sans, sans-serif" font-size="22" letter-spacing="7">{html.escape(args.sub)}</text>
<text x="{x}" y="{h - 66}" fill="{args.cream}" font-family="DejaVu Sans, sans-serif" font-size="19">© {args.year} {html.escape(args.site)} · All rights reserved</text>
<text x="{right}" y="{h - 66}" text-anchor="end" fill="{args.cream}" font-family="DejaVu Sans, sans-serif" font-size="19">{html.escape(args.handle)}</text>"""


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--logo", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--name", default="RAWNAQ")
    p.add_argument("--sub", default="EVENTS · JEDDAH")
    p.add_argument("--site", default="rawnaqevents.com")
    p.add_argument("--handle", default="@rawnaqevents")
    p.add_argument("--year", default="2026")
    p.add_argument("--ink", default="#0E2B27")
    p.add_argument("--gold", default="#D8B67F")
    p.add_argument("--gold-deep", dest="gold_deep", default="#AF9266")
    p.add_argument("--cream", default="#E8D4AC")
    p.add_argument("--width", type=int, default=1080)
    p.add_argument("--height", type=int, default=1350)
    p.add_argument("--profile", default="",
                   help="JSON brand profile; CLI flags override profile values")
    if "--profile" in sys.argv:
        i = sys.argv.index("--profile")
        if i + 1 < len(sys.argv):
            data = json.loads(Path(sys.argv[i + 1]).read_text(encoding="utf-8"))
            known = {"name", "sub", "site", "handle", "year", "ink", "gold",
                     "gold_deep", "cream", "width", "height"}
            p.set_defaults(**{k: v for k, v in data.items() if k in known})
    a = p.parse_args()
    w, h = a.width, a.height
    logo = data_uri(a.logo)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    border = f"""
<rect x="26" y="26" width="{w - 52}" height="{h - 52}" fill="none" stroke="{a.cream}" stroke-width="3" opacity=".85"/>
<path d="M26 116 V26 H116 M{w - 116} 26 H{w - 26} V116 M26 {h - 116} V{h - 26} H116 M{w - 116} {h - 26} H{w - 26} V{h - 116}" fill="none" stroke="{a.gold}" stroke-width="7"/>
<image href="{logo}" x="{w // 2 - 58}" y="62" width="116" height="112" opacity=".96"/>
{footer(1, a, w, h)}"""

    tile = f"""
<defs><pattern id="tile2" width="190" height="190" patternUnits="userSpaceOnUse" patternTransform="rotate(-24)">
<image href="{logo}" x="42" y="42" width="106" height="102" opacity=".13"/>
</pattern></defs>
<rect width="{w}" height="{h}" fill="url(#tile2)"/>
<rect x="34" y="34" width="{w - 68}" height="{h - 68}" fill="none" stroke="{a.gold_deep}" stroke-width="2" opacity=".7"/>
<image href="{logo}" x="44" y="44" width="86" height="82" opacity=".95"/>
{footer(2, a, w, h, "0.9")}"""

    strip = f"""
<defs><pattern id="row3" width="56" height="56" patternUnits="userSpaceOnUse">
<image href="{logo}" x="4" y="4" width="42" height="40" opacity=".5"/>
</pattern></defs>
<rect x="0" y="0" width="{w}" height="8" fill="{a.gold}"/>
<rect x="0" y="{h - 156}" width="{w}" height="72" fill="url(#row3)" opacity=".55"/>
<rect x="0" y="{h - 156}" width="{w}" height="156" fill="{a.ink}" opacity=".88"/>
<rect x="0" y="{h - 156}" width="{w}" height="72" fill="url(#row3)" opacity=".55"/>
<path d="M56 {h - 76} H{w - 56}" stroke="{a.gold_deep}" stroke-width="2"/>
<text x="56" y="{h - 117}" fill="{a.cream}" font-family="DejaVu Sans, sans-serif" font-size="30" font-weight="bold" letter-spacing="4">{html.escape(a.name)}</text>
<text x="{w - 56}" y="{h - 30}" text-anchor="end" fill="{a.cream}" font-family="DejaVu Sans, sans-serif" font-size="18">© {html.escape(a.site)}</text>"""

    for n, body in enumerate((border, tile, strip), 1):
        target = out / f"frame-0{n}.svg"
        target.write_text(TEMPLATE.format(w=w, h=h, n=n, body=body), encoding="utf-8")
        print("OK", target, target.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
