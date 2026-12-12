---
name: video-reference
description: Reference library of videos the user likes for how they're edited - Instagram reels, YouTube Shorts and long-form YouTube. Adds a clip (file, Drive link or URL the user provides), measures its editing (cut rate, shot length, punch-ins, pacing, pauses, music/SFX level, look, caption/text position, ending), watches it frame by frame, and writes a style profile the other skills copy. Also compares our video against the references. Use when the user says "here's a reel/video I like", "add this to references", "edit it like this one", "match this style", "how far are we from the reference", or at the start of a new video.
---
# Reel reference library

`references/` holds the editing styles the user wants to copy. Each reference gets measured (numbers) and watched (eyes), then its "steal this" rules flow into the edit. `STYLE.md` is the default house style. A reference **overrides it for the reels that name it**, and if the user says "use this style from now on", update `STYLE.md` itself.

## Layout
```
references/
  INDEX.md                 one line per reference: name, what it's good for, tags
  <name>/clip.mp4          the clip (gitignored)
  <name>/profile.json      measured numbers (tools/analyze_reference.py)
  <name>/profile.md        numbers + watched notes + "steal this" rules
  <name>/kit/              sheets/frames/words for looking (media gitignored)
```
`<name>` is short and descriptive: `creator-name`, `podcast-style`, `competitor-reel`.

## 1. Add a clip
How the user gives it:
- **A file in the repo**: drop it in `references/inbox/`.
- **Google Drive**: use the Drive connector (`search_files` / `download_file_content`) into `references/inbox/`.
- **Descript**: it's in their Descript drive (`search_drive`, then export).
- **A URL** (Instagram, TikTok, YouTube): ask before downloading. Only download a public post the user names, for private reference. If there's no downloader, ask them to save it to Drive or the repo instead. Never re-publish reference footage.
Record the original URL and creator in `profile.md`.

## 2. Measure
```
.venv/bin/python -I tools/analyze_reference.py references/inbox/<file>.mp4 references/<name> \
    --title "@creator: topic" --url <url> --tags "talking head, list, tool demo"
```
- **Pacing**: shots, cuts per 10 s, shot length spread, first cut.
- **Cut types**: each cut is classified as punch-in with its zoom factor, zoom-out, jump cut or new shot/B-roll, by matching the frames either side. Slow pushes inside shots are counted too.
- **Speech**: wpm, first word, words in the first 3 s, pauses, tail.
- **Sound**: LUFS, the level in pauses (music bed vs silence), transients on cuts (SFX).
- **Look**: luma, contrast, saturation, which horizontal bands hold text, whether it ends on black.
It needs faster-whisper for the speech numbers. Without it, use `--whisper none` and the speech rows stay empty.
The format is detected from the aspect ratio (16:9 = long), or set with `--format`. For long references, the watched notes add: the structure (hook length, intro, chapter rhythm), how often the visuals change, lower thirds and chapter cards, and the end screen. Tag references by format in `INDEX.md`, and compare like with like (`style_compare.py` on same-format profiles).

## 3. Watch (required: numbers miss the craft)
Read every `kit/sheets/sheet_NN.png` (0.5 s apart) and the full-size `kit/frames/` around each cut in `profile.json`. Fill the **Watched** section:
- **Hook**: what's said and shown in the first 3 s, the first frame, any text.
- **Captions**: font feel, size as % of width, case, colours and highlight rule, position, words per page, animation (pop/none/karaoke).
- **Header/titles**, **B-roll & graphics** (type, layout full/split/card, length), **transitions**, **zoom rules** (which words get punch-ins), **colour**, **sound** (music genre/level, SFX types and where), **ending**.
Then write **Steal this**: 3-5 rules, each concrete and checkable ("punch-in 1.15x on every number", "caption 3 words, white, yellow keyword, 60% height", "B-roll every 4-6 s as a top-half split").
Add the reference to `references/INDEX.md`.

## 4. Use it in an edit
- `video-director` picks 1-3 references at the start of a reel and writes them in `edit/<slug>/plan.md` with the rules taken from each.
- **Editor**: set the cutlist and zoom parameters from the numbers. Example: reference median shot 1.8 s and 160 wpm → `cutlist.py --max-pause 0.22 --pause 0.12`, `zooms.py --in <factor seen>` and `--strong <max factor seen>`.
- **Animator / Remotion**: copy the caption and graphics style (`Captions` style props, `MotionGraphic` layers).
- **SFX**: match the measured "SFX on cuts" ratio and the bed level under the voice.
- **Finisher**: match the look only if the reference is clearly graded (saturation/contrast), and grade once.

## 5. Compare (after each export)
```
.venv/bin/python -I tools/analyze_reference.py exports/<slug>_final.mp4 references/_ours_<slug> --title "ours <slug>"
.venv/bin/python -I tools/style_compare.py references/<name>/profile.json [more...] \
    --ours references/_ours_<slug>/profile.json -o edit/<slug>/style_gap.md
```
The gap table (reference range vs ours, with what to change) goes to the reviewers along with the findings. The `_ours_*` folders are scratch: keep `profile.json/md`, the media is gitignored.

## Your references
The library starts empty. Add your first one with step 1, then list it in `references/INDEX.md` (create it if missing). If you can only get public frames (no clip), say so in the profile, and run steps 2-3 later when you have the file.

## YouTube from the cloud session
The YouTube player is captcha-blocked from cloud containers, so video pages and storyboards can't be read. Two things still work:
- **Channel list**: `https://www.youtube.com/@<handle>/videos`. Parse `ytInitialData` for video ids, titles, views and age.
- **Public frames**: for each video, `https://i.ytimg.com/vi/<id>/maxresdefault.jpg` (thumbnail) and `hq1.jpg`, `hq2.jpg`, `hq3.jpg` (auto frames at roughly 25/50/75%; crop the 480x360 letterbox to 480x270). 4 videos × 4 images in one contact sheet is enough to see subtitles, graphics, look and thumbnails. Say in the profile that it's built from these.
Downloading full videos is a separate step: ask the user first.
