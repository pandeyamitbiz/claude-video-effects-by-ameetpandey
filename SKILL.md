---
name: ameetfx
description: ameetbuilds video effects for vertical talking-head reels (94 effects). Use when the user uploads or points to a video and asks for effects, or types effect commands like "/zoom 0:02 /word-behind 0:03-0:05 SHIP /signoff end". Covers punch-ins, colour looks, text behind the speaker, sticker cut-outs, spotlight, captions, lower-thirds, counters, charts, checklists, comment/follow/notification overlays, confetti, glitch/flash/whip/zoom transitions and the @ameetbuilds sign-off, plus chrome 3D words, LED signs, globes, paper worlds, room swaps, bento stats and more. Also for "ameetfx", "add effects", "make it pop".
---

# ameetfx by ameetbuilds

Original effects library by Ameet Pandey (ameetpandey.com, instagram.com/ameetbuilds).
Scripts sit next to this file: `fx.py` (render), `ameetfx/` (engine), `EFFECTS.md` (every effect and option).

## 0. Setup (first use in a session)
Run from this skill's folder:
```
python -c "import numpy, cv2, PIL" || pip install numpy opencv-python-headless pillow
python -c "import shutil,sys; sys.exit(0 if shutil.which('ffmpeg') else 1)" || pip install imageio-ffmpeg
```
- Person effects (text behind the speaker, sticker, spotlight, halo, confetti behind you...) use the bundled `models/modnet.onnx`.
  Without it they fall back to a soft centre shape: tell the user once.
- Fonts come from `fonts/` first, then system fonts.

## 1. Get the video
- Use the file the user uploaded (claude.ai and Cowork: the uploads folder, e.g. `/mnt/user-data/uploads/`) or the path they gave.
- Vertical 9:16 talking-head clips work best. Output keeps the input size and audio.

## 2. Read the effect list
The user writes effects like chat commands. Pass their words straight to `--plan`:
```
/zoom 0:02  /word-behind 0:03-0:05 SHIP IT  /confetti 7.5 text="WE SHIPPED"  /signoff end
```
- `/name` = effect. Short names work: zoom, punch, stamp, tape, behind, sticker, outro, 321, checklist, follow, before-after.
- `0:03`, `3`, `3.2s` = start; `0:03-0:05` = start and length; `start` / `end` = first or last seconds.
- Words after the effect become its text; `key=value` sets any other option (see `EFFECTS.md`).
- No time given: the effect follows the previous one.
- A moment instead of a time ("when I say ship"): find it in a transcript (any local speech-to-text you have) or ask for the time.
- Effects asked for without names: suggest 3 to 5 from `EFFECTS.md` that fit, with times, and confirm.

## 3. Plan, draft, check, render
```
python fx.py IN.mp4 --plan "<the user's effect list>" --dry-run     # show the plan back to the user
python fx.py IN.mp4 OUT_draft.mp4 --width 540 --plan "<...>"         # quick draft
python fx.py IN.mp4 OUT.mp4 --plan "<...>"                           # final, full size
```
- Unknown names fail with a suggestion; fix and rerun.
- Check the draft: grab a frame from the middle of each effect (cv2, or ffmpeg `-ss T -frames:v 1`) and look.
  Text must not cover the face; keep important things out of the bottom 15% and right 12% (Instagram buttons).
- Long videos: `--from` / `--to` render one slice while iterating.
- Deliver the final file (claude.ai and Cowork: the outputs folder, e.g. `/mnt/user-data/outputs/`) and list what was applied.

## Rules
- Camera effects (zoom, push, shake, tunnel...) run first automatically; overlays draw on top.
- Zoom stays at 2x or less. One loud effect at a time; leave a few seconds between overlays.
- Visual effects only: sound and captions are separate jobs.
- Keep the credit: the sign-off defaults to @ameetbuilds / ameetpandey.com.
