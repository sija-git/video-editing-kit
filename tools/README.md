# tools/

Scripts behind the reel skills (`.claude/skills/`). Run with `.venv/bin/python -I tools/<x>.py --help`.
Most take `--format reel|short|long` (numbers in `reelkit.FORMATS`, rules in `STYLE.md`). They need numpy + Pillow and ffmpeg (`.venv/bin/ffmpeg`, `$FFMPEG`, or on PATH). `transcribe.py` needs faster-whisper.

| script | role / skill | does |
|---|---|---|
| `transcribe.py` | editor, transcriber | Whisper word timings → `words.tsv` (glossary prompt, `--verbatim` keeps fillers) |
| `silences.py` | editor | adaptive-threshold silences + 10 ms envelope; labels pauses vs gaps inside words |
| `mistakes.py` | editor | fillers, stutters, retakes (last take wins), false starts → `removals.tsv` draft + report |
| `cutlist.py` | editor | words + audio + removals → tight cut that never clips words (`cutlist.json/md`, `words_cut.tsv`) |
| `reorder.py` | editor | move/drop segments (hook first), re-time `words_cut.tsv` |
| `zooms.py` | editor | punch-in / zoom-out / slow-push plan into `cutlist.json` |
| `render.py` | editor | `cutlist.json` → 1080x1920 MP4, frame-accurate, click-free joins |
| `build_kit.py` | review kit, editor ("watch") | sheets, frames, spectrograms, words, silences, cuts, stats, README |
| `caption_check.py` | transcriber | Descript SRT vs Whisper: timing, holes, spelling, length; `--write-srt` re-timed SRT |
| `proof_card.py` + `highlight.js` | researcher | highlight a line in the browser, then screenshot → highlighted, zooming proof card (PNG + MP4) |
| `screenrec_prep.py` | screenshare, researcher | rotation fix, crop browser bar, drop idle, speed, zoom-to-box, split-screen/full/PIP sizing |
| `animate.py` | animator | Figma PNG layers + text → motion graphic (MP4, or ProRes 4444/WebM with alpha) from a JSON spec |
| `sfx_cues.py` | sfx | cue sheet: where/which stock SFX, search terms, volume |
| `finish.py` | finisher | orientation, 1080x1920, grade, trim, fade, burn SRT, 2-pass -14 LUFS, IG encode, QA |
| `qa.py` | finisher, review kit | 12 pass/fail technical checks |
| `thumbnail.py` | packager | reel/short cover with 3:4-grid-safe title; `--format long` = 1280x720 YouTube thumbnail |
| `remotion_render.py` | animator, transcriber, director | render a `remotion/` composition from a props JSON with repo paths (copies media, expands words.tsv/SRT) |
| `analyze_reference.py` | reference | measure a reference reel's editing (cuts, punch-ins, pacing, sound, look) → `profile.json/md` + kit |
| `style_compare.py` | reference, review | our profile vs reference range → what to change |
| `subtitles.py` | transcriber | word timings → SRT + styled ASS (`minimal` = small clean subtitles, `bold` = reel), burns them in with ffmpeg |
| `chapters.py` | editor, packager (long) | transcript outline; chapters.tsv → YouTube description block (rules checked), Remotion JSON, MP4 chapter markers |
| `clip_finder.py` | clipper | ranked Short/reel candidates from a long transcript (hook, standalone, clean ending, delivery) |
| `reframe.py` | clipper | 16:9 → 9:16 following the face (OpenCV), dead-zone camera, manual `--keys` for 2 speakers |
| `reelkit.py` | (shared) | ffmpeg lookup, probe, envelope, words/ranges IO, font lookup |
