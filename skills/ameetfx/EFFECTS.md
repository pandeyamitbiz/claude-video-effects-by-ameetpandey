# ameetfx effects (109)

Type them as `/name time text` (see SKILL.md). By ameetbuilds: ameetpandey.com.


## Camera moves

| Effect | What it does | Options | Default length |
|---|---|---|---|
| `/snap-zoom` | Fast punch-in that overshoots and settles, with a motion-blur smear on the snap | zoom (1.1-2, default 1.35), x, y (0-1 focus, default face or centre) | 1.2s |
| `/slow-push` | Slow cinematic push-in, eased, never past 1.2x | zoom (default 1.15), x, y | 3s |
| `/shake` | Hand-held impact shake that decays | amount (px at 1080, default 22) | 0.6s |
| `/card-frame` | Your shot shrinks into a rounded card on an ink background, handle above it | text (above, default @ameetbuilds), scale (default 0.8) | 2.5s |
| `/beat-pulse` | The frame pulses a small zoom on every beat (set bpm to your music) | bpm (default 120), amount (default 0.05) | 4s |
| `/letterbox` | Cinematic bars slide in, with a small chapter title in the bottom bar | text (chapter title), size (bar height share, default 0.13) | 3s |
| `/tunnel` | The frame nests inside itself again and again, slowly spinning into the middle | ratio (size of each copy, default 0.72), spin (degrees per level, default 6) | 2.5s |
| `/speed-surge` | The camera surges in with radial motion blur while a speed readout ramps 1x to 4x and back | to (top speed, default 4), zoom (default 1.35) | 1.6s |
| `/top-headline` | A headline card slides down from the top and pushes your shot into the lower part | text (lines with |), mark (words to highlight), split (card share of height, default 0.34) | 3s |
| `/pop-frame` | Your shot shrinks into a framed window on a bright colour with twinkling stars, a label above and below | color (hex, default magenta), text (above), sub (below), scale (default 0.62) | 3s |
| `/projector` | The room goes dark and your shot becomes a flickering projection on the wall, with a dusty light beam | scale (picture size 0-1, default 0.72) | 3s |

## Looks

| Effect | What it does | Options | Default length |
|---|---|---|---|
| `/grade` | Colour look: ink (punchy), mono, sunset (warm), blueprint (blue duotone) | look (ink|mono|sunset|blueprint), mix (0-1) | 3s |
| `/film` | Soft film finish: grain, vignette, gate weave, warm highlights | grain (0-1, default 0.5) | 3s |
| `/vhs` | Retro tape look: colour bleed, tracking wobble, scan lines and a PLAY stamp | text (corner stamp, default PLAY) | 3s |
| `/duotone` | Pop-art two-colour map: shadows ink, highlights yellow (or any two colours) | dark (hex), light (hex), mix (0-1) | 2.5s |
| `/mirror` | Left half reflects onto the right for a symmetric, surreal look | side (left|right) | 2s |
| `/wipe-compare` | Before/after: a white divider sweeps across with the new look on one side, labels on top | look (after: ink|mono|sunset|blueprint, default ink), text (labels with |, default BEFORE|AFTER) | 2.6s |
| `/ascii-cam` | The whole shot is redrawn as glowing text characters on black, like a terminal camera | color (hex, default green; 'src' keeps the video colours), cell (px at 1080, default 14) | 2s |
| `/riso-print` | Two-ink risograph print: pink and blue halftone dots, slightly off-register, on grainy paper | ink1 (hex, default pink), ink2 (hex, default blue), dots (px at 1080, default 9) | 2s |
| `/banknote` | Line-engraving like a currency note: wavy ink lines shade you, cream paper, ornate border and title | text (title, default ONE CLIP), value (corner number, default 1), ink (hex, default dark green) | 2s |
| `/retro-game` | You enter an 8-bit game: pixelated shot, chunky colours, ground blocks, spinning coins and a score | text (score label, default SCORE), block (px at 1080, default 9) | 3s |
| `/color-pick` | An eyedropper taps a spot, then the whole frame floods with that colour from the tap point, with a hex swatch | color (hex to force; default the colour under the tap), x, y (tap point 0-1, default 0.5, 0.55) | 2.5s |
| `/film-strip` | A contact sheet of your clip on film: nine frames from the last seconds, one circled in red, two crossed out | pick (which frame is circled 1-9, default 5) | 3s |

