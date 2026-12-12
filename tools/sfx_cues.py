#!/usr/bin/env python3
"""Draft a sound-effect cue sheet for a cut: where an SFX helps, what to search for in
Descript's stock library, and at what volume.

Usage: python -I tools/sfx_cues.py words_cut.tsv [--cuts review/vN/cuts.txt]
       [--events events.tsv] [--keywords "$250,BrandName"] [--min-gap 2.5] [-o sfx_cues.md]

events.tsv (optional, from the edit plan): time <tab> type, type one of
broll_in, broll_out, text_pop, screen_rec, proof, zoom, end.
Rules: the hook gets one hit; section starts ("One/Second/Next") get a soft click/ding;
money/number words get a coin/cash ding; B-roll and proof cards get a whoosh starting
~0.15 s BEFORE the visual; screen recordings get quiet mouse clicks/typing; the end gets a
whoosh + music fade. Never more than one SFX per --min-gap seconds (priority wins), never
louder than the voice.
"""
import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reelkit  # noqa: E402

# type: (Descript stock search terms, volume %, lead seconds before the moment, priority)
LIB = {
    "hook":       ("impact hit, boom subtle, bass drop", 45, 0.0, 5),
    "end":        ("whoosh swoosh, flash whoosh", 60, 0.25, 5),
    "proof":      ("whoosh short, swish, paper slide", 50, 0.15, 4),
    "broll_in":   ("whoosh short, swish transition", 45, 0.15, 3),
    "screen_rec": ("mouse click, keyboard typing soft", 30, 0.0, 2),
    "section":    ("pop, click ui, ding soft", 40, 0.05, 3),
    "money":      ("cash register, coin ding, ka-ching", 40, 0.05, 3),
    "text_pop":   ("pop bubble, ui pop", 35, 0.05, 2),
    "zoom":       ("whoosh tiny, swipe", 30, 0.1, 1),
    "broll_out":  ("swish soft", 30, 0.1, 1),
}
SECTION = re.compile(r"^(one|two|three|first|second|third|next|finally|step|number)\b", re.I)
MONEY = re.compile(r"(\$|\bdollars?\b|\bfree\b|\bk\b|%)", re.I)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("words")
    ap.add_argument("--cuts")
    ap.add_argument("--events")
    ap.add_argument("--keywords", default="")
    ap.add_argument("--format", default="reel", help="reel | short | long (long: min gap 6 s)")
    ap.add_argument("--min-gap", type=float, default=None)
    ap.add_argument("-o", "--out", default="sfx_cues.md")
    a = ap.parse_args()
    a.min_gap = a.min_gap if a.min_gap is not None else (6.0 if a.format == "long" else 2.5)

    W = reelkit.read_words(a.words)
    cand = []  # (time, type, why)
    if W:
        cand.append((W[0]["start"], "hook", f"first word \"{W[0]['word']}\""))
        cand.append((W[-1]["end"] + 0.05, "end", "after the last word"))
    keys = [k.strip().lower() for k in a.keywords.split(",") if k.strip()]
    for i, w in enumerate(W):
        prev_end = W[i - 1]["word"].rstrip()[-1:] in ".?!" if i else True
        if prev_end and SECTION.match(w["word"]):
            cand.append((w["start"], "section", f"\"{w['word']}\" starts a point"))
        if MONEY.search(w["word"]) or any(k in w["word"].lower() for k in keys if k.startswith("$")):
            cand.append((w["start"], "money", f"\"{w['word']}\""))
    if a.events:
        for line in Path(a.events).read_text().splitlines():
            parts = line.split("\t")
            if len(parts) >= 2 and re.match(r"^[\d.]+$", parts[0]) and parts[1].strip() in LIB:
                cand.append((float(parts[0]), parts[1].strip(), "event"))
    elif a.cuts:
        for line in Path(a.cuts).read_text().splitlines():
            if re.match(r"^[\d.]+$", line.strip()):
                cand.append((float(line), "broll_in", "visual change in cuts.txt (check it is B-roll)"))

    # spacing: keep the highest priority cue in every --min-gap window
    cand.sort(key=lambda c: (-LIB[c[1]][3], c[0]))
    chosen = []
    for c in cand:
        if all(abs(c[0] - d[0]) >= a.min_gap for d in chosen) or c[1] in ("hook", "end"):
            chosen.append(c)
    chosen.sort()
    md = [f"# SFX cue sheet: {Path(a.words).name}", "",
          "Place each in Descript: put the playhead at **place at**, Stock > Sound effects, search "
          "the terms, add as a new layer, set volume. Listen to every cue against the voice.", "",
          "| # | place at | moment | type | search terms | vol | why |", "|---|---|---|---|---|---|---|"]
    for k, (t, typ, why) in enumerate(chosen, 1):
        terms, vol, lead, _ = LIB[typ]
        md.append(f"| {k} | {reelkit.ts(max(0.0, t - lead))} | {reelkit.ts(t)} | {typ} | {terms} | "
                  f"{vol}% | {why} |")
    md += ["", f"{len(chosen)} cues from {len(cand)} candidates (min gap {a.min_gap}s). "
           "Drop any cue that lands on a stressed syllable or feels like a gimmick."]
    Path(a.out).write_text("\n".join(md) + "\n")
    print(f"{len(chosen)} cues -> {a.out}")


if __name__ == "__main__":
    main()
