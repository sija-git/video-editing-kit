---
name: video-review-kit
description: Builds a review kit (review/<slug>-vN) from an export of an Instagram reel, YouTube Short or long-form YouTube video and runs the 4 read-only reviewer subagents (audio, on-screen text, B-roll/visuals, hook + ending) in parallel, in the right mode for the format, then merges their findings into one ordered fix list. Use after every export, for "review the video", "check the export", "is it ready", or stages 10-11 of video-director.
---
# Reel review kit + 4 reviewers

## 1. Build the kit
```
.venv/bin/python -I tools/build_kit.py exports/<slug>_final.mp4 review/vN --glossary edit/<slug>/glossary.txt
```
Add `--format reel|short|long`. Long-form kits have sheets every 2 s (16 per sheet), frames every 5 s and no spectrograms (`--spec` to force them). Name kits `review/<slug>-vN/`. The kit contains:
- `reel.mp4`, audio wavs, `words.tsv`, `envelope_10ms.tsv`, `silences.tsv`
- `sheets/` (0.5 s), `frames/` (1 s), `spec/` (6 s spectrograms), `cuts.txt`
- `stats.txt` (loudness, black/white/frozen), `README.md`
Then add to the kit:
- `descript.srt`: the current Descript SRT (free export)
- in `README.md`, a short "Known facts" section: what changed since the previous kit, what the user complained about, and Whisper's known mishears (from the glossary)
Media folders are gitignored. The README, tsv, txt and findings are committed.

## 2. Run the 4 reviewers in parallel
In one message, launch all four with the Agent tool: `video-audio-reviewer`, `video-text-reviewer`, `video-broll-reviewer`, `video-start-end-reviewer`. Give each:
- the kit path (`review/vN/`)
- the previous findings file for its area, whose `Verify:` line is its pass/fail checklist
- `STYLE.md` as the standard
- for a new reel with no previous findings: "first review, write a Verify line for next time"
They're read-only. They write `review/vN/findings_<area>.md` and return a 5-line summary.
Tell each reviewer the **format**. Long mode changes what they judge:
- start-end: hook = the first 30 s plus the end screen
- text: lower third, chapter cards, key-phrase pops; no burned captions expected
- B-roll: a pattern interrupt every 5-10 s
- audio: chapters' music changes
For a 20-minute video, also tell them to sample, not read every sheet: the first 2 min fully, then 1 sheet every ~30 s, plus every chapter boundary.

## 3. Merge
Write `review/vN/MASTER.md`:
- every High, then Med, then Low finding
- dedupe across agents (a clipped word shows up in audio and in start-end)
- order the fixes so earlier ones don't invalidate later ones: cuts/timing → B-roll/layers → captions → SFX/music → finish
- for each fix: exact time, the Descript action or tool command, and which Verify item it closes
Disagreements between agents: decide, and say why in one line.

## 4. Loop
Apply the fixes (`descript-web`, plus the relevant role skill) → re-export → `video-finisher` → new kit `review/vN+1` → reviewers again, using the previous Verify lines. Stop when every Verify item passes and `qa.py` passes 12/12. Two rounds without progress on an item: report it to the user with what you tried.

Log the round in `NOTES.md` (kit, pass/fail per area, NEXT).
