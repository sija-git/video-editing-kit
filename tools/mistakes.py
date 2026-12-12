#!/usr/bin/env python3
"""Find mistakes in a take from words.tsv: fillers, stutters, repeated phrases (retakes),
false starts and mumbled words. Writes a removals.tsv draft for cutlist.py.

Usage: python -I tools/mistakes.py words.tsv [-o removals.tsv] [--report mistakes.md]
       [--window 12] [--soft]

Rule for retakes: the LAST take wins. If a phrase is said, then said again within --window
seconds and --max-gap-words, everything from the start of the first attempt to the start of the second is marked.
The draft is a proposal: read the report, delete lines you disagree with (e.g. deliberate
repetition like "fast, fast") before building the cut.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reelkit  # noqa: E402

FILLERS = {"um", "umm", "uh", "uhh", "erm", "er", "ah", "ahh", "hmm", "mm", "mhm", "eh"}
SOFT_FILLERS = {"basically", "literally", "actually", "like", "so", "okay", "right"}
FILLER_PHRASES = [("you", "know"), ("i", "mean"), ("sort", "of"), ("kind", "of")]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("words")
    ap.add_argument("-o", "--out", default="removals.tsv")
    ap.add_argument("--report", default=None, help="markdown report (default: next to --out)")
    ap.add_argument("--window", type=float, default=12.0, help="max seconds between retakes")
    ap.add_argument("--max-gap-words", type=int, default=8,
                    help="max extra words between two attempts (keeps catchphrases said in "
                         "different sentences from being flagged)")
    ap.add_argument("--min-ngram", type=int, default=3, help="shortest repeated phrase = retake")
    ap.add_argument("--soft", action="store_true", help="also flag soft fillers (like, so, basically)")
    a = ap.parse_args()

    W = reelkit.read_words(a.words)
    toks = [reelkit.norm(w["word"]) for w in W]
    found = []  # (start, end, kind, text, confident)

    def text(i, j):
        return " ".join(w["word"] for w in W[i:j])

    for i, t in enumerate(toks):
        if t in FILLERS:
            found.append((W[i]["start"], W[i]["end"], "filler", W[i]["word"], True))
        elif a.soft and t in SOFT_FILLERS and (i == 0 or W[i]["start"] - W[i - 1]["end"] > 0.15):
            found.append((W[i]["start"], W[i]["end"], "soft filler", W[i]["word"], False))
        if i + 1 < len(toks) and (t, toks[i + 1]) in FILLER_PHRASES:
            found.append((W[i]["start"], W[i + 1]["end"], "filler phrase", text(i, i + 2), False))
        if W[i]["word"].endswith("-") or (W[i]["end"] - W[i]["start"] < 0.08 and W[i]["prob"] < 0.6):
            found.append((W[i]["start"], W[i]["end"], "false start", W[i]["word"], True))
        elif W[i]["prob"] < 0.35 and t not in FILLERS:
            found.append((W[i]["start"], W[i]["end"], "mumbled (check)", W[i]["word"], False))
        # stutter: same word twice in a row ("the the", "I I")
        if i + 1 < len(toks) and t and t == toks[i + 1] and len(t) <= 6:
            found.append((W[i]["start"], W[i + 1]["start"], "stutter", text(i, i + 2), True))

    # retakes: an n-gram repeated soon after -> drop the first attempt (longest n first)
    taken = set()
    for n in range(8, a.min_ngram - 1, -1):
        for i in range(len(toks) - n):
            if any(k in taken for k in range(i, i + n)):
                continue
            gram = toks[i:i + n]
            if not all(gram):
                continue
            for j in range(i + 1, len(toks) - n + 1):
                if W[j]["start"] - W[i]["start"] > a.window or j - i > n + a.max_gap_words:
                    break
                if toks[j:j + n] == gram:
                    found.append((W[i]["start"], W[j]["start"], f"retake ({n}-word repeat)",
                                  f"{text(i, j)}  ->  {text(j, j + n)}…", n >= 4))
                    taken.update(range(i, j))
                    break

    # restart after a long hesitation inside a sentence ("so the tool. … So the tool is")
    for i in range(1, len(W)):
        gap = W[i]["start"] - W[i - 1]["end"]
        if gap > 0.8 and not W[i - 1]["word"].rstrip().endswith((".", "?", "!")):
            found.append((W[i - 1]["end"], W[i]["start"], "hesitation (check restart)",
                          f"…{W[i - 1]['word']} | {W[i]['word']}…", False))

    found.sort()
    out = ["# start\tend\treason   (cutlist.py removes these; delete lines to keep)"]
    rep = [f"# Mistakes in {a.words}", "",
           "| # | time | kind | text | in draft |", "|---|---|---|---|---|"]
    for k, (s, e, kind, txt, sure) in enumerate(found, 1):
        line = f"{s:.2f}\t{e:.2f}\t{kind}: {txt}"
        out.append(line if sure else "# " + line)
        rep.append(f"| {k} | {reelkit.ts(s)}-{reelkit.ts(e)} | {kind} | {txt.replace('|', '/')} | "
                   f"{'yes' if sure else 'no, commented out'} |")
    Path(a.out).write_text("\n".join(out) + "\n")
    report = Path(a.report) if a.report else Path(a.out).with_name("mistakes.md")
    report.write_text("\n".join(rep) + "\n\nUncertain items are commented out in "
                      f"`{Path(a.out).name}`: uncomment to cut them.\n")
    sure = sum(1 for f in found if f[4])
    print(f"{len(found)} findings ({sure} in draft) -> {a.out}, {report}")


if __name__ == "__main__":
    main()
