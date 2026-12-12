#!/usr/bin/env python3
"""Reorder (or drop) segments of a cutlist.json, e.g. to move the best line up as the hook.
Re-times the new timeline and rewrites words_cut.tsv and cutlist.md's keep table order.

Usage: python -I tools/reorder.py cutlist.json "7,1-6,8-"      # segment 7 first, rest in order
       python -I tools/reorder.py cutlist.json "1-4,6-"         # drop segment 5
Numbers are the # column of cutlist.md (1-based). "8-" = 8 to the end.
Run zooms.py again afterwards (the hook is whatever is first now).
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reelkit  # noqa: E402


def parse(order, n):
    out = []
    for part in order.split(","):
        part = part.strip()
        if "-" in part:
            a, b = part.split("-")
            out += range(int(a), (int(b) if b else n) + 1)
        elif part:
            out.append(int(part))
    bad = [k for k in out if not 1 <= k <= n]
    if bad or len(set(out)) != len(out):
        sys.exit(f"bad order {order!r}: out of range or repeated {bad or out}")
    return out


def main():
    if len(sys.argv) != 3 or sys.argv[1] in ("-h", "--help"):
        sys.exit(__doc__)
    path = Path(sys.argv[1])
    cl = json.loads(path.read_text())
    segs = cl["segments"]
    order = parse(sys.argv[2], len(segs))
    segs = [segs[k - 1] for k in order]
    t = 0.0
    for s in segs:
        s["new_in"] = round(t, 3)
        t += s["out"] - s["in"]
        s["new_out"] = round(t, 3)
    cl["segments"], cl["duration_out"] = segs, round(t, 3)
    path.write_text(json.dumps(cl, indent=1))
    W = reelkit.read_words(cl["words_file"])
    R = reelkit.read_ranges(cl.get("remove_file"))
    rows = []
    for s in segs:
        f, l = s["words"]
        for w in W[f:l + 1]:
            mid = (w["start"] + w["end"]) / 2
            if any(r[0] <= mid <= r[1] for r in R):
                continue
            sh = s["new_in"] - s["in"]
            rows.append(f"{max(s['new_in'], w['start'] + sh):.2f}\t{min(s['new_out'], w['end'] + sh):.2f}"
                        f"\t{w['prob']:.2f}\t{w['word']}")
    path.with_name("words_cut.tsv").write_text("\n".join(rows) + "\n")
    print(f"order {order} -> {reelkit.ts(t)}; words_cut.tsv rewritten. Now re-run zooms.py.")
    for s in segs[:5]:
        print(f"  {s['new_in']:6.2f}  {s['text'][:60]}")


if __name__ == "__main__":
    main()
