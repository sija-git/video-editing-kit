---
name: video-transcriber
description: The transcriber role in Descript, for Instagram reels, YouTube Shorts and long-form YouTube. Makes the captions match the speaker exactly (timing on the syllable, correct words and brand spellings, chunking per format, speaker labels), checking Descript's SRT against Whisper, fixing captions in the Descript editor, rendering a Remotion caption layer, or writing the SRT file to upload to YouTube. Use for "fix the subtitles", "captions are out of sync", "caption typos", "match subtitles to the speaker", "SRT for YouTube", or stage 7 of video-director.
---
# Reel transcriber (Descript captions)

Descript's captions follow its transcript's word alignment. So matching subtitles to the speaker means three things: the transcript words are right, each word's timing sits on the audio, and the caption layer chunks and styles them to `STYLE.md`. Read the `descript-web` skill first.

## 0. Style
If you've added references (`video-reference`), read `references/INDEX.md` and each "Steal this" list before styling, and follow them. Otherwise use `STYLE.md`.
- **Subtitles** (the default `minimal` preset):
  - 1-3 words, white Inter SemiBold, ~4% of the frame height
  - no box or stroke, just a soft dark halo, so it stays readable on bright sets
  - no punctuation, natural casing
  - on the chest, below the chin (~72% height for tight framing)
- **Key lines** (optional): the 1-2 most important lines per chapter can also get a dark rounded ALL-CAPS pill with accent-colour words (`video-animator`). Some creators skip subtitles and use only these pills.
- Reels/Shorts can use `--preset bold` (2-4 words, outlined) or `minimal`. Follow the video's references if it names any.

## Fastest path: subtitles from word timings
```
.venv/bin/python -I tools/subtitles.py edit/<slug>/words_cut.tsv -o edit/<slug>/subs --glossary edit/<slug>/glossary.txt \
    --burn exports/<slug>_cut.mp4 --video-out exports/<slug>_subtitled.mp4      # --preset minimal (default) | bold
```
- Writes `subs.srt` (plain; upload it to YouTube as the captions track too) and `subs.ass` (styled), and burns the ASS into the video with ffmpeg. That's minutes, versus much longer for a Remotion render.
- Fonts come from `assets/fonts/` (Inter).
- Captions hold through gaps under 1 s, because transcripts time numbers like "$250" far too short.
- Check: extract 4+ frames across the video (bright and dark backgrounds, tight and wide shots) and look. The text must read clearly, sit below the chin, and stay clear of the mic and hands where possible. Change `y`/`size_h` in the preset if a set needs it, and note it in `edit/<slug>/plan.md`.
- Re-run after every re-cut: `words_cut.tsv` changes with the cut.

**Formats** (only when no reference style applies):
- **reel / short**: burned-in captions, 2-4 words, `--format reel` (the default).
- **long**: no burned-in captions by default. Deliver an SRT for YouTube: `caption_check.py ... --format long --write-srt edit/<slug>/captions.srt` gives ~10 words per caption, 2 lines of ≤ 42 characters, glossary spellings, synced to Whisper. Key phrases go on screen as text pops (`video-animator`), not as captions.

## 1. Get both transcripts
- Descript: `export_transcript` (MCP, format `srt`) or `POST /export/transcript` → `edit/<slug>/descript.srt`. Free.
- Ground truth from the latest export: `tools/build_kit.py` (gives `review/vN/words.tsv`) or `tools/transcribe.py exports/<slug>_vN.mp4 -o edit/<slug>/words_export.tsv --glossary edit/<slug>/glossary.txt`.
- Keep `edit/<slug>/glossary.txt` current: brand and people names, and `wrong = Right` pairs from past mistakes (for example `acme corp = AcmeCorp`, `chat gpt = ChatGPT`).

