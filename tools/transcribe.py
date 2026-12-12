#!/usr/bin/env python3
"""Word-level transcript with faster-whisper -> words.tsv (start, end, prob, word).

Usage: .venv/bin/python -I tools/transcribe.py MEDIA [-o words.tsv] [--model small.en]
       [--glossary edit/<slug>/glossary.txt] [--verbatim]

--glossary: one term per line (brand names, people); fed to Whisper as a prompt so it spells
them right. --verbatim primes Whisper to keep "um", "uh" and restarts instead of tidying them
away (needed when hunting mistakes).
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reelkit  # noqa: E402

VERBATIM_PROMPT = "Umm, so, uh, I- I was like, hmm, you know, the the thing is, um, okay."


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("media")
    ap.add_argument("-o", "--out", default="words.tsv")
    ap.add_argument("--model", default="small.en", help="tiny.en/base.en/small.en/medium.en/large-v3")
    ap.add_argument("--language", default="en")
    ap.add_argument("--glossary", help="file with one term per line")
    ap.add_argument("--verbatim", action="store_true", help="keep fillers and false starts")
    ap.add_argument("--segments", help="also write sentence segments TSV here")
    a = ap.parse_args()
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        sys.exit("faster-whisper missing: .venv/bin/pip install faster-whisper")

    prompt = []
    if a.verbatim:
        prompt.append(VERBATIM_PROMPT)
    if a.glossary:
        terms = [t.split("=")[0].strip() for t in Path(a.glossary).read_text().splitlines()
                 if t.strip() and not t.startswith("#")]
        prompt.append("Names: " + ", ".join(terms) + ".")

    wav = Path(a.out).with_suffix(".16k.wav")
    reelkit.ffmpeg("-i", a.media, "-vn", "-ac", "1", "-ar", "16000", wav)
    model = WhisperModel(a.model, device="cpu", compute_type="int8")
    segments, info = model.transcribe(
        str(wav), language=a.language, word_timestamps=True, vad_filter=False,
        condition_on_previous_text=False, initial_prompt=" ".join(prompt) or None)
    rows, segs = [], []
    for s in segments:
        segs.append(f"{s.start:.2f}\t{s.end:.2f}\t{s.text.strip()}")
        for w in s.words or []:
            rows.append(f"{w.start:.2f}\t{w.end:.2f}\t{w.probability:.2f}\t{w.word.strip()}")
    Path(a.out).write_text("\n".join(rows) + "\n")
    if a.segments:
        Path(a.segments).write_text("\n".join(segs) + "\n")
    wav.unlink(missing_ok=True)
    print(f"{len(rows)} words, {info.duration:.1f}s -> {a.out}")


if __name__ == "__main__":
    main()
