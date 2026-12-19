# Cinematic & Photography Reference

Source: Wikipedia (Cinematography, Photographic composition, Ken Burns effect) + 2026 model trackers (Seedance, AI Reformation, Dreamina). Scope: what applies to one-file branded frames and short slideshows — nothing more.

## The five rules

1. **Ken Burns is slow.** Zoom 1.03→1.10 max, cubic ease, anchored near the top (`transformOrigin 50% 15%`) so faces are never cropped by the zoom. Pan alternates direction per shot.
2. **Thirds, not center.** Faces sit at a 3×3 intersection, not the frame center. Crop windows snap the subject to the 1/3 or 2/3 line with a safety margin.
3. **Fake three-point lighting.** Key = soft diagonal lightening; fill = lifted shadows; back = warm halo behind the subject. Implement as transparent gradients, never baked pixel edits.
4. **Fake depth of field.** Shallow-DoF feel = blurred top/bottom edges with a sharp center band (simulates f/1.8–2.8 close-ups).
5. **Identity continuity.** The last frame of a shot is the first frame of the next (`return_last_frame` pattern, from Seedance). Export `last-*.png` for chaining.

## Camera movement cheat sheet

| Move | Effect | Use |
|---|---|---|
| Pan (fixed, horizontal) | Scan the scene | Venues, crowds |
| Tilt (fixed, vertical) | Look up/down | Stage, tall setups |
| Dolly (toward/away) | Intimacy | Service close-ups |
| Tracking (lateral) | Follow a subject | Staff at work |
| Crane/jib (lift) | Grand reveal | Event establishing |

## Shot sizes

| Shot | Lens feel | Use |
|---|---|---|
| Wide / establishing | deep DoF, everything sharp | Venue first shot |
| Medium | f/2.8–f/4 | Team, coordination |
| Close-up | 85–135mm, f/1.8–2.8, blurred background | Faces, service details |

## AI generation models — appendix (limits & windows)

The skill stays code-first: no local models, no paid subscriptions. These are windows, not dependencies.

| Model | Kind | Raw-input handling | Notes |
|---|---|---|---|
| Seedance 2.5 | video | first-frame / first-last-frame / omni reference (image+video+audio), video editing & extension, return_last_frame | hosted, watermark option |
| Grok Imagine Video 1.5 | video | text + image-to-video, 1–15 s | API $0.02–0.25/s |
| Hailuo (MiniMax H3) | video | 4–15 s, 2K, native audio | open weights + API |
| Veo 3.1 | video | 8 s extendable to 148 s | Gemini API preview retired 2026-10 → Omni Flash |
| FLUX.2 [klein] 4B | image | multi-reference editing | Apache-2.0, local ComfyUI — needs a GPU host |
| Seedream 5.0 Pro | image | reference + controlled edit | hosted default for creation |
| Ideogram Vector | vector | prompt → editable SVG | nearest to this skill's core |

Hard rules:
- AI-generated output has **no copyright** (US district court 2023; Supreme Court declined 2026). Generated frames protect nothing; real photos + our SVG frames do.
- Small lettering, exact layouts and brand identity from generators need manual finishing — the frame's text and logo are always drawn SVG, never generated.

## Transfer to practice (from 360-JEPA, without the model)

The panoramic encoder itself does not transfer — it needs a GPU and only reads images. Four of its lessons do, at zero GPU cost:

1. **Free paired supervision.** 360-JEPA gets labels from two views of one scene. Do the same with your own pairs: original vs cropped, Arabic vs English draft, draft vs sent. Compare the pair (`pair_check.py`) instead of eyeballing one file.
2. **Re-check visible rays.** Its own ablation found predicting already-visible content across views drives most of the gain. After every transform (crop, export, translate), re-verify what was already visible: numbers, emails, logo, frame border.
3. **Freeze the base, swap the head.** Its encoder stays frozen; only a small head adapts per task. Keep the frame system frozen and swap only the brand profile (`profiles/*.json` via `--profile`) per client.
4. **Weight by subject, not pixels.** It weights loss by solid angle, not grid cells. Weight crop centers by face area (`--subject-weight` exponent), not by frame pixels.
