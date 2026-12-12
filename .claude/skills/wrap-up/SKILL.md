---
name: wrap-up
description: Closes out a finished video project - archives its media out of the repo, writes projects/<date>-<slug>/PROJECT_LOG.md, adds new lessons to LEARNINGS.md (and updates skills they affect), then commits, tags, merges into main and pushes. Use when the user says "wrap up", "/wrap-up", "the video is done/finished/published", "close out this project" or "archive this video".
---
# Wrap-up

Run once per finished video. Work through the steps in order. Ask before anything that deletes, merges or pushes, and stop if the user says no. Everything about the project comes from **this conversation and the git log only**; never invent a link, name or decision. When something is missing, ask.

## 0. Identify the project
- **Slug**: the project's folder name under `edit/` (for example `my-video`). If it's unclear which project is being wrapped up, ask.
- **Date**: today, `YYYY-MM-DD`.
- **Archive dir**: `~/video-archive/<slug>/`.
- Read `NOTES.md` if it exists (that project's section), `edit/<slug>/` and `git log --oneline -- edit/<slug> remotion/src` for the facts you'll need below.

## 1. Archive media out of the repo
1. **Find candidates.** List every video, audio, image and render file for this project inside the repo, whether or not it's gitignored:
   `*.mp4 *.mov *.mkv *.webm *.avi *.wav *.mp3 *.m4a *.aac *.ogg *.flac *.png *.jpg *.jpeg *.webp *.gif`
   under `footage/<slug>/`, `assets/<slug>/`, `remotion/public/<slug>/`, `exports/` (this project's renders), `edit/<slug>/` and `review/`.
2. **Never move files another project still uses.** Before moving anything, grep `remotion/src`, `edit/` and `tools/` for both the file name **and its folder** (`<slug>/`): paths are often built in code (`` src(`<slug>/${s.src}.wav`) ``), so a name-only search misses them. If a composition or script of **another** project references the file or its folder, the file stays where it is: no move, no delete. Example: if a newer video plays SFX from an older video's `remotion/public/<old-slug>/` folder, that folder stays when the older video is wrapped up. Logos, fonts and shared beds other compositions import also stay. List the files kept for this reason in the summary.
3. **Separate scratch from keepers.**
   - *Scratch*: render chunks (`exports/*_render*/`, `chunk_*.mp4`, `*.tmp.mp4`), still checks and contact sheets (`exports/*stills*/`, `*sheet*.jpg`, `*_check.jpg`), `*_raw.mkv`, filter/list `.txt` files in `exports/`, the Remotion bundle, previews you won't keep.
   - *Keepers*: raw footage, the cut media in `remotion/public/<slug>/`, final renders, thumbnails, SRT, generated SFX/music.
   - **Show the user the scratch list** (paths + total size) and **ask before deleting** any of it. Delete only what they approve.
4. **Move the keepers** to `~/video-archive/<slug>/`, keeping their repo-relative paths (`~/video-archive/<slug>/remotion/public/<slug>/cut.mp4`, …). Write `~/video-archive/<slug>/MANIFEST.txt`: one line per file, `original repo path -> archive path, size`. Re-rendering later means copying them back, so say so at the top of the manifest.
   - Copy, check sizes match, then delete the original. Never `mv` across drives blindly.
   - Deliverables the user keeps outside the repo (a cloud drive folder, for example) are not part of this. Leave them alone.
5. **.gitignore.** Make sure every type in the list above is ignored, adding only the missing patterns under a `# media (wrap-up)` comment. Adding a pattern doesn't untrack files already in git. If `git ls-files` shows tracked media for this project, list them and ask before `git rm --cached`.

## 2. PROJECT_LOG.md
Create `projects/<YYYY-MM-DD>-<slug>/PROJECT_LOG.md`:

```markdown
# <Title>
- **Date wrapped up:** YYYY-MM-DD
- **Topic:** <one or two lines: what the video says>
- **YouTube:** <link>            <- ask if not in the conversation
- **Descript project:** <name>    <- ask if not in the conversation (write "none" if it wasn't used)
- **Deliverables:** <final files + where they are (path)>
- **Archive:** ~/video-archive/<slug>/ (MANIFEST.txt)

## Skills used
<skills that ran (video-director, video-editor, …) and the main scripts/compositions (edit/<slug>/*.py, remotion/src/compositions/*.tsx)>

## Key edit decisions
<bullets: format/ratio, cut, layout, teaser, captions, music/SFX, thumbnails; each with the reason the user gave>

## What broke and how it was fixed
<bullets: symptom -> cause -> fix (renders stalling, blocked binaries, sync issues, …)>

## Skill changes
<skills edited during the project or in step 3, one line each; "none" if none>
```
Draft it, then **ask the user about any field you couldn't fill** (the YouTube link and Descript name usually) before saving the final version.

## 3. LEARNINGS.md
1. Create `LEARNINGS.md` at the repo root if it doesn't exist, with sections: `## Style & taste`, `## Workflow`, `## Rendering & tools`, `## Audio`, `## Publishing`.
2. From this project, pick lessons that will **help the next video**: user corrections, process wins, tool gotchas. One line each, ending with `(<slug>, <date>)`.
3. **No duplicates.** Read the whole file first. If a lesson is already there, skip it. If it refines an existing one, edit that line instead of adding a new one.
4. **Skill impact.** If a lesson should change how a skill works (`.claude/skills/*/SKILL.md`, `STYLE.md`), make the edit and record it under "Skill changes" in the PROJECT_LOG. Tell the user exactly which skill changed and how, in one line each.

## 4. Commit, tag, merge, push
1. `git status`: review what changed. Stage the wrap-up files and this project's code and docs (`.gitignore`, `projects/…`, `LEARNINGS.md`, edited skills, `NOTES.md`, `edit/<slug>/`, `remotion/src/…`). Never stage `.env`, media, or another project's half-finished work. Ask about anything unclear.
2. Commit with the message `wrap-up: <slug>` (plus the attribution trailer from the system instructions).
3. Tag it: `git tag -a video/<YYYY-MM-DD>-<slug> -m "<title>"`.
4. **Show the user** the branch, the commits that will land on main (`git log --oneline main..HEAD`) and the remote, and **ask once** before merging and pushing.
5. If the current branch isn't `main`: `git checkout main`, `git pull --ff-only`, `git merge --no-ff <branch>`. On conflicts, stop and show them; don't resolve by discarding either side. Push `main`, the branch, and the tag (`git push origin main <branch> video/<YYYY-MM-DD>-<slug>`). Then switch back to the branch.
6. If there's no remote or the push fails, say so plainly and leave everything committed locally.

## 5. Summary
End with five lines or fewer:
- archived: N files, X GB -> `~/video-archive/<slug>/` (Y scratch files deleted)
- log: `projects/<date>-<slug>/PROJECT_LOG.md`
- learnings: +N new, M updated; skills changed: <names or "none">
- git: commit <short sha>, tag `video/<date>-<slug>`, merged into main + pushed (or what didn't happen)
- anything still open (missing link, files left in place on purpose)
