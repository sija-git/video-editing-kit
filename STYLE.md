# Style guide: talking-head videos (Instagram reels, YouTube Shorts, long-form YouTube)

These are sensible starting rules for talking-head videos. Change them to fit your own brand, and add references (`video-reference`) for creators whose editing you want to copy. Every skill reads this file: the **shared** rules first, then the section for the video's **format**. If one video needs something different, write the change in that video's `edit/<slug>/plan.md` instead of editing this file. A reference in `references/` overrides this file for the videos that name it.

Formats (pass `--format reel|short|long` to the tools; `tools/reelkit.py` holds the numbers):

| | reel (Instagram) | short (YouTube Shorts) | long (YouTube) |
|---|---|---|---|
| frame | 1080x1920 9:16 | 1080x1920 9:16 | 1920x1080 16:9 (3840x2160 if the source is 4K) |
| fps | 30 | 30 | source fps (24/25/30/60), never converted up |
| length | 30-50 s (limit 90) | 20-50 s (limit 180) | 8-20 min typical |
| loudness | -14 LUFS, ≤ -1 dBTP | -14 LUFS, ≤ -1 dBTP | -14 LUFS, ≤ -1 dBTP |
| pause at cuts / max pause | 0.18 s / 0.30 s | 0.18 s / 0.30 s | 0.25 s / 0.45 s |
| visual change | every 2-4 s | every 2-4 s | every 5-10 s (pattern interrupt) |
| captions | burned in, 2-4 words | burned in, 2-4 words | burned in, minimal: 1-3 words; also upload the SRT; key lines as pills |

## Shared (all formats)
- **Brand**: pick one font family (a heavy weight for titles, bold for text) and two colours (a main text colour plus one accent), with dark panels at 60-65% and rounded corners. Put the font files in `assets/fonts/`. The code defaults are Manrope with white and yellow (`remotion/src/theme.ts`, `tools/reelkit.py`, `tools/finish.py`): change them there to your own.
- **Sound**: voice first. Music 18-22 dB under the voice, fade out at the end. Sound effects are punctuation: whoosh into B-roll, soft pop/ding on section starts, coin on money. Always under the voice. No meme sounds unless it's a joke video.
- **Picture**: no white or black flashes, no smart/sliding transitions, no visible browser tabs or address bar, no rotated clips. Grade once: slight contrast and saturation lift, neutral white balance.
- **Pace**: remove fillers, stutters and abandoned takes. Keep deliberate repetition. No word shorter than 0.08 s (a shorter one was clipped).
- **Proof**: every claim a viewer might doubt gets on-screen proof (`video-researcher`).
- **"Comment X" CTAs**: only if you have an auto-DM set up to answer them.

## reel (Instagram)
- No intro or outro cards. Open on a bold claim, or mid-action, in the first 1-2 s. End on the payoff line, then a whoosh and a short fade. No blank end frames.
- **Header band** (whole reel): 2 lines at the top, title font 60-78 px, white on a black band. Line 1 = series/topic, line 2 = current section. Line 2 swaps at each section start.
- **Captions**: sentence case, 2-4 words, bold text font ~68 px, white with a 3 px black stroke or a 65% block. Accent colour on the key word only. No karaoke colouring. Write numbers as digits. Position lower-middle, 55-65% of the height.
- **Safe zones** (1080x1920): bottom 18% (y > 1575) is the IG caption/username, and the right 12% of the lower half is the buttons. The 3:4 grid crop shows y 240-1680, so keep the cover title inside it.
- **Punch-ins**: 1.15-1.2x on the hook, alternate 1.0 / 1.12 on jump cuts, slow push on long shots. Face visible between every B-roll. B-roll lasts 1.5-4 s. Tool demos use split screen (screen top, face bottom).
- **CTA** in the IG caption ("Save this", "Follow for more ...").

## short (YouTube Shorts)
- Same build as a reel. A finished reel is usually the Short. Differences:
  - **Safe zones**: the bottom ~20% holds the title/channel/subscribe, and the right ~15% holds the buttons from 40% of the height down. Keep the top ~8% clear (search/back icons).
  - **Loop**: Shorts autoplay in a loop. Make the last line flow into the first where possible, and don't end on a fade to black.
  - Can run longer (up to 3 min), but 20-50 s still performs best.
  - **Title** ≤ 60 characters (shown over the video). Pinned comment for links.
  - **Cover**: pick a frame in the app, or a 1080x1920 custom cover. Keep text in the middle band.

## long (YouTube)
- **Structure**:
  - **Hook** 0-30 s: the promise, why it matters, a proof or preview. No logo intro, no "hey guys welcome back".
  - **Body in chapters**, each opening with a chapter card or lower title.
  - **Payoff**, then a **20 s end screen**: say what to watch next, with space for end-screen elements.
- **Retention**: something changes every 5-10 s: punch-in (1.08-1.15x, gentler than reels), B-roll, screen recording, graphic, text pop. Jump cuts are fine. Hold on emotional or important lines.
- **Text**:
  - lower-third name/title once, in the first minute
  - key-phrase pops (3-6 words, title font, main or accent colour, lower or upper third)
  - chapter cards: number + title, 1.5-2 s
  - **Safe area**: keep text inside 90% of the frame. Keep the top-right clear of the YouTube watermark/branding, and the bottom 12% clear while the progress bar shows.
- **Captions**: burned-in minimal subtitles, made with `tools/subtitles.py --preset minimal`:
  - 1-3 words, white Inter SemiBold ~4% of the frame height
  - no box or stroke, a soft dark halo, no punctuation
  - on the chest (~72% height for tight shots)
  Upload the same SRT to YouTube as well.
- **Key lines** (optional): 1-2 per chapter in a dark rounded pill, ALL CAPS, with 1-2 words in the accent colour.
- **Screen recordings**: full screen 16:9, zoom into the region that matters (1.5-2.5x), cursor visible, idle time cut. Face as a picture-in-picture bubble or cut back to camera.
- **Thumbnail** 1280x720 (< 2 MB):
  - face with clear emotion, 3-5 words max, high contrast, readable at phone size
  - not a repeat of the title
  - make 3 variants for YouTube "Test & compare"
- **Title** ≤ 60 characters, the promise first.
- **Description**: the first 2 lines are the hook, then chapters (00:00 first, ≥ 3 chapters, each ≥ 10 s), links and sources.
- **Repurposing**: every long video yields 3-6 Shorts/reels (`video-clipper`).

## linkedin (4:5, 1080x1350)
- Frame 1080x1350. LinkedIn autoplays muted, so captions carry the story; keep them at chest height, never over the face.
- Keep the intro short (≤ 6 s): a one-line hook, visuals that show exactly what's said, the result held ~1 s before the cut.
- Sound subtle: a soft music bed well under the voice (~25 dB), fade in and out; no beds that stop abruptly.
- Loudness: -14 LUFS, ≤ -1 dBTP, like every format.
