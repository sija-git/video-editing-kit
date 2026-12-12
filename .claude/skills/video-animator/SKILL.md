---
name: video-animator
description: The animator role for Instagram reels, YouTube Shorts and long-form YouTube. Designs any visual the video needs in Figma and/or code (title cards, number reveals, lists, comparisons, diagrams, logos/tool cards, lower thirds, chapter cards, end screens, thumbnails, captions, motion graphics) and animates it with Remotion (React) into a clip for Descript or into the Remotion-assembled video. Use for "make a graphic/animation for...", "motion graphics", "lower third", "chapter card", "end screen", "animate this number", or stage 4 of video-director.
---
# Reel animator (Figma + Remotion)

Design in Figma when a graphic needs real design work (layout, icons, logos). Animate in **Remotion** (`remotion/`, React; see `remotion/README.md`), the default motion engine. `tools/animate.py` is a no-Node fallback that takes the same spec. The clip then goes into Descript as a layer, or straight into the Remotion `Reel` assembly.

## 0. Before touching Figma
- Load the Figma skill first. This is mandatory per the Figma MCP: invoke `/figma-use`, or read `skill://figma/figma-use/SKILL.md` via ReadMcpResourceTool. Load Figma tools with ToolSearch (`+Figma`). Check `whoami`.
- Read `STYLE.md` and the beat sheet in `edit/<slug>/plan.md`. Each graphic answers one beat: what's said, for how long (from `words_cut.tsv`), and whether it's full screen or an overlay (face stays visible).

## 1. Decide what to make
Use motion graphics only where a picture explains faster than the face:
- **numbers** ($250, 14-day, 5.1%) → count-up reveal
- **lists** ("3 tools") → items popping in on each spoken item
- **comparisons** (before/after, A vs B) → split card
- **process** (A → B → C) → arrows drawing in
- **tool/brand** → logo card with one-line role
Not for things the caption already says. Max ~1 graphic per 6-8 s.

## 2. Design in Figma
- One Figma file per reel (`create_new_file` → "Reel <slug> - graphics"), one page per graphic. Frames are **1080x1920**. Draw a safe-zone guide layer (bottom 18%, right 12%, top band where the header sits) and hide it before export.
- Tokens: the fonts and colours from `STYLE.md` (the code defaults live in `remotion/src/theme.ts`), dark panels 60-65% with radius 24-40. Huge type (min 56 px for any word that must be read), max ~7 words per card.
- **Overlay graphics**: transparent frame background. **Full-screen cards**: black or blurred-face background.
- **Build for animation**: each element that moves separately is its own top-level layer, named `L1_title`, `L2_number`... (order = entry order). Note each layer's x/y centre.
- Use `get_screenshot` to look at what you built and fix spacing and alignment before exporting.

