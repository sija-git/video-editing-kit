---
name: descript-web
description: How to operate Descript for the reels without AI credits, through the free API/MCP endpoints and the web editor in Claude in Chrome. Covers project IDs, importing media and layers, scenes, layers, transitions, export and the known gotchas. Use before any Descript work (captions, screen recordings, SFX, B-roll, cuts, export); the transcriber, screenshare and sfx skills build on it.
---
# Descript (web editor + free API)

## Hard rules
- Composition size per format: 9:16 (reel/short) or 16:9 (long), set when creating the composition. Long-form projects get big: keep one composition per video, and split work by scenes/chapters.
- **No AI credits.** Never call `POST /jobs/agent` or `prompt_project_agent` (Underlord). Never click Underlord or AI actions in the editor ("Shorten word gaps", "Remove filler words", AI captions styles that say they use credits, Eye contact, etc.). If a feature shows a credit cost, don't use it.
- Never edit an original project. Duplicate it first and work only in the copy (the working copy). Record the working copy's project and composition IDs in `NOTES.md` so every session uses the same one.
- Ask the user before publishing, before downloading an export, and before importing into a project that isn't the working copy.

## Free endpoints
- Base `https://descriptapi.com/v1`, `Authorization: Bearer $DESCRIPT_API_KEY` (from `.env`).
- `GET /status`, `GET /projects`, `GET /projects/{id}`, `POST /export/transcript` (`project_id`, `composition_id`, `format` srt|txt).
- MCP equivalents when connected: `get_project`, `search_drive`, `export_transcript` (srt), `list_jobs`, `wait_for_job`. `import_media` adds files to a project. It's not an AI-credit action, but it transcribes the media, so check the drive's usage after the first import. `publish_project` is publishing, so ask first.

## Editor via Claude in Chrome
Read the `anthropic-skills:chrome-browser` skill first. Open `https://web.descript.com/<project>/<composition prefix>`.
- **Cut words**: select the words in the script, then Backspace. Re-export the SRT afterwards and check that the cut didn't leave a silent gap in the scene.
- **Deleting all words of a scene** leaves a blank scene: delete the scene too.
- **Delete key** may act on the transcript. Use right-click > Delete, or Backspace with the clip selected.
- **Restore words** from the "First Cut" composition by copy/paste. If a duplicate scene heading comes along, delete it.
- **Extend a clipped word**: drag the clip's left/right edge in the word track.
- **Scene break**: type `/` in the script. New scenes default to a Smart transition: set Transition = None ("Apply to all" is in the transition popover).
- **Camera fill**: Transform > Position > Fill scene. Don't switch scene layouts: the Zoom layout removed 5 layers. Hidden "Script" camera layers: Layers panel eye icon.
- **Effects**: check that Green screen is OFF on the camera layer (it caused a washed-out background).
- **Upload a file as a layer**: patch `HTMLInputElement.prototype.click` in JS so the file input is captured, then use the file-upload tool. "Add as new layer" drops it at the playhead. Dragging from the Files list doesn't work.
- **Stock media** (music, SFX, B-roll): Stock panel, search, import icon. It lands at the selected scene's **start** (or at the playhead for "insert"), so set the playhead/scene first.
- **Timeline drags** in Chrome can freeze the editor: reload fixes it. Prefer numeric fields (Start, Duration, Volume, Position) to dragging.
- **Fade handles**: drag the handle at a clip's bottom-right corner for a fade-out.
- **Export**: Export > Update republishes the share link (ask first). Download goes to the user's machine; ask, then move it into `exports/`.

## After every editing session
Export the SRT (free) and diff it against the last one: no unexpected gaps, nothing deleted twice. Note what changed, with timestamps, in `NOTES.md`.
