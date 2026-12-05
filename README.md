# ameetfx

Video effects for vertical talking-head reels, made by **ameetbuilds**.
[ameetpandey.com](https://ameetpandey.com) · [Instagram @ameetbuilds](https://www.instagram.com/ameetbuilds)

## Quick start
```
pip install -r requirements.txt        # plus ffmpeg on PATH
python fx.py --list
python fx.py in.mp4 out.mp4 --fx "snap-zoom@1.2" --fx "word-behind@1.3+2.4 text=SHIP" --fx "signoff@14"
python preview.py in.mp4               # labelled preview of every effect -> out/previews/
```
Use it from Claude Code with the skill in `SKILL.md` (install: `powershell -File install-skill.ps1`).

## Effects
| Effect | Kind | What it does | Options |
|---|---|---|---|
| `snap-zoom` | camera | Fast punch-in that overshoots and settles, with a motion-blur smear on the snap | zoom (1.1-2, default 1.35), x, y (0-1 focus, default face or centre) |
| `slow-push` | camera | Slow cinematic push-in, eased, never past 1.2x | zoom (default 1.15), x, y |
| `shake` | camera | Hand-held impact shake that decays | amount (px at 1080, default 22) |
| `grade` | look | Colour look: ink (punchy), mono, sunset (warm), blueprint (blue duotone) | look (ink|mono|sunset|blueprint), mix (0-1) |
| `film` | look | Soft film finish: grain, vignette, gate weave, warm highlights | grain (0-1, default 0.5) |
| `hazard-tape` | overlay | Yellow and black caution tape whips across with your line on it | text, y (0-1, default 0.72), angle (default -6) |
| `shipped-stamp` | overlay | A rubber stamp slams down (SHIPPED by default) with a little shake | text, color (hex), angle (default -12), y (0-1, default 0.35) |
| `terminal` | overlay | A dark terminal card types your command, then prints a green done line | text (the command), done (result line), y (0-1, default 0.7) |
| `build-bar` | overlay | A chunky progress bar fills to 100% while the label counts, then flips to DONE | text (label, default BUILDING), y (0-1, default 0.8) |
| `counter` | overlay | Big number counts up with a label under it, ends with a pop | from, to (numbers, prefix/suffix kept: 0 -> 10K, ₹0 -> ₹45,000), text (label), y |
| `blueprint` | overlay | Blueprint mode: blue duotone, a grid draws itself in, a dimension line measures your label | text (the measured label), y (0-1, default 0.22) |
| `signoff` | overlay | ameetbuilds sign-off: handle and site slide up with a yellow underline wipe | text (handle, default @ameetbuilds), sub (default ameetpandey.com), y (0-1, default 0.86) |
| `glitch` | transition | Digital glitch hit: RGB split, sliced rows, a frame of static. Use on a cut | amount (0-1, default 0.8) |
| `flash-cut` | transition | White flash with a zoom kick, peaks mid-way. Put its middle on a cut | color (hex, default white) |
| `whip` | transition | Whip pan: a fast horizontal smear that hides a cut | dir (left|right) |
| `word-behind` | person | A giant word drops in BEHIND you (you stay in front of it) | text, color (hex, default volt yellow), y (0-1, default 0.2), font (display|serif) |
| `spotlight` | person | Room goes dark and soft, you stay bright and sharp | dim (0-1, default 0.7), blur (default 18) |
| `sticker-cut` | person | You become a sticker: white outline and shadow, on a yellow backdrop with your word | color (backdrop hex), text (optional word behind) |
| `viewfinder` | person | Camera viewfinder locks on your face: corner brackets, REC dot, timecode, tag | text (tag, default BUILDER MODE) |
| `pop-caption` | overlay | One keyword pops in big at the lower third on a yellow block, tilted a touch | text, y (0-1, default 0.7), color (block hex) |
| `lower-third` | overlay | Name card slides in from the left: name, role, yellow accent bar | text (name, default Ameet Pandey), sub (role, default builds with AI · @ameetbuilds), y (default 0.74) |
| `arrow-point` | overlay | A marker arrow draws itself toward a spot, with a handwritten-style label | x, y (0-1 target, default 0.62, 0.5), text (label), color (hex) |
| `halo` | person | A glowing rim of colour hugs your outline while the room dims a little | color (hex, default volt), glow (px at 1080, default 26) |
| `echo` | person | Ghost copies of you trail out to both sides, behind you, then fold back in | count (per side, default 2), color (tint hex) |
| `color-pop` | person | The room drains to black and white, you stay in full colour | tint (optional hex for the room) |
| `grid-room` | person | Your room becomes blueprint grid paper; you stay in front, a label sits above | text (label above, optional), color (paper hex, default blueprint blue) |
| `spark-burst` | person | Yellow sparks burst out from behind you (they pass behind your body) | count (default 140), color (hex) |
| `zoom-blur` | transition | Radial zoom-blur rush into the centre, peaks mid-way. Put its middle on a cut | x, y (0-1 centre) |
| `ticker` | overlay | A news-style ticker crawls along the bottom in yellow and black | text (items with |), y (0-1, default 0.9), speed (px/s at 1080, default 260) |
| `card-frame` | camera | Your shot shrinks into a rounded card on an ink background, handle above it | text (above, default @ameetbuilds), scale (default 0.8) |
| `chat-bubble` | overlay | An AI chat bubble pops in beside your head: typing dots, then the reply types out | text (reply), side (left|right, default right), y (0-1, default 0.2), name (default AI) |
| `code-rain` | person | Lines of code scroll up the wall behind you, softly lit in yellow | text (optional lines with |), dim (room darkening 0-1, default 0.5) |
| `headline` | overlay | Two-line headline at the top: line one slides from the left, line two (yellow) from the right | text (two lines with |), y (0-1, default 0.1) |
| `scan` | person | A scanner line sweeps down you; the part already scanned glows with a blueprint tint | color (hex, default blueprint blue), text (tag, default SCANNING) |
| `beat-pulse` | camera | The frame pulses a small zoom on every beat (set bpm to your music) | bpm (default 120), amount (default 0.05) |
| `pixel-reveal` | transition | Starts as big pixels and sharpens into the shot. Put it at the start of a cut | block (start size at 1080, default 90) |
| `letterbox` | camera | Cinematic bars slide in, with a small chapter title in the bottom bar | text (chapter title), size (bar height share, default 0.13) |
| `sticky-note` | overlay | A yellow sticky note slaps onto the frame beside your head, with tape and your note | text (use | for new lines), side (left|right), y (0-1, default 0.2) |
| `bar-chart` | overlay | A three-bar chart grows up from a dark card, values count with them | text (labels with |), values (numbers with |), title, y (0-1, default 0.72) |
| `outline-trace` | person | A neon line traces around your outline, then holds and glows | color (hex, default volt), width (px at 1080, default 8) |
| `cursor-click` | overlay | A mouse cursor glides to a button and clicks it; the button presses and ripples | text (button, default Generate), y (0-1, default 0.78), color (hex) |
| `typewriter` | overlay | Your line types out letter by letter at the lower third, with a blinking cursor | text, y (0-1, default 0.72), font (mono|serif|bold) |
| `marker-word` | overlay | A short line appears and a yellow marker swipes behind one key word | text (the line), word (the word to mark), y (0-1, default 0.74) |
| `cross-out` | overlay | A word lands, then a red line slashes through it (for myths and wrong answers) | text, color (line hex), y (0-1, default 0.13) |
| `vhs` | look | Retro tape look: colour bleed, tracking wobble, scan lines and a PLAY stamp | text (corner stamp, default PLAY) |
| `duotone` | look | Pop-art two-colour map: shadows ink, highlights yellow (or any two colours) | dark (hex), light (hex), mix (0-1) |
| `mirror` | look | Left half reflects onto the right for a symmetric, surreal look | side (left|right) |
| `spin-in` | transition | The new shot spins and zooms in from small. Put it at the start of a cut | turns (default 0.25) |
| `swipe-up` | transition | Feed-style swipe: the frame flies up and the shot snaps back in from below | - |
| `notification` | overlay | A phone-style notification drops from the top with an app name, title and line | text (message), title, app (default ameetbuilds) |
| `emoji-float` | person | Emojis float up behind you and fade (fire, rocket, sparkles by default) | text (emojis, default 🔥🚀✨), count (default 18) |
| `price-tag` | overlay | A price tag swings in on a string and settles beside you | text (price, default ₹0), sub (small line, default FREE TOOL), side (left|right), y (0-1, default 0.42) |
| `timer` | overlay | A countdown ring drains with the seconds left in the middle | from (seconds shown, default effect length), x, y (0-1, default 0.82, 0.14) |
| `quote-card` | overlay | A quote card rises at the bottom: big quote mark, your line in serif, the name under it | text (quote), name (default @ameetbuilds), y (0-1, default 0.76) |
| `bg-zoom` | person | The room pushes in and blurs while you stay put, like a dolly zoom | zoom (default 1.35), blur (default 6) |
| `neon-word` | person | A neon sign word flickers on behind you and hums with a soft glow | text, color (hex, default hot pink), y (0-1, default 0.18) |
| `wipe-compare` | look | Before/after: a white divider sweeps across with the new look on one side, labels on top | look (after: ink|mono|sunset|blueprint, default ink), text (labels with |, default BEFORE|AFTER) |
| `task-list` | overlay | A checklist card beside you ticks off one item at a time | text (items with |), title (default TODAY), ticks (effect seconds with |), side (left|right), y (0-1 top edge, default 0.03) |
| `comment-type` | overlay | A comment box types a reply and posts it; the comment pops up above | text (comment, default LINK), name (default ameetbuilds), y (0-1, default 0.8) |
| `follow-tap` | overlay | A Follow button pops up, a fingertip taps it and it flips to Following | at (effect seconds of the tap, default 0.9), x, y (0-1, default 0.5, 0.82) |
| `freeze-point` | overlay | The frame freezes with a flash, dims a little, and a marker arrow points at you with a label | text (label, default THIS GUY), x, y (0-1 target, default beside your face), color (hex) |
| `key-rain` | person | Keyboard keys rain down behind you and bounce once | text (keys with |, default CTRL|C|V|Z|ESC|ENTER|TAB|AI), count (default 26) |
| `countdown` | overlay | A flip-clock tile counts 3, 2, 1 above your head, each number punching in | from (default 3), y (0-1, default 0.12) |
| `tunnel` | camera | The frame nests inside itself again and again, slowly spinning into the middle | ratio (size of each copy, default 0.72), spin (degrees per level, default 6) |
| `cover-mag` | person | You become a magazine cover: big masthead behind your head, cover lines, issue tag | text (masthead, default BUILDER), lines (with |), issue, color (masthead hex) |
| `doodle` | overlay | Marker doodles draw themselves around you: a loop round your head, stars, a squiggle, a word | text (word, default WOW), color (hex, default volt) |
| `orbit-cards` | person | Cards (your covers, or brand tiles) circle your head: in front when low, behind when high | images (folder), count (default 8), speed (turns per second, default 0.25), size (default 1) |
| `confetti` | person | A word slams in above your head and confetti bursts out, some pieces behind you, some in front | text (default LET'S GO), count (default 160) |
| `see-through` | overlay | A colour block slams in with a giant word cut out of it, so you show through the letters | text, color (block hex, default volt), y (0-1, default 0.5) |
| `speed-surge` | camera | The camera surges in with radial motion blur while a speed readout ramps 1x to 4x and back | to (top speed, default 4), zoom (default 1.35) |
| `halftone-reveal` | transition | Your shot builds out of glowing dots, then snaps to the full picture | cell (dot spacing at 1080, default 22), color (dot tint hex, optional) |
| `glass-stat` | overlay | A frosted glass card under your chin: a line graph climbs while the number counts up | text (label), from, to (e.g. 0 and 120K), y (0-1, default 0.68) |
| `top-headline` | camera | A headline card slides down from the top and pushes your shot into the lower part | text (lines with |), mark (words to highlight), split (card share of height, default 0.34) |
| `image-wall` | person | A grid of your covers (or brand tiles) fills the wall behind you while a counter ticks up | images (folder), count (default 12), text (label, default reels shipped), to (default 365) |
| `tier-rank` | overlay | A tier list drops in and your pick flies into the S row | item (your pick, default AI), others (items with |), title (default TOOLS TIER LIST), y (0-1, default 0.68) |
| `waveform` | overlay | A dark panel above your head shows your voice as bars that move with the audio | color (hex, default volt), y (0-1, default 0.1) |
| `chrome-word` | person | A shiny chrome 3D word sits behind your head, with a light sweep across it | text (default EDIT), y (0-1, default 0.2), tint (hex, optional) |
| `silk-ribbon` | person | A flowing silk ribbon waves across the frame behind you, twisting as it goes | color (hex, default red), y (0-1, default 0.3), width (default 1) |
| `app-pop` | overlay | App-style icon tiles pop in around your head one by one and float gently | count (default 6), size (default 1) |
| `timeline-panel` | overlay | A video-editor timeline panel above your head: clips on tracks, a playhead sweeping across | y (0-1, default 0.1), text (title, default MY EDIT) |
| `paper-world` | person | Your room becomes a cut-paper world (sun, clouds, hills) and you become a paper sticker in it | outline (px at 1080, default 14) |
| `skyline` | person | A glowing line-art city skyline draws itself in behind you while the room dims | color (hex, default white), y (0-1 ground line, default 0.42) |
| `notebook` | overlay | A spiral notebook page slides in and your line writes itself in pen | text (lines with |), title, side (left|right|center), y (0-1 top, default 0.04) |
| `word-tunnel` | person | Words fly out of the distance behind your head toward the camera | text (words with |), color (hex, default white) |
| `room-swap` | person | Swap your room for another scene (an image you give, or a soft studio backdrop) with a wipe | image (file path), color (backdrop hex if no image), blur (default 0) |
| `page-fly` | person | Website pages lie on a 3D floor and stream toward the camera behind you | images (folder of screenshots, optional), speed (default 1) |
| `globe` | person | A dotted globe spins behind you and a glowing flight path arcs across it | color (dots hex, default light blue), y (0-1 centre, default 0.32) |
| `ray-burst` | person | The room goes dark, golden rays burst from behind your head, a gold word shines above with sparkles | text (default 42), color (hex, default gold) |
| `toggles` | overlay | An iPhone-style settings card flips its switches on, one row at a time | text (rows with |), ticks (effect seconds with |), y (0-1 top, default 0.05), color (on hex, default green) |
| `led-board` | person | The lights drop and an LED dot-matrix sign types itself out behind you | text (lines with |, default NO|EDITOR), color (hex, default amber), y (0-1, default 0.16) |
| `news-match` | person | Newspaper pages cut fast behind you while one word stays locked in a red box | text (the word, default BUILD), color (box hex, default red), y (0-1, default 0.18) |
| `bento` | overlay | Frosted glass bento tiles land under your chin: a donut chart, a big KPI and a mini bar chart | donut (e.g. 29%::Retention), kpi (e.g. 672K::Views), bars (e.g. 197|140|124::Top reels), y (0-1, default 0.7) |
| `step-dots` | overlay | A step tracker at the top: numbered dots joined by a line, the current step lights up | step (current, default 2), total (default 4), text (label, e.g. STEP 02), y (0-1, default 0.05) |
| `pop-frame` | camera | Your shot shrinks into a framed window on a bright colour with twinkling stars, a label above and below | color (hex, default magenta), text (above), sub (below), scale (default 0.62) |

## Layout
- `ameetfx/core.py` frame I/O through ffmpeg, easing, text, compositing, person matte and face
- `ameetfx/effects.py`, `ameetfx/effects_more.py` every effect (add one with the `@effect(...)` decorator)
- `fx.py` command line, `preview.py` previews, `SKILL.md` Claude skill

Copyright (c) 2026 Ameet Pandey (ameetbuilds). All rights reserved. See LICENSE.
