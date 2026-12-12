---
name: video-finisher
description: The finisher role with ffmpeg for Instagram reels, YouTube Shorts and long-form YouTube. Takes the Descript export (or a rendered cut) and makes the upload-ready file - orientation fix, format frame (1080x1920 or 1920x1080/4K), optional grade/sharpen, dead-air trim, end fade, optional burned-in captions, two-pass -14 LUFS loudness, platform-safe H.264 encode - then runs technical QA for that format. Use for "finish/master/export the final", "normalize the audio", "make it Instagram/YouTube ready", "QA the export", or stage 9 of video-director.
---
# Reel finisher (ffmpeg)

The last technical step. Nothing creative happens here. If QA finds a creative problem (clipped word, white flash), fix it upstream in Descript, re-export, and finish again.

## 1. Get the export
Descript: Export > Video, 1080p if available (a 720x1280 composition gets upscaled by finish). Ask the user before downloading. Save as `exports/<slug>_vN.mp4`.

## 2. Finish
```
.venv/bin/python -I tools/finish.py exports/<slug>_vN.mp4 -o exports/<slug>_final.mp4 \
    --format reel --trim-dead-air --grade none --sharpen --cover 1.2
# long-form: --format long (1920x1080, or 3840x2160 for 4K sources; keeps the source fps)
```
- **Grade**: `none` if the grade was done in Descript. Otherwise `natural` or `punchy`. Never grade twice.
- `--sharpen`: only for 720p → 1080p upscales.
- `--trim-dead-air`: removes leading silence and keeps 0.35 s after the last word. `--fade-out 0.25` stops the end from clicking. Use `--fade-out 0` if Descript already fades music and audio.
- `--srt edit/<slug>/captions.srt`: burns captions in, only when Descript captions are off (see `video-transcriber` fallback). It needs the caption font (set in `finish.py --caption-style`, Manrope by default) in `assets/fonts/`, else libass substitutes a font.
- Loudness: two-pass `loudnorm`, linear mode, to -14 LUFS / -1.5 dBTP, so the dynamics stay intact. If the integrated level is way off (> 6 LU), suspect music too loud or a quiet mic, and fix the mix in Descript.
- Encode: H.264 High, yuv420p, 30 fps, CRF 17, maxrate 12M, AAC 48 kHz 192k, `+faststart`, no rotation flag.

## 3. QA (automatic after finish, or standalone)
`--format` sets the checks:
- reel/short: 1080x1920, no pause > 0.4 s, tail ≤ 0.6 s, no white frames, no freeze > 1 s
- long: 1920x1080 or 4K, pauses ≤ 0.7 s, tail ≤ 25 s (end screen), white web pages allowed but no white *flashes*, freezes ≤ 4 s (screen recordings)
```
.venv/bin/python -I tools/qa.py exports/<slug>_final.mp4 -o exports/<slug>_final_qa.md
```
12 checks:
- 1080x1920, fps
- duration window (set `--min 30 --max 60` for reels)
- -14±1 LUFS, true peak ≤ -1 dBTP
- no pause > 0.4 s, no dead air at the start, tail ≤ 0.6 s
- no black frames, no white flashes, no frozen video > 1 s, no rotation flag
Exit code 1 = something failed. Fix it and re-run until it passes 12/12.

Known non-failures to judge yourself:
- a deliberate black dip at the very end (Color dip 400 ms) shows as black frames in the last 0.4 s
- a freeze on a held still card ≥ 1 s is fine if the card is meant to hold

## 4. Deliver
- Build the review kit from the final file (`video-review-kit`), so the reviewers judge exactly what will be posted.
- The final file stays in `exports/` (gitignored). Tell the user the path, duration, loudness and QA result. If they're working on the Mac, copy it to where they asked. Posting is the user's call (`video-packager`).

## Lessons learned
- Hook + main: render only the hook frames, pad/trim the hook audio to exactly the hook video length (`apad=whole_dur,atrim`), concat with the main render, then two-pass loudnorm on the whole file with TP -2 and `alimiter=limit=0.89` (one pass landed at -0.7 dBTP).
- Sync check: frame count = duration × fps, audio and video durations equal, and speech onsets at 3 points (start, middle, end) offset by the hook length with no trend.
- Room rumble on the voice: `highpass=f=80,afftdn=nr=10:nf=-45` cleans it without changing the voice.
- After overwriting a file the user may already have open, check the copy's timestamp before saying it's ready.
- On a low-memory machine (8 GB), one Remotion render at a time: if another Claude session is rendering, wait until it has been idle ~5 min, then render 300-frame chunks in the foreground (~2.5-3 min each at 1080p). In render scripts use `if ((...)); then ...; fi`, not `((...)) && ...`, which exits under `set -e`.
