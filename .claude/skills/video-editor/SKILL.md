---
name: video-editor
description: The editor role for Instagram reels, YouTube Shorts and long-form YouTube. Claude Code watches raw talking-head footage, picks the best takes, puts the story in order, removes mistakes, repeated words/phrases, fillers and silences, decides punch-ins (zoom in/out) and renders a tight cut that never clips a word. Use for "cut this footage", "remove the silences", "tighten it", "remove the mistakes/retakes", "add zooms", "rough cut of my YouTube video", or stage 1 of video-director.
---
# Video editor (Claude Code + ffmpeg)

Goal: the tightest cut that still sounds natural. No word clipped at either end, no breath chopped mid-way, no pause over 0.4 s, and the story starts with the hook. Standard is `STYLE.md`.

Tools are in `tools/` (run `.venv/bin/python -I tools/X.py --help`). `R=edit/<slug>` below.

**Format** (`--format reel|short|long` on cutlist/zooms/render/build_kit; the numbers live in `STYLE.md` and `tools/reelkit.py`):
- **reel / short**: 30-50 s from a few minutes of footage. Hook first, pauses 0.18 s, punch-ins 1.12/1.2x, a change every 2-4 s.
- **long**: 8-20 min from 20-90 min of footage. Pauses 0.25 s (max 0.45 s), gentler punch-ins (1.08/1.15x), slow pushes on shots over 8 s. Jump cuts are normal. Hold on emotional and important lines, and don't cut every breath. For the structure (hook 0-30 s, chapters, payoff, end screen), see `video-director` §Plan.

## 1. Watch the footage
```
.venv/bin/python -I tools/build_kit.py footage/<slug>/raw.mp4 $R/watch --glossary $R/glossary.txt
```
This gives `words.tsv` (Whisper word timings), `silences.tsv`, `sheets/` (a frame every 0.5 s), `frames/` (one per second) and `cuts.txt`. Write `$R/glossary.txt` first: brand names and people, one per line, and `wrong = Right` pairs. Whisper uses it as a prompt.
- **Read every sheet image** (Read tool on `sheets/sheet_NN.png`). Note framing, eye contact, energy, gestures, anything off-camera, and where the speaker looks away or laughs.
- Read the transcript in sentences (`words.tsv`). Mark the hook candidates, the point list and the payoff line.
- For mistakes, transcribe with fillers kept: `tools/transcribe.py raw.mp4 -o $R/words.tsv --verbatim --glossary $R/glossary.txt` (Whisper tidies up "um" and restarts unless told not to).

