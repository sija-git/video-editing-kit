# Video editing with Claude Code (Instagram reels, YouTube Shorts, long-form YouTube)

At the start of every session, read `NOTES.md` if it exists (where things stand, project IDs, what's next). Then read `STYLE.md`.

## What this is
Claude edits talking-head videos in three formats: Instagram reels, YouTube Shorts and long-form YouTube (`--format reel|short|long`; see `STYLE.md`). Cutting is done in code (`tools/` + Whisper + ffmpeg). Assembly happens in Descript (web editor via Claude in Chrome) or in Remotion. Graphics come from Remotion, with Figma for design work when needed. Read-only reviewer subagents check each export, then one editor applies the fixes.

## Layout
- `STYLE.md`: the style guide (format, type, colours, safe zones, pace, captions, sound). Every skill follows it. Change it to fit your brand.
- `.claude/skills/`: one skill per role. `video-director` runs the whole pipeline for any format. `video-clipper` turns long videos into Shorts/reels. Roles: `video-editor` (cut, silences, mistakes, zooms), `video-transcriber` (captions), `video-animator` (Figma design + Remotion motion graphics), `video-researcher` (proof screenshots/recordings in Chrome), `video-screenshare` (screen recordings), `video-sfx` (sound effects and music), `video-finisher` (ffmpeg master + QA), `video-review-kit` (review kit + reviewers), `video-packager` (covers/thumbnails, captions, titles, descriptions, chapters), `video-reference` (a library of videos you like, measured and profiled in `references/`), `descript-web` (how to drive Descript without AI credits), `wrap-up` (close out a finished project).
- `.claude/commands/`: slash commands that open each skill.
- `.claude/agents/`: read-only reviewers: audio, on-screen text, B-roll, start/end, and a viewer's-eye review.
- `remotion/`: Remotion (React) compositions for motion graphics, captions, proof zooms, header band, long-form cards and full code-first assembly (`remotion/README.md`).
- `tools/`: the Python scripts behind the skills (`tools/README.md`).
- Per video: `footage/<slug>/` raw files (gitignored), `edit/<slug>/` plan, transcripts, cut lists, `assets/<slug>/` B-roll, proof, graphics, screen recordings, `exports/` renders (gitignored), `review/<slug>-vN/` review kits.
- `NOTES.md`: a running log Claude keeps (create it on first use): Descript project IDs, what changed, gotchas, and NEXT.
- `.venv/`: Python from `requirements.txt`. Run Python with `.venv/bin/python -I`.

## Rules
- Never use Descript AI credits (`POST /jobs/agent`, Underlord, AI actions in the editor). Free API endpoints and the web editor only.
- Never edit an original Descript project. Duplicate it and work only in the copy. Write the copy's IDs in `NOTES.md`.
- Work with judgment and deliver a finished output. Ask before downloading, publishing or uploading anything (Instagram, YouTube, Descript publish), and before spending money.
- Secrets: the Descript API key lives in `.env` (gitignored). Never ask for a key to be pasted in chat: have the user run `! echo DESCRIPT_API_KEY=... >> .env` themselves. If a key gets pasted anyway, save it to `.env` and tell them to rotate it.
- Never commit `.env`, `.venv`, video/audio files or frame images.

## Lessons learned
- **ffmpeg**: newer ffmpeg builds dropped `-filter_complex_script` (use `-/filter_complex file`). If `silencedetect` prints nothing, find pauses from an `astats` RMS envelope instead. libx264 needs even heights.
- **Low-memory machines (8 GB)**: render Remotion with `--concurrency=1` and `--offthreadvideo-cache-size-in-bytes=134217728`, in `--frames` chunks with `--muted` plus one `--codec=aac` audio pass, then concat + mux. Kill leftover `chrome-headless-shell` processes between chunks. Never put a live CSS blur on a second full-size video (pre-blur with ffmpeg).
- **Laptops**: closing the lid sleeps the machine and freezes renders. Keep it open during renders. If a render sits at ~0% CPU, kill it and re-run with `--timeout=60000`.
- **Descript publish** in Claude Code auto mode may be blocked unless the Descript publish tool is in your allow list (`~/.claude/settings.json`).
- **Taste calls** (music, intro style): render 2-3 short previews (the first ~25 s) at equal loudness and let the user pick, instead of iterating full renders. Versions to pick from should differ by ear too (music, feel), not only by structure.
- **Claims on screen must be literally true.** If a claim is false, change the production to make it true, never the number. Diagrams must match how things really work. Use real logos from the official site, never invented ones.
- **Text-to-speech**: a plain voice with no style instruction gives steadier pacing than style prompts ("excited, fast"). Spell names phonetically for TTS and check the result with Whisper.
- Notes forwarded from the speaker or a teammate (pasted chats) are user notes: act on them.
- Before saying a file is ready, check that it exists with the expected duration and timestamp (an overwrite can still be in progress).
