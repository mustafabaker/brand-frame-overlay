# brand-frame-overlay

مهارة مستقلة لتصميم فريمات العلامة التجارية وعلامات الحقوق فوق الصور، وإنتاج فيديو slideshow قصير من ملفات SVG قابلة للتحرير. لا تحتاج موديلاً محلياً ولا GPU ولا اشتراكاً.

A standalone skill for building editable branded frames, rights/watermark overlays for images, and short crossfaded slideshow videos. Everything is generated as structured SVG/HTML code, then exported to transparent PNG and H.264 video.

## Why this exists

Social images get reused and cropped. A visible, editable frame makes attribution obvious and reproducible: one SVG source, one transparent PNG for editors, and one short video for feeds. The whole pipeline runs offline with tools already present on the machine — no image model, no download, no paid API.

## Features

- Three frame variants from one logo: border + corners, tiled watermark, minimal footer strip.
- Self-contained SVGs: the logo is embedded as a data URI, so each file travels alone.
- 1080×1350 (Instagram 4:5) by default; width and height are arguments.
- Transparent RGBA export verified by alpha sampling, not by assumption.
- Smart batch crop: faces detected and placed on the thirds lines (never a blind center crop), subject-weighted by face area (`--subject-weight`), saliency fallback, safety margins, CSV report.
- Paired-view QA: compare source vs edited (images and text) — output size, transform applied, frame on border with center untouched; numbers, emails and domains preserved across drafts and translations.
- Brand profiles: one frozen base system, per-client head swapped by JSON profile (`--profile`) with no code edits.
- Cinematic 10-second slideshow: slow Ken Burns (1.03–1.10, top-anchored so faces are not cropped), fake three-point lighting and shallow depth of field as transparent gradients, crossfade, optional last-frame exports for identity chaining.
- Every visual value is an argument: brand name, subtitle, domain, handle, year, and four colors.
- Built-in checks for the two failures that broke early prototypes: CSS specificity and RTL text reversal.

## Repository layout

```text
SKILL.md                         skill instructions and quick reference
references/cinematography.md     cinematic rules, shot/movement tables, AI-model appendix
scripts/make_frame.py            generate three editable SVG frames
scripts/render_frame.mjs         render an SVG to a transparent PNG
scripts/smart_crop.py            batch crop photos with thirds placement
scripts/pair_check.py            paired-view QA for images and text
profiles/                        brand profiles (rawnaq.json, example.json)
scripts/build_slideshow.py       cinematic slideshow (Ken Burns + lighting + depth)
README.md                        this document
```

## Install

Copy the directory into your agent skills folder, then re-index your skill catalogue:

```sh
cp -R brand-frame-overlay ~/.agents/skills/
~/.config/opencode/bin/skills-index
```

The skill is advertised through its `description` field; agents load it automatically for frame, watermark, rights-overlay, and short slideshow requests.

## Quick start

```sh
# 1. three SVG frames from your logo
python3 scripts/make_frame.py --logo LOGO.png --out frames \
  --name "ACME EVENTS" --sub "OPS · RIYADH" \
  --site "example.com" --handle "@example" --year 2027

# 2. transparent PNG of the preferred frame
node scripts/render_frame.mjs frames/frame-01.svg out/frame.png 1080 1350

# 3. smart-crop the raw photos (faces on thirds lines)
python3 scripts/smart_crop.py --photos PHOTO_DIR --out cropped --report crop.csv

# 4. cinematic ten-second slideshow
python3 scripts/build_slideshow.py --photos cropped \
  --names a.jpg,b.jpg,c.jpg,d.jpg,e.jpg \
  --frame out/frame.png --out out/slideshow.mp4 \
  --lighting --depth-blur --export-last-frames
```

Override brand colors with `--ink`, `--gold`, `--gold-deep`, and `--cream`. Change duration, frame rate, and crossfade with `--seconds`, `--fps`, and `--fade`; disable Ken Burns with `--no-kenburns`.

## Cinematic rules

The slideshow follows the rules in `references/cinematography.md`, sourced from standard cinematography practice: slow top-anchored Ken Burns so faces are never cropped, subjects on thirds intersections, fake three-point lighting and depth of field as transparent gradients, and last-frame chaining for identity continuity. AI generation models are documented there as windows, not dependencies: the pipeline stays code-first, offline and free, and generated content carries no copyright.

## Output contract

| Artifact | Expected result |
|---|---|
| `frame-01.svg` … `frame-03.svg` | `viewBox="0 0 1080 1350"`, `direction="ltr"`, embedded logo, transparent background |
| `out/frame.png` | RGBA, center pixel alpha 0, footer pixel alpha > 0 |
| `out/slideshow.mp4` | H.264, 1080×1350, requested duration, visible frame in every shot |

## Verification

```sh
png=out/frame.png
PNG="$png" python3 -c "import os; from PIL import Image; im=Image.open(os.environ['PNG']); print(im.size, im.mode, im.getpixel((540,675)), im.getpixel((540,1250)))"
ffprobe -v error -select_streams v:0 -show_entries stream=codec_name,width,height,duration -of default=nw=1 out/slideshow.mp4
sha256sum frames/*.svg
```

Read at least two extracted video frames visually. Different hashes across variants prove the frame toggle actually applied; identical hashes mean it did not.

## Requirements

- Python 3 with Pillow
- Node.js with `playwright-core` and a local Chromium/Chrome binary
- `ffmpeg` with `libx264`
- No generative model, no GPU, no account, no subscription

## Non-goals

- Photorealistic image or audio generation.
- Legal transfer or enforcement of rights. The frame is a visible deterrent and attribution mark, not a license or a legal claim.
- Replacing an existing brand guideline or identity system.

## Rights

All rights reserved by the repository owner. No license is granted by this repository; no third-party code, assets, or attribution notices are included.