## 2. Pick the best
- When a line was said more than once, keep the take with the cleanest delivery: no stumble, highest Whisper probability, energy and eye contact on the sheets. Usually that's the last take.
- **Hook**: the strongest claim or number, even if it was said later. After step 4, move it to the front with `tools/reorder.py $R/cutlist.json "7,1-6,8-"` (segment numbers from `cutlist.md`). The same command drops segments. Then run step 5.
- Cut anything that doesn't serve the point: preamble ("Hi guys", "so today"), asides, a closing recap that repeats the hook. Aim for 30-50 s.
- Write the decisions in `$R/plan.md` (hook, order, what's cut and why).

## 3. Cut the unwanted (mistakes, repeats, fillers)
```
.venv/bin/python -I tools/mistakes.py $R/words.tsv -o $R/removals.tsv      # + $R/mistakes.md
```
- It finds fillers, stutters ("the the"), retakes (a repeated phrase within 12 s: the earlier attempt is removed), false starts, mumbled words and hesitations.
- **Review `mistakes.md` and edit `removals.tsv` by hand.** Uncomment real cuts. Delete deliberate repetition. Add your own content cuts from step 2 (`start<TAB>end<TAB>reason`). Use times from `words.tsv`: removal goes from the first word's start to the next kept word's start.

## 4. Remove silences and make it sharp
```
.venv/bin/python -I tools/cutlist.py footage/<slug>/raw.mp4 $R/words.tsv --remove $R/removals.tsv -o $R/cutlist.json
```
- Each word edge is re-found on the 10 ms audio envelope (Whisper can be ±80 ms off, which can clip the first or last sound of a word). The script then pads 50 ms before onsets and 100 ms after offsets, and never pads into a neighbouring word.
- Pauses ≤ `--max-pause` (0.30) inside a sentence stay. Longer ones, and every join over removed material, close to `--pause` (0.18 s).
- Sharper: `--max-pause 0.22 --pause 0.12`. More breathing room: `--max-pause 0.4 --pause 0.25`. Never set `--head` below 0.03 or `--tail` below 0.06.
- Check `cutlist.md`. Segments under 0.3 s are flagged: usually a fragment to remove, or a word that needs its neighbour.

## 5. Decide zooms
```
.venv/bin/python -I tools/zooms.py $R/cutlist.json --keywords "BrandName,\$250" --anchor-y 0.40
```
- Hook gets 1.2x. Jump cuts alternate 1.0 / 1.12x so a cut inside one angle looks deliberate. A segment that says a keyword or number gets 1.2x. Section starts ("One", "Second", "Next") zoom back out to 1.0. Shots over 4 s get a slow push (+6%).
- Set `--anchor-y` from the sheets: the eye line as a fraction of the frame height, so zooms never cut off the head.
- Override per segment in `cutlist.json` (`zoom`, `zoom_end`, `anchor_y`). Don't zoom over a segment that will be fully covered by B-roll.

## 6. Render and check
```
.venv/bin/python -I tools/render.py $R/cutlist.json -o exports/<slug>_cut_draft.mp4 --draft   # fast check
.venv/bin/python -I tools/render.py $R/cutlist.json -o exports/<slug>_cut.mp4                # 1080x1920
.venv/bin/python -I tools/build_kit.py exports/<slug>_cut.mp4 review/<slug>_cut --glossary $R/glossary.txt
```
Each segment is cut on the frame grid with 8 ms audio fades (no clicks). Audio parts are PCM until a single final AAC encode (no gaps at joins).
Check the kit before handing off:
- `silences.tsv` has no `gap` rows. A gap is a silence inside a word, which means a clipped or stretched word.
- No pause > 0.4 s.
- Re-transcribed `words.tsv` has no word < 0.08 s, and every kept sentence reads complete.
- Sheets show no jump cut at the same zoom.
If a word is clipped, widen that join in `cutlist.json` (`in` −0.05 or `out` +0.05) and re-render.

## Hand-off
- **long**: also write `$R/chapters.tsv` (time in the cut, title) from `tools/chapters.py outline $R/words_cut.tsv`. Leave ~20 s after the payoff for the end screen (a spoken "watch this next" over B-roll or the face). Mark 3-6 Shorts moments for `video-clipper`.
- **long, big projects**: render per chapter (`reorder.py` to a chapter's segments, `--draft`) to check quickly. Do the final render once. `render.py` keeps the source fps and size (pass `--size 3840x2160` for 4K).
- `exports/<slug>_cut.mp4` goes into Descript (`descript-web`: import to the working project, never the original). `$R/words_cut.tsv` goes to the director's beat sheet, `video-sfx` and `video-transcriber`.
- **Editing an existing Descript project instead**: don't render. Use the "Removed" table in `cutlist.md` as the deletion list, in order, in the Descript transcript (`descript-web`). Re-export the SRT after each batch of cuts and check that no gap was left behind.

## Lessons learned
- **Cut on frame numbers**, not times: `trim=start_frame=..:end_frame=..` and `atrim=start_sample=frame*(rate/fps)`. Time-based `trim` rounds each segment up by up to a frame, and over 25 segments the cut ran 0.2-0.4 s longer than the word map (captions drifted).
- **Pre-cut sources** (a Descript export of the user's own edit) can contain hard cuts. Run `select='gt(scene,0.15)'` on the raw file. If a segment starts or ends within 0.25 s of one, cover the stray frames with a held frame of the right take (`tpad=start_mode=clone`) so timing doesn't move.
- **Punch-ins land exactly on a jump cut** (snap zoom changes to segment boundaries). A zoom 0.15 s after a cut reads as a double jump.
- Anchor zooms at the top of the frame. If the camera already cut the top of the head, leave it: a blurred headroom strip made the cut edge more visible.
- Listen for loud breaths between sentences (a -25..-12 dB burst inside a pause on the envelope) and cut the breath and any restart word together.
- After removing a span, re-time any caption cue whose start fell inside it (its words otherwise bunch at the cut).
