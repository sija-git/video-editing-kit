---
name: video-screenshare
description: Screen sharing / screen recordings in Instagram reels, YouTube Shorts and long-form YouTube, laid out in Descript or Remotion. Prepares the recording (rotation, browser bar, idle time, speed, zoom on the relevant area) and places it as split-screen (screen top, face bottom), full screen 16:9 with zooms, side-by-side or picture-in-picture, timed to the spoken line. Use for "add the screen recording", "show the tool on screen", "split screen", "screen share", "tutorial section", or stage 5 of video-director.
---
# Reel screen share (prep in ffmpeg, layout in Descript)

For vertical videos, the tool-demo pattern is a **split screen**: the recording fills the top half, the face is in the bottom half, and the caption sits on the seam. Use full screen only for ≤ 2 s glimpses. Read `descript-web` first.

**Long-form (16:9)**: tutorials live on the screen recording. A common look is the recording full frame with a small rounded face bubble bottom-right.
- Prep with `--layout wide` (1920x1080).
- Zoom into the region being talked about (`--zoom-box`, 1.5-2.5x) and zoom out when the context changes.
- Keep the cursor visible, and cut idle time and loading (`--drop-idle`).
- Face as PIP bottom-right (Remotion `Reel` overlay `layout: "pip"`), or `layout: "side"` (screen 2/3 left, face 1/3 right), or cut back to the face between steps.
- A long demo gets a chapter card and a step label ("Step 2: connect your account") as a text pop.

## 1. Get the recording
- **From the user** (phone or desktop recording, WhatsApp video): copy it into `assets/<slug>/sr/`. Phone recordings often carry a rotation flag that Descript shows upside down or sideways. The prep step below bakes the rotation in.
- **Recorded by Claude** in Chrome: the extension's GIF recorder (see `video-researcher` §5). Act slowly and pause on the key moment.
- **Descript's own recorder** (Record > Screen in Descript) is for the user to run on their machine. Ask them to record and name the take. Then trim it in Descript.

## 2. Prep (always, before import)
```
.venv/bin/python -I tools/screenrec_prep.py assets/<slug>/sr/raw.mp4 -o assets/<slug>/sr/tool_top.mp4 \
    --layout top --crop-top 120 --drop-idle --speed 1.25 --zoom-box X,Y,W,H --zoom-at 0.8
```
- `--layout top` = 1080x960 for the split-screen top. `full` = 1080x1920 over a blurred copy. `pip` = leaves the bottom 40% free for a face bubble.
- `--crop` / `--crop-top`: no browser tabs or address bar (the reviewers fail them), no OS menu bar, no notifications.
- `--drop-idle` removes frozen stretches. `--speed 1.25-1.5` for typing or loading.
- `--zoom-box`: ease into the region that matters (the price, the button, the result), because a full desktop is unreadable on a phone. Find X,Y,W,H on a frame: `ffmpeg -ss T -i rec -frames:v 1 f.png`, then Read the image.
- `--start/--end`: trim to the part that matches the spoken line. Length = the line's duration in `words_cut.tsv` ±0.3 s.
- Output has no rotation flag (check with `tools/qa.py`: "no rotation flag" PASS).

## 3. Lay out in Descript
- Import with the upload trick (`descript-web`) at the line's start, "Add as new layer".
- **Split screen**: recording layer Position Y top, size 1080x960 equivalent (at a 720x1280 composition: W 720, H 640, Y 0). Camera layer: crop/position so the face fills the bottom half (scale up, Y offset down). Keep the header band visible over the recording or hide it for that scene. Captions: move to the seam (y ≈ 50%) for those scenes only.
- **Full screen**: recording over the camera for ≤ 2 s, then back to the face.
- **PIP**: face as a circle/rounded square bottom-left above the IG UI zone (y < 82%), recording full screen.
- Transitions: None. Check the first and last frame of the recording aren't white or loading screens. Trim them off.
- Split a scene at the line where the recording starts (`/` in the script) so the layout change is scoped to that scene. Don't change the scene layout preset (it deletes layers).

## 4. Verify
In the next review kit: on sheets, the recording is upright, readable and in sync with the words. There's no browser bar, no white frame and no frozen hold > 1 s (`qa.py`), and the face is back after the recording.

## Lessons learned
- Phone recordings: crop out the keyboard and status bar so the chat fills the card (bigger, sharper). Keep the phone recording larger than any text card next to it.
- Desktop recordings with private chats or contacts: crop to the part that matters instead of blurring.
- Labels for a recording go centred above it, not on top of it.
