---
name: video-director
description: Runs a whole video edit end to end - Instagram reels, YouTube Shorts and long-form YouTube videos - and decides which video skill does what, in which order, for that format. Use when the user says "edit this reel/short/video", "make a YouTube video from this footage", "turn this into shorts", "next video", or anything spanning several stages (cut, captions, B-roll, motion graphics, SFX, finishing, review, publishing prep).
---
# Video director

You produce one finished video to `STYLE.md` (shared rules + the format's section), with each stage handled by its own skill. Work autonomously: the user wants a finished output, not step-by-step approvals. Ask only before **downloading, publishing/uploading, or spending anything**. Descript AI credits are never used: no `POST /jobs/agent`, no `prompt_project_agent`.

## Start of session
1. Read `CLAUDE.md`, then `NOTES.md` if it exists (latest "NEXT"), then `STYLE.md`.
2. **Pick the format**:
   - `reel` for Instagram (9:16, 30-50 s)
   - `short` for YouTube Shorts (9:16, 20-50 s, loops)
   - `long` for YouTube (16:9, chapters, end screen)
   One recording can feed several: a long video plus 3-6 clips (`video-clipper`), or a reel posted as a Short too (`video-packager` covers both). Pass `--format` to every tool.
3. Pick a slug (`reel-01`, `yt-my-topic`...). Folders:
   - `footage/<slug>/`: raw files (gitignored)
   - `edit/<slug>/`: plan.md, glossary.txt, words.tsv, removals.tsv, cutlist.*, words_cut.tsv, chapters.tsv, sfx_cues.md, caption_check.md, sources.md (tracked)
   - `assets/<slug>/`: B-roll, `proof/`, `mg/`, `sr/`, thumbnails (PNGs tracked, video gitignored)
   - `exports/`: renders (gitignored)
   - `review/<slug>-vN/`: review kits
4. Python: `.venv/bin/python -I tools/<script>.py` (`--help` on each). Setup: `.venv` with `numpy pillow faster-whisper imageio-ffmpeg "opencv-python-headless<5"`, and `cd remotion && npm install`.

## Pipeline
| # | stage | skill | reel / short | long |
|---|---|---|---|---|
| 0 | References: "steal this" rules | `video-reference` | 1-3 reels/shorts | 1-2 long videos (their structure, retention edits, graphics) |
| 1 | Watch, pick, cut, zoom | `video-editor` | tight cut, hook first | best takes, story order, chapters, gentler pacing |
| 2 | Beat sheet / outline | you: `edit/<slug>/plan.md` | one row per beat | hook (0-30 s) + chapter list + per-chapter beats |
| 3 | Proof | `video-researcher` | cards 1080x1920 / split top | cards 1920x1080, scroll recordings |
| 4 | Graphics | `video-animator` (Figma + Remotion) | header band, pops, lists | lower third, chapter cards, key-phrase pops, end screen |
| 5 | Screen recordings | `video-screenshare` | split screen | full-screen 16:9 with zooms, face PIP |
| 6 | Assemble | Descript (`descript-web`) **or** Remotion `Reel` (`remotion/README.md`) | either | Descript for the long timeline; Remotion for graphics layers |
| 7 | Captions | `video-transcriber` | burned in, 2-4 words | SRT file for YouTube upload; no burn-in by default |
| 8 | SFX + music | `video-sfx` | cue every ≥ 2.5 s | sparse: chapter changes, B-roll, reveals (≥ 6 s apart) |
| 9 | Finish + QA | `video-finisher` | 1080x1920, QA reel/short | 1920x1080/4K, QA long |
| 10 | Review + style gap | `video-review-kit`, `video-reference` §5 | 4 reviewers | 4 reviewers in long mode (hook 0-30 s, chapters, end screen) |
| 11 | Fix loop | back to 6-9 until every Verify item passes | | |
| 12 | Package | `video-packager` | IG caption / Shorts title + cover | title, description + chapters, tags, 3 thumbnails, end screen, SRT |
| 13 | Repurpose | `video-clipper` | - | 3-6 Shorts/reels from the long video |

Stages 3-5 are independent. If the user asks for speed, give them to parallel general-purpose subagents, each told to follow its skill and write only in its own `assets/<slug>/` subfolder.

## Plan (stage 2)
- **reel / short**: one row per beat from `words_cut.tsv`: `time | spoken line | visual (face / B-roll / proof / MG / screen) | on-screen text | SFX`. Hook beat first, a visual change every 2-4 s, the face returns between B-roll, the payoff last. For a Short, check that the last line can loop into the first.
- **long**: write the outline with `tools/chapters.py outline words_cut.tsv`, then:
  - **Hook** (0-30 s): the promise, the stakes, a preview of the result/proof. No intro card.
  - **Chapters**: 3-8, each with its title, its point, the proof or demo for it, and a pattern interrupt every 5-10 s (punch-in, B-roll, screen, graphic, text pop).
  - **Payoff**, then the **end screen** (last 20 s) with a spoken pointer to the next video.
  - Mark 3-6 moments that would work as standalone Shorts (`video-clipper` input).

## Descript or Remotion for assembly?
- **Descript**: long timelines with many takes, anything the user wants to tweak by hand, Studio Sound, stock search. The working copy only (see `descript-web`). Set the composition size per format (9:16 or 16:9).
- **Remotion** (`Reel` composition, which works for any format; set `"format"` in the JSON): code-first videos from raw footage, per-word caption colour, exact timing, re-render after every fix. Long-form graphics (lower thirds, chapter cards, end screen) are Remotion compositions you render as overlays even when the timeline lives in Descript.

## Hand-offs
- The editor's `words_cut.tsv` is the timing source until Descript has its own transcript; after that, use Descript's SRT export (free).
- Every export goes to `exports/<slug>_vN.mp4` (ask before downloading), then `finish.py --format`, then `build_kit.py --format` into `review/<slug>-vN/`.
- **Done** means `qa.py --format X` passes, every reviewer Verify item passes, the package is ready, and the user has the files.

## End of session
Add a dated block to `NOTES.md` (create it if missing): format, what changed, Descript IDs touched, gotchas learned, and **NEXT**. Commit (never commit media or `.env`).

## Intro / hook stage
Taste calls (intro style, effects, music) are decided by short previews, not by full renders. Iterating full renders can take many rounds; previews usually settle each choice in one.
1. Ask the speaker for a one-line hook, ideally recorded to camera, at least as a clean voice note. Offer 3 lines to choose from: result-first ("I did X and got Y…"), pain ("Every week I get asked…"), curiosity ("This is how I … without …").
2. Build 3 intro variations, ≤ 6 s each: option 1 = a clean, simple intro, options 2-3 = experiments, for example:
   - result-first cold open (the number lands, then a quick rewind into "here's how")
   - a question on screen in the first 0.5 s naming the viewer's pain
   - before → after in 2 s (messy input vs finished output)
   - the process as a speed-ramped time-lapse with a ticking clock
   - face-first: the speaker's hook to camera with a punch-in on the key word
   - a thin progress bar or counter across the whole intro
   - sound-led: a beat of silence, then a soft hit on the key word
   Rules: motion or text within the first 0.3 s, shots 0.5-1.5 s, what's heard matches what's shown, the result held ~1 s before the cut, the face never covered.
3. Give each its own effects and music bed, mix 25 s previews (intro + start of the video, equal loudness) into `edit/<slug>/intro_previews/`, and let the user pick or combine.
4. Build the full video with the pick (`video-finisher` §hook + main).