## Overlays

| Effect | What it does | Options | Default length |
|---|---|---|---|
| `/hazard-tape` | Yellow and black caution tape whips across with your line on it | text, y (0-1, default 0.72), angle (default -6) | 2.2s |
| `/shipped-stamp` | A rubber stamp slams down (SHIPPED by default) with a little shake | text, color (hex), angle (default -12), y (0-1, default 0.35) | 1.6s |
| `/terminal` | A dark terminal card types your command, then prints a green done line | text (the command), done (result line), y (0-1, default 0.7) | 3s |
| `/build-bar` | A chunky progress bar fills to 100% while the label counts, then flips to DONE | text (label, default BUILDING), y (0-1, default 0.8) | 2.5s |
| `/counter` | Big number counts up with a label under it, ends with a pop | from, to (numbers, prefix/suffix kept: 0 -> 10K, ₹0 -> ₹45,000), text (label), y | 2.2s |
| `/blueprint` | Blueprint mode: blue duotone, a grid draws itself in, a dimension line measures your label | text (the measured label), y (0-1, default 0.22) | 2.8s |
| `/signoff` | ameetbuilds sign-off: handle and site slide up with a yellow underline wipe | text (handle, default @ameetbuilds), sub (default ameetpandey.com), y (0-1, default 0.86) | 2.5s |
| `/pop-caption` | One keyword pops in big at the lower third on a yellow block, tilted a touch | text, y (0-1, default 0.7), color (block hex) | 1.4s |
| `/lower-third` | Name card slides in from the left: name, role, yellow accent bar | text (name, default Ameet Pandey), sub (role, default builds with AI · @ameetbuilds), y (default 0.74) | 3s |
| `/arrow-point` | A marker arrow draws itself toward a spot, with a handwritten-style label | x, y (0-1 target, default 0.62, 0.5), text (label), color (hex) | 2.2s |
| `/ticker` | A news-style ticker crawls along the bottom in yellow and black | text (items with |), y (0-1, default 0.9), speed (px/s at 1080, default 260) | 4s |
| `/chat-bubble` | An AI chat bubble pops in beside your head: typing dots, then the reply types out | text (reply), side (left|right, default right), y (0-1, default 0.2), name (default AI) | 3s |
| `/headline` | Two-line headline at the top: line one slides from the left, line two (yellow) from the right | text (two lines with |), y (0-1, default 0.1) | 2.8s |
| `/sticky-note` | A yellow sticky note slaps onto the frame beside your head, with tape and your note | text (use | for new lines), side (left|right), y (0-1, default 0.2) | 2.8s |
| `/bar-chart` | A three-bar chart grows up from a dark card, values count with them | text (labels with |), values (numbers with |), title, y (0-1, default 0.72) | 3s |
| `/cursor-click` | A mouse cursor glides to a button and clicks it; the button presses and ripples | text (button, default Generate), y (0-1, default 0.78), color (hex) | 2.4s |
| `/typewriter` | Your line types out letter by letter at the lower third, with a blinking cursor | text, y (0-1, default 0.72), font (mono|serif|bold) | 3s |
| `/marker-word` | A short line appears and a yellow marker swipes behind one key word | text (the line), word (the word to mark), y (0-1, default 0.74) | 2.6s |
| `/cross-out` | A word lands, then a red line slashes through it (for myths and wrong answers) | text, color (line hex), y (0-1, default 0.13) | 2s |
| `/notification` | A phone-style notification drops from the top with an app name, title and line | text (message), title, app (default ameetbuilds) | 2.8s |
| `/price-tag` | A price tag swings in on a string and settles beside you | text (price, default ₹0), sub (small line, default FREE TOOL), side (left|right), y (0-1, default 0.42) | 2.6s |
| `/timer` | A countdown ring drains with the seconds left in the middle | from (seconds shown, default effect length), x, y (0-1, default 0.82, 0.14) | 5s |
| `/quote-card` | A quote card rises at the bottom: big quote mark, your line in serif, the name under it | text (quote), name (default @ameetbuilds), y (0-1, default 0.76) | 3.5s |
| `/task-list` | A checklist card beside you ticks off one item at a time | text (items with |), title (default TODAY), ticks (effect seconds with |), side (left|right), y (0-1 top edge, default 0.03) | 4s |
| `/comment-type` | A comment box types a reply and posts it; the comment pops up above | text (comment, default LINK), name (default ameetbuilds), y (0-1, default 0.8) | 3s |
| `/follow-tap` | A Follow button pops up, a fingertip taps it and it flips to Following | at (effect seconds of the tap, default 0.9), x, y (0-1, default 0.5, 0.82) | 2.2s |
| `/freeze-point` | The frame freezes with a flash, dims a little, and a marker arrow points at you with a label | text (label, default THIS GUY), x, y (0-1 target, default beside your face), color (hex) | 2s |
| `/countdown` | A flip-clock tile counts 3, 2, 1 above your head, each number punching in | from (default 3), y (0-1, default 0.12) | 3s |
| `/doodle` | Marker doodles draw themselves around you: a loop round your head, stars, a squiggle, a word | text (word, default WOW), color (hex, default volt) | 2.5s |
| `/see-through` | A colour block slams in with a giant word cut out of it, so you show through the letters | text, color (block hex, default volt), y (0-1, default 0.5) | 2s |
| `/glass-stat` | A frosted glass card under your chin: a line graph climbs while the number counts up | text (label), from, to (e.g. 0 and 120K), y (0-1, default 0.68) | 3s |
| `/tier-rank` | A tier list drops in and your pick flies into the S row | item (your pick, default AI), others (items with |), title (default TOOLS TIER LIST), y (0-1, default 0.68) | 3.2s |
| `/waveform` | A dark panel above your head shows your voice as bars that move with the audio | color (hex, default volt), y (0-1, default 0.1) | 3s |
| `/app-pop` | App-style icon tiles pop in around your head one by one and float gently | count (default 6), size (default 1) | 3s |
| `/timeline-panel` | A video-editor timeline panel above your head: clips on tracks, a playhead sweeping across | y (0-1, default 0.1), text (title, default MY EDIT) | 3s |
| `/notebook` | A spiral notebook page slides in and your line writes itself in pen | text (lines with |), title, side (left|right|center), y (0-1 top, default 0.04) | 3.5s |
| `/toggles` | An iPhone-style settings card flips its switches on, one row at a time | text (rows with |), ticks (effect seconds with |), y (0-1 top, default 0.05), color (on hex, default green) | 3s |
| `/bento` | Frosted glass bento tiles land under your chin: a donut chart, a big KPI and a mini bar chart | donut (e.g. 29%::Retention), kpi (e.g. 672K::Views), bars (e.g. 197|140|124::Top reels), y (0-1, default 0.7) | 3s |
| `/step-dots` | A step tracker at the top: numbered dots joined by a line, the current step lights up | step (current, default 2), total (default 4), text (label, e.g. STEP 02), y (0-1, default 0.05) | 3s |
| `/sticker-drop` | Word stickers drop in from the top, bounce and pile up around you at different angles | text (words with |) | 3s |
| `/uninstall-bar` | An 'Uninstalling' card fills its progress bar while the whole frame breaks into pixels and colour glitches | text (what is uninstalling, default editing apps), y (0-1, default 0.08) | 2s |
| `/unlock-badge` | A game-style 'achievement unlocked' toast slides down with a gold trophy and sparkles | text (default New skill unlocked), sub (small caps line, default ACHIEVEMENT UNLOCKED), y (0-1, default 0.06) | 2.5s |
| `/prompt-box` | A chat prompt bar types your command while the room behind you blurs; the send button pulses when done | text (the prompt, default /effects make me pop), y (0-1, default 0.06) | 3s |

