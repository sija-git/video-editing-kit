#!/usr/bin/env python3
"""Find Short/Reel candidates inside a long video's transcript (repurposing).

Usage: python -I tools/clip_finder.py words.tsv [--media long.mp4] [--min 20 --max 55]
       [--top 12] [-o edit/<slug>/clips.md]

Each candidate is a run of whole sentences, scored on:
- hook: the first sentence is short and has a number, a question, "you", or a strong word
  (mistake, secret, never, stop, why, how, best, worst, biggest, truth...)
- stands alone: doesn't open by pointing back ("and", "but", "so", "this", "that", "it"...)
- clean ending: ends on a full stop/question/exclamation
- delivery: words per second in the lively range; louder-than-average voice (with --media)
Overlapping candidates are dropped (best first). This is a shortlist: read each one and
judge "would a stranger get value from this alone in 3 seconds?" before cutting it.
Writes clips.md (ranked, with text) and clips.tsv (start, end, score, first line).
"""
import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reelkit  # noqa: E402

STRONG = set("mistake mistakes secret secrets never always stop why how best worst biggest truth "
             "nobody everyone actually real wrong fail failed failing money free hack exactly "
             "only stupid easiest fastest proven".split())
BACKREF = set("and but so because which that this these those it they he she also then or plus".split())


def sentences(W):
    out, cur = [], []
    for w in W:
        cur.append(w)
        if re.search(r"[.?!]$", w["word"]):
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("words")
    ap.add_argument("--media")
    ap.add_argument("--min", type=float, default=20.0)
    ap.add_argument("--max", type=float, default=55.0)
    ap.add_argument("--top", type=int, default=12)
    ap.add_argument("-o", "--out", default="clips.md")
    a = ap.parse_args()

    W = reelkit.read_words(a.words)
    S = sentences(W)
    env = None
    if a.media:
        import numpy as np
        env = reelkit.envelope(reelkit.load_audio(a.media))
        speech_ref = float(np.percentile(env, 75))
    cands = []
    for i in range(len(S)):
        first = S[i]
        ftoks = [reelkit.norm(w["word"]) for w in first]
        for j in range(i, len(S)):
            st, en = S[i][0]["start"], S[j][-1]["end"]
            d = en - st
            if d > a.max:
                break
            if d < a.min:
                continue
            words = [w for s in S[i:j + 1] for w in s]
            text = " ".join(w["word"] for w in words)
            score, why = 0.0, []
            if len(first) <= 14:
                score += 1.0
                why.append("short opener")
            if any(re.search(r"\d|\$|%", w["word"]) for w in first):
                score += 1.5
                why.append("number in hook")
            if first[-1]["word"].endswith("?"):
                score += 1.2
                why.append("question hook")
            if "you" in ftoks or "your" in ftoks:
                score += 0.6
                why.append("speaks to 'you'")
            hits = STRONG & set(ftoks)
            if hits:
                score += 1.0 + 0.3 * (len(hits) - 1)
                why.append("strong: " + ",".join(sorted(hits)))
            if ftoks and ftoks[0] in BACKREF:
                score -= 2.0
                why.append("opens with a back-reference")
            if not re.search(r"[.?!]$", words[-1]["word"]):
                score -= 1.0
            wps = len(words) / d
            if 2.4 <= wps <= 3.8:
                score += 0.5
            gaps = [b["start"] - x["end"] for x, b in zip(words, words[1:])]
            if gaps and max(gaps) > 1.5:
                score -= 0.8
                why.append("long pause inside")
            if env is not None:
                seg = env[int(st * 100):int(en * 100)]
                if len(seg):
                    lv = float(seg[seg > speech_ref - 20].mean()) if (seg > speech_ref - 20).any() else -99
                    if lv > speech_ref - 3:
                        score += 0.5
                        why.append("energetic delivery")
            score += 0.3 * (1 - abs(d - 35) / 35)   # gentle preference for ~35 s
            cands.append((round(score, 2), st, en, text, why))
    cands.sort(key=lambda c: -c[0])
    chosen = []
    for c in cands:
        if all(c[2] <= o[1] or c[1] >= o[2] for o in chosen):
            chosen.append(c)
        if len(chosen) >= a.top:
            break
    md = [f"# Clip candidates from {Path(a.words).name}", "",
          "Ranked shortlist. For each: would a stranger get it in 3 s, and get value alone? "
          "Then cut it with `cutlist.py --range START END --format short`.", ""]
    rows = []
    for k, (score, st, en, text, why) in enumerate(chosen, 1):
        md += [f"## {k}. {reelkit.ts(st)}-{reelkit.ts(en)} ({en - st:.0f} s), score {score}",
               f"_{'; '.join(why) or '-'}_", "", f"> {text}", ""]
        rows.append(f"{st:.2f}\t{en:.2f}\t{score}\t{text[:80]}")
    Path(a.out).write_text("\n".join(md))
    Path(a.out).with_suffix(".tsv").write_text("start\tend\tscore\topening\n" + "\n".join(rows) + "\n")
    print(f"{len(chosen)} candidates -> {a.out}, {Path(a.out).with_suffix('.tsv').name}")


if __name__ == "__main__":
    main()
