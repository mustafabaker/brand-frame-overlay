---
name: brand-frame-overlay
description: Use when designing or building branded frames, borders, watermarks or rights-protection overlays for images and short slideshow videos, especially Instagram posts, or when turning a one-file SVG/HTML prototype into reusable assets. Triggers on فريم، علامة مائية، حماية حقوق الصور، سلايد شو، overlay, watermark, rights frame.
---

# Brand Frame Overlay

## Overview
Build **editable code, not flattened pixels**: one SVG/HTML file holds the photo, logo and frame; export a transparent PNG for real editors and a short MP4 slideshow. Requires no generative model, no GPU, no subscription.

## When to Use
- A client wants branded frames/watermarks over existing photos.
- Rights/attribution marks must survive reposting or cropping.
- A 5–15s Instagram slideshow must reuse one frame.
- A prototype should become a repeatable template.

Not for: photorealistic generation, legal rights transfer, or changing brand guidelines.

## Core Pattern
1. Take logo/colors/text from the **existing brand folder**; never invent brand assets.
2. Generate 3 SVG variants with `scripts/make_frame.py` — transparent, `viewBox="0 0 1080 1350"`, `direction="ltr"`.
3. Embed the logo as a data URI so each SVG is self-contained.
4. Export a transparent RGBA PNG with `scripts/render_frame.mjs`; verify center alpha = 0 and footer alpha > 0.
5. Batch-prep photos with `scripts/smart_crop.py` (faces at thirds intersections weighted by subject area, `--subject-weight EXP`, saliency fallback) — never blind center crops.
6. QA every output as a **pair** with `scripts/pair_check.py` (source vs edited): text numbers/emails/domains preserved, frame on the border, center untouched. Re-check already-visible content after each transform — that is where most failures hide.
7. Compose photos + frame and encode with `scripts/build_slideshow.py` (Pillow + ffmpeg, Ken Burns + fake lighting + crossfade).
8. **Look at the rendered output** before claiming success.

## Cinematic rules (REQUIRED for any slideshow)
Read `references/cinematography.md` before building a slideshow. The five rules:
slow Ken Burns (1.03–1.10, top-anchored) · faces on thirds, not center · fake three-point lighting as transparent gradients · fake shallow depth of field · last frame of a shot = first frame of the next (`return_last_frame`, export `last-*.png`).

AI generation models are an appendix there: they are windows, not dependencies — the skill stays code-first, free, and generated output has no copyright.

## Quick Reference
| Need | Command |
|---|---|
| 3 SVG frames | `python3 scripts/make_frame.py --logo LOGO --out DIR [--profile profiles/rawnaq.json] [--ink #0E2B27] [--gold #D8B67F] [--name RAWNAQ]` |
| Transparent PNG | `node scripts/render_frame.mjs FRAME.svg OUT.png 1080 1350` |
| Smart batch crop | `python3 scripts/smart_crop.py --photos DIR --out DIR --report crop.csv [--subject-weight 1]` |
| Paired-view QA | `python3 scripts/pair_check.py --src ORIG --dst EDITED [--frame FRAME.png]` |
| 10s cinematic slideshow | `python3 scripts/build_slideshow.py --photos DIR --names a.jpg,b.jpg --frame OUT.png --out VIDEO.mp4 [--kenburns --lighting --depth-blur --export-last-frames]` |
| Send to Telegram | `python3 ~/Documents/RawNAQ/video-tools/send-media.py FILE "caption"` |

Scripts live in `scripts/`; invoke by interpreter, never by bare path.

## Common Mistakes (these actually broke the approved test)
- `#stage svg {display:none}` beats `body[data-frame="1"] svg[...]` on specificity → use `#stage svg[data-frame="N"]` for the show rule.
- HTML `dir="rtl"` reverses SVG text and clips it → set `direction="ltr"` on every SVG root.
- Three identical screenshots → compare `sha256sum`; identical hashes mean the frame toggle never applied.
- Sending a flat PNG as "editable" → always keep the SVG source.
- Checking only the new content → re-check visible anchors after every transform (numbers and emails in text, frame border in images); `pair_check.py` automates this.
- A bottom-only frame disappears when cropped → use the tiled-watermark variant when cropping is the risk.
- `getUpdates` on a bot owned by the Hermes gateway causes `409 Conflict` → outbound-only `sendDocument`/`sendPhoto`/`sendVideo`.

## Verification (mandatory)
```sh
python3 -c "import os; from PIL import Image; im=Image.open(os.environ['PNG']); print(im.size, im.mode, im.getpixel((540,675)), im.getpixel((540,1250)))"
ffprobe -v error -select_streams v:0 -show_entries stream=codec_name,width,height,duration -of default=nw=1 VIDEO.mp4
sha256sum out/*.png
```
Then read at least two video frames visually. A frame that protects rights is a visible deterrent, **not** a legal transfer of rights.

RawNAQ defaults: `~/Documents/RawNAQ/brand-kit/assets`, colors `#0E2B27` / `#D8B67F` / `#E8D4AC` / `#AF9266`; approved example in `~/Documents/RawNAQ/frame-test-2026-12-17/`.