## 3. Animate
**A. Remotion (default).** Compositions in `remotion/src/compositions/`:
- `MotionGraphic`: layers of text/PNG/video with `pop`, `fade`, `slide_up`, `slide_left`, `wipe`, `count`, `typewriter`, plus a `highlight` word list. It uses the same JSON spec as `animate.py`.
- `ListReveal`: numbered items pop in at their spoken times.
- `ProofZoom`: screenshot, then a highlight sweep, then a push-in on the line.
- `HeaderBand`: the 2-line series header with line 2 swapping per section.
- `Captions`: the caption layer, see `video-transcriber`.
- Long-form (16:9): `LowerThird` (name/title, once in the first minute), `ChapterCard` (number + title, 1.5-2 s), `EndScreen` (last 20 s, with slots for YouTube's end-screen elements; `showSlots: true` only to check positions), `Thumbnail` (1280x720 still).
- **Size per format**: add `"format": "reel" | "short" | "long"` (or `"size": [w, h]`, `"fps"`) to any props file. Graphics for a 16:9 video must be authored at 1920x1080: positions in the spec are pixels.
- For new compositions, use the Remotion plugin skills (`remotion:remotion-best-practices`, `remotion:remotion-markup`, `remotion:remotion-render`) when they're available.
Render with repo paths in the props (the helper copies files into `remotion/public/`):
```
.venv/bin/python -I tools/remotion_render.py MotionGraphic assets/<slug>/mg/<g>/spec.json -o assets/<slug>/mg/<g>.mp4          # on background
.venv/bin/python -I tools/remotion_render.py MotionGraphic assets/<slug>/mg/<g>/spec.json -o assets/<slug>/mg/<g>.mov --alpha  # ProRes 4444 overlay
.venv/bin/python -I tools/remotion_render.py MotionGraphic spec.json -o /tmp/x --still 45                                       # one frame to look at
```
- Use Figma PNG exports as `png` layers. Live text in Remotion stays sharp and editable: prefer it for words and numbers.
- A one-off graphic that needs custom motion (arrows drawing, charts growing, logo reveals): add a new composition in `remotion/src/compositions/` and register it in `Root.tsx` with a `duration` prop. Run `npm run typecheck` in `remotion/`. Preview with `npm run studio` on the user's machine.
- Check: render stills at the start, middle and end and look at them. Run `tools/qa.py` on the clip (size/fps rows).

**B. Figma motion (when the design must stay in Figma).** Load the schemas of `get_motion_context` and `export_video` with ToolSearch. If the file/frame supports Figma's motion (Smart Animate/prototype or motion timeline), set the entries (pop/slide 250-350 ms, ease-out, stagger 100-150 ms) and export MP4. Check the exported video's duration and size with `tools/qa.py` (only the size/fps rows matter here).

**C. animate.py (no Node available).** Export each layer as PNG @1x (`download_assets`, or `use_figma` export with transparent background) into `assets/<slug>/mg/<graphic>/`. Write `spec.json` (see `tools/animate.py --help`):
```
.venv/bin/python -I tools/animate.py assets/<slug>/mg/<graphic>/spec.json -o assets/<slug>/mg/<graphic>        # MP4 on background
.venv/bin/python -I tools/animate.py assets/<slug>/mg/<graphic>/spec.json -o assets/<slug>/mg/<graphic> --alpha # MOV ProRes 4444 + WebM alpha overlay
```
- Animations: `pop`, `fade`, `slide_up`, `slide_left`, `wipe`, `count` (numbers can be live text instead of PNG).
- Time `in` to the spoken word from `words_cut.tsv`: an element lands **on** its word, never after it.
- Keep 0.3-0.5 s of hold after the last element. The clip should end when the line ends.
- Check: extract 3 frames (`ffmpeg -ss T -i clip -frames:v 1 x.png`) and look at them, start, mid and end.

## 4. Into Descript
Use the upload trick in `descript-web`, at the beat's start time, "Add as new layer". Full-screen cards replace the face for that beat (≤ 3 s). Overlays sit above the camera and below the captions. Transition None. If Descript rejects the alpha MOV, use the WebM, or render on black and set the layer's blend mode to Screen/Lighten.

Log each graphic (file, time, duration) in `edit/<slug>/plan.md`.

## Lessons learned
- Remotion: `<Sequence>` restarts the frame count, so components timed in absolute seconds must sit outside it (a small `from/to` window helper). `<Freeze>` clamps the frozen frame to the composition's duration: a hook that replays later moments must be a composition at least as long as the moment it replays.
- Backdrops behind cards: pre-blur with ffmpeg (scale to ~54 px wide, gblur, scale up, gblur) so it reads as colour, not a second face. A live CSS blur on a second full-size video can run a low-memory machine out of memory.
- Size big text by length and use `white-space: nowrap`, or long lines wrap into the card below.
- Logos cropped from screenshots can carry stray UI lines: check each crop, or use the official logo, or draw a simple mark in SVG. Never invent a logo.
- Chat or app mocks must look like the real app (header icons, date chip, typing dots, message bar), with messages anchored to the bottom just above the message bar.
- Teasers: what's heard must match what's on screen (a montage over unrelated lines confuses viewers). Hold ~1 s after the last spoken word before cutting to the video.
- Clips with a white background: find the content panel with `negate,cropdetect`, crop it, and retime with `trim` + `tpad` holds so key moments land on the words.
- Remotion composition ids allow only letters, digits, CJK and `-` (an id with `_` fails at render time, silently when `--log=error`).
- A slow push-in on a clip moves chest-height cards down: leave clips with a result card under them unzoomed.
- AI-generated images or clips: ask for "no text, no letters, no logos" and keep the lower fifth calm for captions, then add real text in Remotion. Check stills (likeness, text) before animating and clips (scene jumps, face morphing) after.
