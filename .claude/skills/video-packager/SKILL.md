---
name: video-packager
description: Packages a finished video for publishing on Instagram (reel cover + caption), YouTube Shorts (title, cover, description) or long-form YouTube (title options, 3 thumbnail variants for Test & compare, description with chapters and sources, tags, end screen and cards plan, SRT captions file, playlist). Use for "make the thumbnail/cover", "write the title/description/caption", "chapters for the description", "get it ready to post/upload", or stage 12 of video-director. Never posts or uploads without the user's go-ahead.
---
# Video packager

The package gets the click; the video keeps the viewer. Write everything in `edit/<slug>/package.md`. Never upload, publish or post without the user's go-ahead: the user publishes. If they ask you to fill in YouTube Studio through Chrome, confirm the exact fields first and never press Publish/Schedule yourself unless they say so.

## Instagram reel
1. **Cover**: `tools/thumbnail.py exports/<slug>_final.mp4 --at <t> -o assets/<slug>/cover.png --title "Line one|line two" --accent "\$250" --guides`.
   - Title: ≤ 6 words, the promise.
   - The title must sit inside the 3:4 grid crop (`*_guides.png`). Delete the guides file afterwards.
2. **Caption**: hook line / value in 2-5 short lines / CTA ("Save this for when you...", "Follow for more ...") / `Source: ...` / 3-5 specific hashtags.
   - No "Comment X". No emojis unless the user uses them.

## YouTube Short
- **Title** ≤ 60 characters, shown over the video. It's the hook, not a label. Add `#shorts` only if there's room.
- **Description**: 1-2 lines plus "Full video: <title>". Set the Shorts "related video" to the long one when it exists.
- **Cover**: a 1080x1920 frame or custom cover, text in the middle band (avoid the bottom 20% and the right 15%).
- **Loop**: confirm the end flows into the start.
- The same file can be the IG reel. Cross-post with separate captions and no watermark.

## Long-form YouTube
1. **Title**: write 5 options, ≤ 60 characters each, promise first, curiosity without lying, matching the thumbnail without repeating it. Pick one and keep 2 for Test & compare.
2. **Thumbnails** (1280x720 JPEG < 2 MB), make 3 variants:
   - photo variant: `tools/thumbnail.py exports/<slug>_final.mp4 --format long --at <t> --side left --title "I tried this|for 30 days" --accent "30" -o assets/<slug>/thumb_a`
   - design variant: the Remotion `Thumbnail` still (`tools/remotion_render.py Thumbnail props.json -o assets/<slug>/thumb_b --still 0`) with a face cut-out or screenshot; or Figma for complex layouts
   - rules: one face with clear emotion, ≤ 5 words, readable at 320x180 (shrink and look), high contrast, no small UI screenshots
3. **Description**:
   - lines 1-2 are the hook plus the value (shown above "more")
   - then the chapters: `tools/chapters.py build edit/<slug>/chapters.tsv --cutlist edit/<slug>/cutlist.json --video exports/<slug>_final.mp4 -o edit/<slug>/chapters`. Paste `chapters.txt`. The rules are checked: 00:00 first, ≥ 3, each ≥ 10 s. `--embed` also writes chapter markers into the MP4.
   - then links/resources, then `Sources:` from `edit/<slug>/sources.md`, then 2-3 hashtags
4. **Tags**: 5-10, the main phrase first, then variants. Tags matter little, so spend little time on them.
5. **Captions**: upload `edit/<slug>/captions.srt` (`caption_check.py --format long --write-srt`, glossary applied). It's better than auto-captions for brand names.
6. **End screen** (last 20 s, video built with the `EndScreen` composition or space left for it): "best for viewer" video plus subscribe. Note the element positions in `package.md`. **Cards**: 1-3 at the moments the video mentions another video or resource.
7. **Playlist** and the pinned comment (question or resource, not "comment X for Y").

## Checklist (give it to the user, filled in)
- [ ] final file: `qa.py --format <fmt>` pass, reviewers pass (`review/<slug>-vN/MASTER.md`)
- [ ] cover/thumbnails, title (+ alternates), description/caption, chapters, tags, SRT
- [ ] end screen + cards plan (long), related video (Short)
- [ ] clips from this video (`video-clipper`) and their schedule

Log in `NOTES.md`: files, chosen title/thumbnail, date packaged.

## Lessons learned
- YouTube version of a vertical (4:5/1:1) video: re-layout at 1920x1080 rather than pillarboxing: speaker full frame, sliding into the right half only while a card/recording is up. Reuse the vertical graphics through a scale/translate wrapper component and mux the vertical final's audio.
- Thumbnails without a browser: Pillow (`tools/thumbnail.py`); ffmpeg `drawtext` can crash on some builds. Keep the whole head in frame and never let a text box touch the face. Also save a 320 px preview to check readability at feed size.
