#!/usr/bin/env python3
"""Detect silences/pauses from the audio level (not Whisper), with an adaptive threshold.

Usage: python -I tools/silences.py MEDIA [-o silences.tsv] [--min 0.25] [--thr auto|-40]
       [--envelope envelope_10ms.tsv] [--words words.tsv]

Output TSV: start, end, dur, kind. kind = lead / tail / pause (between words) / gap (inside a
Whisper word: often a clipped or stretched word). Prints the threshold it used.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reelkit  # noqa: E402


def find_runs(env, thr, hop, min_dur):
    runs, start = [], None
    for i, v in enumerate(list(env) + [0.0]):
        quiet = v < thr if i < len(env) else False
        if quiet and start is None:
            start = i
        elif not quiet and start is not None:
            if (i - start) * hop >= min_dur:
                runs.append((start * hop, i * hop))
            start = None
    return runs


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("media")
    ap.add_argument("-o", "--out", default="silences.tsv")
    ap.add_argument("--min", type=float, default=0.25, help="minimum silence length (s)")
    ap.add_argument("--thr", default="auto", help="dBFS threshold or 'auto'")
    ap.add_argument("--envelope", help="also write the 10ms RMS envelope TSV here")
    ap.add_argument("--words", help="words.tsv to label each silence")
    a = ap.parse_args()

    hop = 0.01
    env = reelkit.envelope(reelkit.load_audio(a.media), hop=hop)
    if a.thr == "auto":
        thr, floor, speech = reelkit.auto_threshold(env)
    else:
        thr, floor, speech = float(a.thr), None, None
    runs = find_runs(env, thr, hop, a.min)
    words = reelkit.read_words(a.words) if a.words else []
    total = len(env) * hop
    lines = []
    for s, e in runs:
        kind = "pause"
        if s <= 0.02:
            kind = "lead"
        elif e >= total - 0.02:
            kind = "tail"
        elif any(w["start"] + 0.05 < s and e < w["end"] - 0.05 for w in words):
            kind = "gap"
        lines.append(f"{s:.2f}\t{e:.2f}\t{e - s:.2f}\t{kind}")
    Path(a.out).write_text("start\tend\tdur\tkind\n" + "\n".join(lines) + "\n")
    if a.envelope:
        Path(a.envelope).write_text("".join(f"{i * hop:.2f}\t{v:.1f}\n" for i, v in enumerate(env)))
    removable = sum(float(l.split("\t")[2]) for l in lines)
    msg = f"threshold {thr:.1f} dBFS"
    if floor is not None:
        msg += f" (room tone {floor:.1f}, speech {speech:.1f})"
    print(f"{msg}; {len(lines)} silences >= {a.min}s, {removable:.1f}s of {total:.1f}s -> {a.out}")


if __name__ == "__main__":
    main()
