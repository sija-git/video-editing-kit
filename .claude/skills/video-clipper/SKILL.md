---
name: video-clipper
description: Repurposes a long-form video (or a podcast/stream/webinar recording) into Shorts and reels - finds the strongest standalone 20-55 s moments, cuts them tight, reframes 16:9 to 9:16 by following the speaker's face, adds captions/hook text and finishes each for YouTube Shorts and Instagram. Use for "make shorts from this video", "clip this podcast", "repurpose", "find the best moments", or stage 13 of video-director.
---
# Video clipper (long → Shorts / reels)

A good clip works for a stranger with no context: the first sentence hooks, the middle delivers, the end lands. **Pick moments, don't just slice time.**

`R=edit/<slug>`. The source is either the raw long footage or the finished long video. Prefer **raw 4K**: a 9:16 crop of 1080p is only 608 px wide.

## 1. Find candidates
```
.venv/bin/python -I tools/transcribe.py footage/<slug>/raw.mp4 -o $R/words.tsv --glossary $R/glossary.txt   # if not done
.venv/bin/python -I tools/clip_finder.py $R/words.tsv --media footage/<slug>/raw.mp4 --min 20 --max 55 --top 12 -o $R/clips.md
```
- The scores reward:
  - a short opener with a number, a question, "you" or a strong word
  - no back-references ("and", "so", "this", "it") at the start
  - a clean sentence ending, lively pace, energetic delivery
- **Read every candidate** in `clips.md`, plus the director's "Shorts moments" from the long-form plan. Keep the 3-6 where the first 3 s make you want the rest. Check them on the sheets too (`build_kit.py --format long` on the source): face visible, nothing off-camera.
- **Fix the opening**:
  - A good moment often starts a sentence late. Pull the punchiest line to the front with `reorder.py`, or start at a stronger sentence.
  - If it needs one line of context, add it as hook text on screen, not narration.

## 2. Cut each clip
```
.venv/bin/python -I tools/cutlist.py footage/<slug>/raw.mp4 $R/words.tsv --remove $R/removals.tsv \
    --range START END --format short -o $R/clips/c1/cutlist.json
.venv/bin/python -I tools/reorder.py $R/clips/c1/cutlist.json "4,1-3,5-"     # optional: strongest line first
```
Run `mistakes.py` over the clip's range first, so fillers and retakes in it go too. The clip gets the reel/short pacing (0.18 s pauses), even though the long video breathes more.

## 3. Reframe 16:9 → 9:16
Render the cut at 16:9 (`render.py --format long --size 3840x2160` for a 4K source, else 1920x1080), then follow the face:
```
.venv/bin/python -I tools/render.py $R/clips/c1/cutlist.json --format long -o exports/<slug>_c1_wide.mp4
.venv/bin/python -I tools/reframe.py exports/<slug>_c1_wide.mp4 -o exports/<slug>_c1_916.mp4 --preview
```
- Read `*_track.png`: the yellow box must hold the face in every frame.
- **Two people / interview**: detection takes the largest face. Set the framing with `--keys "0:0.3,8.2:0.72"` (time:x per speaker turn, x = 0..1 of the width). Use `words.tsv` to find the turns.
- **Screen share in the source**: don't reframe those parts. Use the split layout (screen top, face bottom) via `screenrec_prep.py --layout top` plus the Remotion `Reel` with `layout: "top"`.
- Then run `zooms.py` on the clip's cutlist for punch-ins. Or simpler: apply them in Remotion, since `render.py` zooms run before the reframe.

## 4. Captions, hook text, finish
- Captions: the Remotion `Captions` layer (burned in, 2-4 words, yellow keywords), timed from `$R/clips/c1/words_cut.tsv`. Or the Remotion `Reel` with `base` = the 9:16 clip, plus `captions`, plus a hook `MotionGraphic` in the first 2 s.
- SFX: light (`video-sfx --format short`).
- Finish:
```
.venv/bin/python -I tools/finish.py exports/<slug>_c1_captioned.mp4 -o exports/<slug>_c1_final.mp4 --format short
```
- **Loop check** (Shorts): the last frame and line should flow back into the first. Cut the outro breath.
- **Title and cover** per clip (`video-packager`), one line in the description pointing to the full video. For Shorts, link the long video with YouTube's "related video" field.

## 5. Log
Write `$R/clips/index.md`: clip number, source range, hook line, file, title, where it was posted. Then do a light review: run `qa.py --format short` on each and read 3 sheets each. The 4 reviewers are for the main video. Run them on a clip only if it's a priority post.
