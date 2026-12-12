# Remotion: motion graphics, captions and code-first video assembly (reel, short, long)

React compositions rendered to video. Used by the `video-animator`, `video-transcriber` and `video-director` skills.

Setup (once, needs Node 18+): `cd remotion && npm install`. Render through the helper, which accepts normal repo paths and copies the media into `public/_assets/`:
```
.venv/bin/python -I tools/remotion_render.py <Composition> props.json -o exports/x.mp4 [--alpha] [--still N] [--scale 0.5]
```
Preview and tweak interactively on the user's machine: `cd remotion && npm run studio`.

| composition | props (JSON) | use |
|---|---|---|
| `MotionGraphic` | `{duration, background?, layers:[{text\|png\|video, x, y, in, out, anim, size, color, bg, highlight, from/to/prefix (count)}]}` | any animated card; same spec as `tools/animate.py` |
| `ListReveal` | `{duration, title?, items:[{at, label, detail?}], background?}` | "3 tools" lists, item pops on its spoken time |
| `ProofZoom` | `{duration, image, imageWidth, imageHeight, box:[x,y,w,h], style:marker\|box\|underline, source?}` | researcher screenshots: highlight sweep, then a push-in |
| `HeaderBand` | `{duration, line1, sections:[{at, text}]}` | persistent 2-line series header |
| `Captions` | `{duration:"auto", words:"path/words.tsv"\|".srt", keywords:[], style:{y,size,maxWords,box,stroke,activeWord,pop}}` | caption layer with yellow keywords, 2-4 words per page |
| `LowerThird` | `{duration, name, title?}` | long-form name/title, first minute |
| `ChapterCard` | `{duration, number, title}` | long-form chapter opener, 1.5-2 s |
| `EndScreen` | `{duration: 20, line?, background?, showSlots?}` | long-form last 20 s with room for YouTube end-screen elements |
| `Thumbnail` | `{image, words: "line|line", accent, side}` | 1280x720 YouTube thumbnail, render with `--still 0` |
| `Reel` | `{duration:"auto", base:{src}, header?, captions?, overlays:[{start,end,kind:image\|video\|mg\|proof\|list, src?, layout:full\|top\|card\|pip, enter:cut\|pop\|slide, mg?/proof?/list?}], audio:[{src,start,volume,fadeIn,fadeOut,end}], endDip?}` | whole reel: base cut + graphics + captions + SFX/music. `layout: top` = split screen (face moves to the bottom half, captions to the seam) |

- **Format**: every composition takes `"format": "reel" | "short" | "long"` (1080x1920 or 1920x1080), or `"size": [w, h]` and `"fps"`. `Reel` adds the `side` (16:9 split) layout, a 16:9 PIP, the `lower`/`chapter` overlay kinds, and `endScreen: {start, ...}`.
- Transparent overlays: `--alpha` gives ProRes 4444 `.mov`.
- Fonts: Manrope is bundled from `@fontsource/manrope`, so renders work offline.
- Chrome: set `REMOTION_CHROME` to a local Chrome/headless shell if Remotion can't download its own. The helper auto-uses Playwright's in cloud containers.
- Licence: Remotion is free for individuals and companies with up to 3 employees. Larger companies need a company licence (remotion.pro).
- New composition: add it under `src/compositions/`, register it in `src/Root.tsx` with a `duration` prop and `calculateMetadata`, then run `npm run typecheck`.
