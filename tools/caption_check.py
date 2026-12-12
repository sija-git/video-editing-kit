#!/usr/bin/env python3
"""Check captions (Descript SRT) against what is actually said and when (Whisper words).

Usage: python -I tools/caption_check.py captions.srt words.tsv [--glossary glossary.txt]
       [--max-words 4] [--max-chars 24] [--offset 0.10] [-o caption_check.md]
       [--write-srt fixed.srt]

Finds:
- timing: caption starts more than --offset before/after the first spoken word it shows
  (subtitles must land on the syllable, not before or after it)
- holes: spoken words with no caption on screen (e.g. the "$250" gap)
- spelling: words close to a glossary term but not equal (AcmeCorp vs "acme corp"),
  plus glossary "wrong = Right" pairs
- style: captions longer than --max-words / --max-chars, shorter than 0.3 s on screen,
  numbers written as words (ten -> 10)
--write-srt writes a re-timed, re-chunked SRT built from the Whisper timings with the
caption text's spelling (fallback for burning in with finish.py --srt).
"""
import argparse
import difflib
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reelkit  # noqa: E402

NUM_WORDS = {"zero": "0", "two": "2", "three": "3", "four": "4", "five": "5", "six": "6",
             "seven": "7", "eight": "8", "nine": "9", "ten": "10", "twenty": "20", "fifty": "50",
             "hundred": "100", "thousand": "1,000"}


