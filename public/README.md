# ameetfx: video effects skill for Claude

94 original effects for vertical talking-head reels, made by **ameetbuilds**.
[ameetpandey.com](https://ameetpandey.com) · [Instagram @ameetbuilds](https://www.instagram.com/ameetbuilds)

## How it works
1. **Add the skill** (once, see below).
2. **Upload your raw video** in the chat (or give Claude Code its path).
3. **Type the effects**, one or many, with times:
   ```
   /zoom 0:02  /word-behind 0:03-0:05 SHIP IT  /confetti 7.5 WE SHIPPED  /signoff end
   ```
   `0:03` starts an effect, `0:03-0:05` sets start and length, `end` puts it last, and words after it become its text.
   Claude shows the plan, renders a quick draft, checks it, and gives you the final video.

The full list with options is in [skills/ameetfx/EFFECTS.md](skills/ameetfx/EFFECTS.md).

## Add the skill
**Claude Code (CLI or desktop app)**
```
/plugin marketplace add OWNER/REPO
/plugin install ameetfx@ameetbuilds
```
Needs Python 3.10+ and ffmpeg (or `pip install imageio-ffmpeg`).

**Claude chat, Projects and Cowork**
1. Download `ameetfx-skill.zip` from this repo's latest release.
2. In Claude: Settings > Capabilities > Skills > Upload skill, and pick the zip. Code execution must be on.
3. Upload a video in any chat and type your effects.

## Notes
- Person-aware effects (text behind you, sticker cut-out, spotlight, halo...) use a cut-out model in `skills/ameetfx/models/`.
- Visual effects only; add music and captions in your editor.

Made by Ameet Pandey (ameetbuilds). Free to use for your own videos, not for commercial use: see LICENSE. Bundled fonts (OFL 1.1) and the MODNet cut-out model (Apache 2.0) keep their own licenses.
