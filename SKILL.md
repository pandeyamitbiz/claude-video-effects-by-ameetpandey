---
name: ameetfx
description: ameetbuilds video effects for vertical talking-head reels - snap zooms, colour looks, hazard tape, shipped stamp, terminal card, build bar, counters, blueprint mode, glitch/flash/whip transitions, a big word behind the speaker, spotlight, sticker cut-out, face viewfinder, keyword pop captions, name lower-third, marker arrows, glow halo, echo clones, colour pop, blueprint room, spark burst, zoom-blur, news ticker, card frame, AI chat bubble, code rain, two-line headline, scanner sweep, beat pulse, pixel reveal, letterbox chapters, sticky note, bar chart, neon outline trace, cursor click, typewriter text, marker highlight, cross-out, VHS, duotone, mirror, spin-in and swipe-up transitions, phone notification, floating emojis, price tag, countdown timer, quote card, dolly-style background zoom, neon word, before/after wipe, checklist, comment typing, follow tap, freeze + arrow, key rain, 3-2-1 countdown, tunnel, magazine cover, doodles, orbiting cards, confetti, see-through text, speed surge, halftone reveal, glass stat card, top headline split, image wall, tier list, voice waveform and the @ameetbuilds sign-off. Use when the user wants to add an effect, punch-in, overlay, transition or sign-off to a reel or short, or says "ameetfx", "add effects", "make it pop".
---

# ameetfx (by ameetbuilds)

Original effects library by Ameet Pandey: ameetpandey.com, instagram.com/ameetbuilds.
Engine: Python (numpy, opencv-python, pillow) + ffmpeg. Code lives next to this file.

## 1. Check the setup (once per machine)
- `ffmpeg -version` works, and `python -c "import numpy, cv2, PIL"` works. If not: `pip install -r requirements.txt`.
- Person effects need a matte model: `modnet.onnx` in `models/`, or the Edits AI copy in `%APPDATA%\Edits AI\cutout\`, or a path in `AMEETFX_MATTE`. Without it they fall back to a soft centre shape: say so.
- Face tracking uses `models/yunet.onnx` if present, else the matte's head position.

## 2. Plan the edit
1. Get the video path and what the user wants (or suggest: hook = `snap-zoom` + `word-behind`, a list = `counter`/`build-bar`, cuts = `whip`/`flash-cut`, end = `signoff`).
2. Find the times. If the user names a word, get word timings with a local transcript (use the local-whisper or ffmpeg skill) and start the effect 0.05s before the word.
3. See every effect and its options: `python fx.py --list`.

## 3. Draft, check, render
```
python fx.py IN.mp4 out/draft.mp4 --width 540 --fx "snap-zoom@1.2" --fx "word-behind@1.3+2.4 text=SHIP"
```
- `--fx "NAME@START[+DUR] key=value ..."`, repeat for more. Quote values with spaces: `text="SHIP IT"`.
- `--from/--to` renders only a slice while iterating.
- Check frames before the full render: `ffmpeg -ss <t> -i out/draft.mp4 -frames:v 1 out/check.jpg`, then look at it. Text must not cover the face or sit under the Instagram UI (bottom 15%, right 12%).
- Final: same command without `--width`. Audio is copied from the input.

## Images
Effects with an `images` option (orbit-cards, image-wall) take a folder of the user's covers or screenshots; without it they use brand tiles.

## Rules
- Effects run in the order given. Put camera effects (`snap-zoom`, `slow-push`, `shake`) first.
- Zoom stays at 2x or less so the video stays sharp.
- One loud effect at a time; keep a gap of a few seconds between overlays.
- This adds visuals only. Sound and captions are separate.
- Credits stay: @ameetbuilds / ameetpandey.com in the sign-off default and this file.