def t2s(t):
    h, m, s = t.replace(",", ".").split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def s2t(x):
    ms = int(round(x * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def read_srt(path):
    caps = []
    for block in re.split(r"\n\s*\n", Path(path).read_text(encoding="utf-8-sig").strip()):
        lines = block.strip().splitlines()
        tl = next((i for i, l in enumerate(lines) if "-->" in l), None)
        if tl is None:
            continue
        a, b = [x.strip() for x in lines[tl].split("-->")]
        text = " ".join(lines[tl + 1:]).strip()
        m = re.match(r"^([A-Z][\w .'-]{0,30}):\s+(.*)$", text)   # Descript speaker label "Name: ..."
        speaker, text = (m[1], m[2]) if m else ("", text)
        caps.append({"start": t2s(a), "end": t2s(b.split()[0]), "text": text, "speaker": speaker})
    return caps


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("srt")
    ap.add_argument("words")
    ap.add_argument("--glossary")
    ap.add_argument("--format", default="reel", help="reel | short | long (long = YouTube SRT: "
                    "~10 words, 2 lines of 42 chars)")
    ap.add_argument("--max-words", type=int, default=None)
    ap.add_argument("--max-chars", type=int, default=None)
    ap.add_argument("--offset", type=float, default=0.10)
    ap.add_argument("-o", "--out", default="caption_check.md")
    ap.add_argument("--write-srt")
    a = ap.parse_args()
    F = reelkit.fmt(a.format)
    a.max_words = F["caption_words"] if a.max_words is None else a.max_words
    a.max_chars = F["caption_chars"] if a.max_chars is None else a.max_chars

    caps = read_srt(a.srt)
    W = reelkit.read_words(a.words)
    terms, wrong = [], {}
    if a.glossary:
        for line in Path(a.glossary).read_text().splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" in line:   # "wrong spelling = Right"
                bad, good = [x.strip() for x in line.split("=", 1)]
                wrong[bad.lower()] = good
                terms.append(good)
            else:
                terms.append(line)

    # align caption tokens to Whisper tokens
    ctoks, cidx = [], []
    for k, c in enumerate(caps):
        for t in c["text"].split():
            ctoks.append(reelkit.norm(t))
            cidx.append(k)
    wtoks = [reelkit.norm(w["word"]) for w in W]
    sm = difflib.SequenceMatcher(a=ctoks, b=wtoks, autojunk=False)
    first_word = {}
    covered = set()
    for blk in sm.get_matching_blocks():
        for o in range(blk.size):
            k = cidx[blk.a + o]
            first_word.setdefault(k, blk.b + o)
            covered.add(blk.b + o)

    rows = []
    for k, c in enumerate(caps):
        n = len(c["text"].split())
        if k in first_word:
            d = c["start"] - W[first_word[k]]["start"]
            if abs(d) > a.offset:
                rows.append((c["start"], "timing", f"\"{c['text']}\" {'late' if d > 0 else 'early'} "
                             f"by {abs(d):.2f}s", f"start at {W[first_word[k]]['start']:.2f}"))
        if n > a.max_words or len(c["text"]) > a.max_chars:
            rows.append((c["start"], "too long", f"\"{c['text']}\" ({n} words, {len(c['text'])} chars)",
                         f"split to <= {a.max_words} words"))
        if c["end"] - c["start"] < 0.3:
            rows.append((c["start"], "flash", f"\"{c['text']}\" on screen {c['end'] - c['start']:.2f}s",
                         "merge with neighbour"))
        for tok in c["text"].split():
            low = reelkit.norm(tok)
            if low in NUM_WORDS:
                rows.append((c["start"], "number", tok, f"write {NUM_WORDS[low]}"))
            if low in wrong:
                rows.append((c["start"], "spelling", tok, wrong[low]))
            elif terms and len(low) > 3:
                close = difflib.get_close_matches(low, [reelkit.norm(t) for t in terms], n=1, cutoff=0.84)
                if close and close[0] != low and close[0][0] == low[0]:
                    good = next(t for t in terms if reelkit.norm(t) == close[0])
                    rows.append((c["start"], "spelling", tok, good))
    # spoken words never captioned (and not inside any caption's time span)
    for i, w in enumerate(W):
        on_screen = any(c["start"] - 0.05 <= w["start"] <= c["end"] for c in caps)
        if i not in covered and not on_screen:
            rows.append((w["start"], "hole", f"\"{w['word']}\" spoken, no caption", "add/realign"))
    speakers = sorted({c["speaker"] for c in caps if c["speaker"]})
    if len(speakers) > 1:
        rows.append((0.0, "speakers", ", ".join(speakers), "check each caption's speaker matches the "
                     "voice; style speakers differently (colour/position)"))
    rows.sort()
    md = [f"# Caption check: {Path(a.srt).name} vs {Path(a.words).name}", "",
          f"{len(caps)} captions, {len(W)} spoken words, {len(rows)} issues", "",
          "| # | time | type | problem | fix |", "|---|---|---|---|---|"]
    md += [f"| {k} | {reelkit.ts(t)} | {typ} | {p} | {f} |" for k, (t, typ, p, f) in enumerate(rows, 1)]
    Path(a.out).write_text("\n".join(md) + "\n")
    print(f"{len(rows)} issues -> {a.out}")

    if a.write_srt:
        # rebuild from Whisper timing; take spelling from the caption tokens when aligned
        spell = {}
        for blk in sm.get_matching_blocks():
            for o in range(blk.size):
                spell[blk.b + o] = None
        flat = [t for c in caps for t in c["text"].split()]
        for tag, i1, i2, j1, j2 in sm.get_opcodes():
            if tag in ("equal", "replace") and i2 - i1 == j2 - j1:
                for o in range(i2 - i1):
                    spell[j1 + o] = flat[i1 + o]
        out, chunk = [], []
        for i, w in enumerate(W):
            tok = spell.get(i) or w["word"]
            tok = wrong.get(reelkit.norm(tok), tok)
            chunk.append((w, tok))
            end_sentence = tok.endswith((".", "?", "!", ","))
            nxt_gap = W[i + 1]["start"] - w["end"] if i + 1 < len(W) else 9
            if len(chunk) >= a.max_words or end_sentence or nxt_gap > (0.35 if a.format != "long" else 0.7) or \
                    len(" ".join(t for _, t in chunk)) >= a.max_chars - 4:
                out.append(chunk)
                chunk = []
        if chunk:
            out.append(chunk)
        # no orphans: a 1-word caption joins its neighbour when it fits
        merged = []
        for ch in out:
            if merged and (len(ch) == 1 or len(merged[-1]) == 1) and \
                    not merged[-1][-1][1].endswith((".", "?", "!")) and \
                    len(merged[-1]) + len(ch) <= a.max_words and \
                    len(" ".join(t for _, t in merged[-1] + ch)) <= a.max_chars and \
                    ch[0][0]["start"] - merged[-1][-1][0]["end"] < 1.0:
                merged[-1] = merged[-1] + ch
            else:
                merged.append(ch)
        out = merged
        srt = []
        for k, ch in enumerate(out, 1):
            st = ch[0][0]["start"]
            en = out[k][0][0]["start"] if k < len(out) and out[k][0][0]["start"] - ch[-1][0]["end"] < 0.35 \
                else ch[-1][0]["end"] + 0.15
            text = " ".join(t for _, t in ch).rstrip(",.")
            if len(text) > 42 and a.max_chars > 42:   # YouTube style: break into 2 lines
                words_ = text.split()
                cut = min(range(1, len(words_)), key=lambda i: abs(len(" ".join(words_[:i])) - len(text) / 2))
                text = " ".join(words_[:cut]) + "\n" + " ".join(words_[cut:])
            srt.append(f"{k}\n{s2t(st)} --> {s2t(max(en, st + 0.3))}\n{text}\n")
        Path(a.write_srt).write_text("\n".join(srt))
        print(f"re-timed SRT ({len(out)} captions) -> {a.write_srt}")


if __name__ == "__main__":
    main()