## 2. Check
```
.venv/bin/python -I tools/caption_check.py edit/<slug>/descript.srt review/vN/words.tsv \
    --glossary edit/<slug>/glossary.txt -o edit/<slug>/caption_check.md
```
It reports:
- **timing**: caption start more than 0.10 s off the spoken word.
- **holes**: spoken words with no caption (often a misaligned word).
- **spelling**: near-misses of glossary terms.
- **too long**: over 4 words or 24 characters.
- **flash**: on screen < 0.3 s.
- **number**: numbers written as words.
- **speakers**: when the SRT has more than one speaker label.
Whisper isn't gospel. If the two disagree on a word, listen (spectrogram + envelope in the kit), or zoom into `sheets/` for lip movement.

## 3. Fix in Descript (web editor via Chrome)
- **Wrong word, right timing**: select the word, toolbar **Correct**, type the right text. Correct keeps the audio. Don't type over the word in the script: that edits the media and can trigger AI speech. Use digits ("ten" → 10, "fourteen-day" → 14-day) and brand spellings.
- **Word timing off / caption hole**: in the timeline's word track, drag the word's edges onto its sound (zoom the timeline in; the waveform shows the onset). If a word is missing from the transcript entirely, Correct the neighbouring word to include it ("less than" → "less than $250") so the caption shows it.
- **Speaker labels**: when there's more than one voice, assign speakers in the transcript (speaker label at the paragraph start). Captions follow the transcript speaker. Style the second speaker differently (yellow, or a different position) only if the reel is a dialogue. With one speaker, remove speaker names from captions.
- **Caption layer style** (select the caption layer, apply to All scenes): the caption font from `STYLE.md` ~68 px (at 1080 wide), white, words per caption 2-4 (max ~24 chars), sentence case, active-word colour OFF, 3 px black stroke or Block background black 65%, position lower-middle (y ≈ 55-65% of the height). Keep it clear of the bottom 18% and the right 12%.
- **Key word in the accent colour**: only if the caption layer supports per-word colour without credits. Otherwise skip it and say so in NOTES.
- One caption layer only. Delete duplicates.

## 4. Verify
Export the SRT again, re-run `caption_check.py`, and get zero timing, hole and spelling issues. Then check 3 random sheets from the next review kit: the caption on screen matches the word being said in that frame.

## Option: Remotion caption layer (per-word yellow, exact timing)
Descript can't colour single words without credits. The Remotion `Captions` composition can: 2-4 word pages, white with a 6 px stroke or a 65% block, yellow keywords, a pop per page, and kept out of the IG zones. It's timed from Whisper (`words_cut.tsv` / the export's `words.tsv`) or from the Descript SRT.
```
{"duration": "auto", "words": "review/vN/words.tsv", "keywords": ["$250", "BrandName"], "style": {"size": 68, "box": false}}
.venv/bin/python -I tools/remotion_render.py Captions edit/<slug>/captions_props.json -o exports/<slug>_captions.mov --alpha
```
Add the `.mov` as the top layer in Descript at 0:00 (turn the Descript captions off), or use the `captions` prop of the Remotion `Reel` assembly. Fix the words first: the `words` file must carry the corrected spellings (apply the glossary, or edit the TSV).

## Fallback: burned-in captions
If Descript captions can't be fixed (or the reel never goes through Descript), build a re-timed SRT from Whisper with the caption text's spelling:
`caption_check.py ... --write-srt edit/<slug>/captions.srt`, then `tools/finish.py ... --srt edit/<slug>/captions.srt` (`video-finisher`). Turn off the Descript captions first or they'll show twice.

## Lessons learned
- A user-supplied SRT is the source of truth. Spread each cue's time over its words by length, then apply a fix list: brand names (Descript often mishears product and brand names), numbers as digits, and a full stop where a sentence ends without one (otherwise two sentences share a caption: "much better So this").
- Force a caption break with a trailing comma on the last word (the display strips it), e.g. to keep "is a powerful combination" on its own.
- When dropping words inside a time range, use a small tolerance at the edges (float times dropped "is" at 113.31).