## Transitions

| Effect | What it does | Options | Default length |
|---|---|---|---|
| `/glitch` | Digital glitch hit: RGB split, sliced rows, a frame of static. Use on a cut | amount (0-1, default 0.8) | 0.5s |
| `/flash-cut` | White flash with a zoom kick, peaks mid-way. Put its middle on a cut | color (hex, default white) | 0.4s |
| `/whip` | Whip pan: a fast horizontal smear that hides a cut | dir (left|right) | 0.35s |
| `/zoom-blur` | Radial zoom-blur rush into the centre, peaks mid-way. Put its middle on a cut | x, y (0-1 centre) | 0.45s |
| `/pixel-reveal` | Starts as big pixels and sharpens into the shot. Put it at the start of a cut | block (start size at 1080, default 90) | 0.7s |
| `/spin-in` | The new shot spins and zooms in from small. Put it at the start of a cut | turns (default 0.25) | 0.5s |
| `/swipe-up` | Feed-style swipe: the frame flies up and the shot snaps back in from below | - | 0.45s |
| `/halftone-reveal` | Your shot builds out of glowing dots, then snaps to the full picture | cell (dot spacing at 1080, default 22), color (dot tint hex, optional) | 1.4s |

## Person-aware (cut-out of you)

| Effect | What it does | Options | Default length |
|---|---|---|---|
| `/word-behind` | A giant word drops in BEHIND you (you stay in front of it) | text, color (hex, default volt yellow), y (0-1, default 0.2), font (display|serif) | 2.5s |
| `/spotlight` | Room goes dark and soft, you stay bright and sharp | dim (0-1, default 0.7), blur (default 18) | 2.5s |
| `/sticker-cut` | You become a sticker: white outline and shadow, on a yellow backdrop with your word | color (backdrop hex), text (optional word behind) | 2.5s |
| `/viewfinder` | Camera viewfinder locks on your face: corner brackets, REC dot, timecode, tag | text (tag, default BUILDER MODE) | 2.5s |
| `/halo` | A glowing rim of colour hugs your outline while the room dims a little | color (hex, default volt), glow (px at 1080, default 26) | 2.5s |
| `/echo` | Ghost copies of you trail out to both sides, behind you, then fold back in | count (per side, default 2), color (tint hex) | 2s |
| `/color-pop` | The room drains to black and white, you stay in full colour | tint (optional hex for the room) | 2.5s |
| `/grid-room` | Your room becomes blueprint grid paper; you stay in front, a label sits above | text (label above, optional), color (paper hex, default blueprint blue) | 2.8s |
| `/spark-burst` | Yellow sparks burst out from behind you (they pass behind your body) | count (default 140), color (hex) | 1.6s |
| `/code-rain` | Lines of code scroll up the wall behind you, softly lit in yellow | text (optional lines with |), dim (room darkening 0-1, default 0.5) | 3s |
| `/scan` | A scanner line sweeps down you; the part already scanned glows with a blueprint tint | color (hex, default blueprint blue), text (tag, default SCANNING) | 2.2s |
| `/outline-trace` | A neon line traces around your outline, then holds and glows | color (hex, default volt), width (px at 1080, default 8) | 2.5s |
| `/emoji-float` | Emojis float up behind you and fade (fire, rocket, sparkles by default) | text (emojis, default 🔥🚀✨), count (default 18) | 3s |
| `/bg-zoom` | The room pushes in and blurs while you stay put, like a dolly zoom | zoom (default 1.35), blur (default 6) | 2.5s |
| `/neon-word` | A neon sign word flickers on behind you and hums with a soft glow | text, color (hex, default hot pink), y (0-1, default 0.18) | 3s |
| `/key-rain` | Keyboard keys rain down behind you and bounce once | text (keys with |, default CTRL|C|V|Z|ESC|ENTER|TAB|AI), count (default 26) | 3s |
| `/cover-mag` | You become a magazine cover: big masthead behind your head, cover lines, issue tag | text (masthead, default BUILDER), lines (with |), issue, color (masthead hex) | 3s |
| `/orbit-cards` | Cards (your covers, or brand tiles) circle your head: in front when low, behind when high | images (folder), count (default 8), speed (turns per second, default 0.25), size (default 1) | 4s |
| `/confetti` | A word slams in above your head and confetti bursts out, some pieces behind you, some in front | text (default LET'S GO), count (default 160) | 2.5s |
| `/image-wall` | A grid of your covers (or brand tiles) fills the wall behind you while a counter ticks up | images (folder), count (default 12), text (label, default reels shipped), to (default 365) | 3s |
| `/chrome-word` | A shiny chrome 3D word sits behind your head, with a light sweep across it | text (default EDIT), y (0-1, default 0.2), tint (hex, optional) | 3s |
| `/silk-ribbon` | A flowing silk ribbon waves across the frame behind you, twisting as it goes | color (hex, default red), y (0-1, default 0.3), width (default 1) | 3s |
| `/paper-world` | Your room becomes a cut-paper world (sun, clouds, hills) and you become a paper sticker in it | outline (px at 1080, default 14) | 3s |
| `/skyline` | A glowing line-art city skyline draws itself in behind you while the room dims | color (hex, default white), y (0-1 ground line, default 0.42) | 3s |
| `/word-tunnel` | Words fly out of the distance behind your head toward the camera | text (words with |), color (hex, default white) | 3s |
| `/room-swap` | Swap your room for another scene (an image you give, or a soft studio backdrop) with a wipe | image (file path), color (backdrop hex if no image), blur (default 0) | 3s |
| `/page-fly` | Website pages lie on a 3D floor and stream toward the camera behind you | images (folder of screenshots, optional), speed (default 1) | 3s |
| `/globe` | A dotted globe spins behind you and a glowing flight path arcs across it | color (dots hex, default light blue), y (0-1 centre, default 0.32) | 3.5s |
| `/ray-burst` | The room goes dark, golden rays burst from behind your head, a gold word shines above with sparkles | text (default 42), color (hex, default gold) | 3s |
| `/led-board` | The lights drop and an LED dot-matrix sign types itself out behind you | text (lines with |, default NO|EDITOR), color (hex, default amber), y (0-1, default 0.16) | 3s |
| `/news-match` | Newspaper pages cut fast behind you while one word stays locked in a red box | text (the word, default BUILD), color (box hex, default red), y (0-1, default 0.18) | 2.5s |
| `/scope-screen` | Your room turns into a dark green CRT grid and a glowing graph line draws up behind you | text (value label, default +128%), color (hex, default phosphor green) | 3s |
| `/frame-pop` | Cream paper page, your shot sits in a photo frame and your head breaks out over its top edge | text (caption under the frame, default made in one clip), color (paper hex) | 3s |
| `/pastel-pop` | Your room becomes a soft pastel backdrop with a giant word behind you; you get a light, airy grade | text (default PASTEL), color (backdrop hex, default lavender) | 3s |
| `/sketch-board` | Your room becomes a whiteboard and a hand-drawn flow (boxes and arrows) sketches itself behind you | text (box labels with |, default RAW CLIP|CLAUDE|REEL) | 3.5s |
