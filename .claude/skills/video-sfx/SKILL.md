---
name: video-sfx
description: Sound-effects and music-bed role in Descript for Instagram reels, YouTube Shorts and long-form YouTube. Picks where SFX help (hook hit, whooshes into B-roll and the ending, pops on section/chapter starts, coin on money, clicks under screen recordings), finds them in Descript's free stock library, places them at the right frame and level under the voice. Use for "add sound effects", "find a whoosh", "the ending needs a sound", "add music", or stage 8 of video-director.
---
# Reel sound effects (Descript stock)

SFX are punctuation, not decoration: at most one every ~2.5 s, always under the voice, never on top of a stressed syllable. Read `descript-web` first. Stock items in Descript are free (not AI credits).

**Format**: `sfx_cues.py --format long` spaces cues ≥ 6 s apart. In long-form, sound effects mark chapter cards, B-roll entries, reveals and the end screen, not every sentence. Music changes or drops out at chapter boundaries, sits lower under dense explanation, and fades under the end screen.

## 1. Cue sheet
```
.venv/bin/python -I tools/sfx_cues.py edit/<slug>/words_cut.tsv --events edit/<slug>/events.tsv \
    --keywords "\$250" -o edit/<slug>/sfx_cues.md
```
- `events.tsv` (`time<TAB>type`) comes from the beat sheet: `broll_in`, `proof`, `screen_rec`, `text_pop`, `zoom`, `end`. Without it, `--cuts review/vN/cuts.txt` guesses B-roll from visual changes.
- The script adds the hook hit, section starts ("One/Second/Next"), money words and the end. It keeps the highest-priority cue in every 2.5 s window, and gives search terms, volume and **place-at** time (whooshes start ~0.15 s before the visual so the peak lands on it).
- Edit the sheet with judgement. Drop cues that fight a punchline or repeat the same sound 3+ times. Add one if a visual beat feels silent.

## 2. Find the sound (Descript stock)
- Stock panel > Sound effects, search the terms from the sheet. Audition 3-5 candidates and pick by length (whoosh 0.4-0.8 s, pop/ding < 0.3 s, hit < 1 s), tone (clean, modern, not cartoonish) and no voice in it.
- Reuse the **same** whoosh and the same pop throughout the reel (a sonic signature), and note their stock names in `edit/<slug>/plan.md`.
- If nothing fits, ask the user for a file. Don't download random SFX sites: licence risk.

## 3. Place and level
- Set the playhead at **place at** (click the word in the script, or type the time), select the scene, import, "Add as new layer". Stock items land at the selected scene's start, so check the clip's Start field and correct it numerically.
- Volume: whoosh 45-60%, pop/ding 35-45%, coin 40%, clicks/typing 25-35%, hook hit 40-50%. The voice must stay clearly on top.
- Music bed: Stock > Music, calm lo-fi/corporate without vocals, 20-25% across the whole reel, fade out over the last ~1 s (corner handle). Start it at 0:00 (set the playhead first).
- Ending: whoosh in the last 0.5 s, music fade, then Color dip to black 400 ms, no end card.

## 4. Verify
In the next export's review kit (`video-audio-reviewer` checks this too):
- envelope around each cue: the voice peak is ≥ 6 dB above the SFX peak
- spectrogram: the SFX doesn't mask the consonant of the word it's on
- the music is audible in pauses (around -35 to -30 dB, not -60)
- loudness still hits -14 LUFS after `finish.py`
Listen-check note: you can't hear, so judge by envelope/spectrogram plus the reviewer's checks, and say so in NOTES if a cue needs the user's ears.

## Lessons learned
- Without Chrome (no Descript stock): Remotion's free sounds (`https://remotion.media/whoosh.wav`, `whip`, `ding`, `page-turn`, `mouse-click`, `shutter-modern`), or ElevenLabs sound generation (`/v1/sound-generation`, works on the free tier, max 22 s). The ElevenLabs Music API needs a paid plan.
- Subtle usually works best: SFX peaks around -20..-25 dB before normalising, every SFX with a short fade-out, risers fading into their accent (the "ting") instead of stopping.
- Music beds: avoid clicky or arpeggiated textures and airy noise beds under speech. Check energy above 5 kHz and transients before using a bed.
- Music under speech gets masked, so a bed that starts in a speech gap sounds loud, then gone. Fade in over ~3 s, sit ~27 dB under the voice, run to the end with a 4 s fade-out.
- Loops: length = n×L − (n−1)×crossfade. Check the built loop's duration (one came out 104 s for a 118.6 s video and would have cut out).
- For picking music, render A/B/C previews of the first 25 s at equal loudness.
- A sound whose tail crosses the hook/main join (impact, ting) is mixed in at the ffmpeg join, not inside the hook render.
