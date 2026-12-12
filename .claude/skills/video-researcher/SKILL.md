---
name: video-researcher
description: The researcher role in Google Chrome for Instagram reels, YouTube Shorts and long-form YouTube. Finds credible proof for the video's claims (articles, websites, research papers, social media posts), takes clean screenshots and screen recordings, highlights the exact line or phrase, and zooms in or out of the text so it reads on a phone or TV. Use for "find proof for...", "screenshot the article/tweet/paper", "record the website", "highlight the line", or stage 3 of video-director.
---
# Reel researcher (Claude in Chrome)

Every claim the viewer might doubt (a number, a "studies show", a quote, a price, a tool feature) gets one piece of on-screen proof. The proof must be **real, current, readable on a phone, and highlighted**.

Read the `anthropic-skills:chrome-browser` skill before the first browser step. Work in a new tab, never in the user's open tabs.

## 1. List the claims
From `edit/<slug>/words_cut.tsv` / the beat sheet, list each claim with its timestamp and duration. For each, write the search query and the source type you want, best first:
- **number/statistic**: original study or report > reputable news > company blog
- **tool/price/feature**: the tool's own pricing or feature page
- **"people say X"**: the actual social post (X/LinkedIn/Reddit/IG) with visible engagement
- **research**: the paper's abstract or results line (arXiv, journal, Google Scholar)

## 2. Find and verify
- Search with Chrome, open the source, and confirm the exact sentence says what the reel says. If it doesn't, flag the claim to the director. Don't stretch it.
- Prefer sources < 2 years old, and check the date on the page. No AI-generated content farms, no paywalled text you can't show.
- Log every source in `edit/<slug>/sources.md`: claim, URL, title, publisher, date, exact quote, and capture file. The packager uses it for the IG caption ("Source: ...").

## 3. Make the page camera-ready
- Viewport: resize the window to ~1280 wide (desktop articles) or use mobile emulation for social posts. Zoom the page to 125-150% (`document.body.style.zoom` or Ctrl +) so the text is big before capturing.
- Run `tools/highlight.js` with the javascript tool after setting `PHRASE`. It hides cookie banners, sticky headers and chat widgets, wraps the phrase in a yellow mark, scrolls it to ~40% of the viewport, and returns the line's box in screenshot pixels.
- Dark-mode sites: fine, but keep the highlight readable (yellow with black text).
- Social posts: blur or crop private individuals' handles/faces unless they're public figures or the post's author is the point.
- Take the screenshot with the browser screenshot tool (viewport only, so no tabs or address bar) and save it as `assets/<slug>/proof/<n>_<slug>.png`. If the browser UI got in, crop it with `--crop-top`.

## 4. Highlight and zoom (screenshot → reel card)
```
.venv/bin/python -I tools/proof_card.py assets/<slug>/proof/1_stat.png --box X,Y,W,H \
    -o assets/<slug>/proof/1_stat --style marker --source "Gartner, Mar 2026" [--size 1080x960]
```
- Output: `.png` (still) and `.mp4`. The video holds the whole page for 0.6 s (context), sweeps the highlight across the line, then eases in until the line fills ~85% of the width (zoom out = full page, zoom in = the line).
- Styles: `marker` (articles), `box` (UI, prices, tweets), `underline` (papers).
- `--size 1080x960` makes the top half for a split-screen with the face below. `--still` gives the image only.
- `--dur` = how long the line is spoken (from `words_cut.tsv`), usually 2-3 s.
- Long-form: `--size 1920x1080`. Proof can stay on screen longer (3-6 s), and a slow scroll-and-highlight recording works well as B-roll. Put the source chip on every card, and list all sources in the description (`video-packager`).

## 5. Screen recordings with the highlight
For scrolling to a passage, or using a tool live:
- Start the extension's GIF recorder, then do the action slowly: scroll, pause 1 s on the highlighted line, click. Stop it, and save to `assets/<slug>/sr/<n>_<slug>.gif`.
- Run `.venv/bin/python -I tools/screenrec_prep.py <gif> -o assets/<slug>/sr/<n>_<slug>.mp4 --drop-idle --crop-top <px> --zoom-box X,Y,W,H --zoom-at <s>`. It removes idle frames, crops the browser bar and eases into the highlighted region. Then hand off to `video-screenshare` for placement.

## 6. Check before hand-off
Look at each PNG and 3 frames of each MP4. Check that it's readable at phone size (open the PNG scaled to 360 px wide: can you read the highlighted line?), that there's no browser chrome, no cookie banner and no personal data, and that the source chip is right. Add each to the beat sheet with its time.

## Lessons learned
- Without Chrome connected: capture a site with Remotion's `chrome-headless-shell --headless --screenshot --window-size=1280,800`, a fresh `--user-data-dir` every run (a reused profile hung), and a `timeout`. Crop out cookie banners.
- Verify a claim from the page text (`curl ... | sed 's/<[^>]*>//g' | grep`) and put the source on the card.
- Reference videos: `yt-dlp` (ask the user first). If you download the yt-dlp binary itself, use a long timeout and check the file size before running it (a short timeout can leave a half-downloaded file).
