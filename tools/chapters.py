#!/usr/bin/env python3
"""YouTube chapters: outline a long transcript, then validate/convert your chapter list into
the description block, MP4 chapter markers and Remotion chapter-card props.

1. Outline (read it, decide the chapters):
   python -I tools/chapters.py outline words.tsv [--every 30] > edit/<slug>/outline.md
2. Write edit/<slug>/chapters.tsv:  time<TAB>title   (time as s, m:ss or h:mm:ss, in the
   SOURCE footage or in the edited video; pass --cutlist when they are source times)
3. Build:
   python -I tools/chapters.py build edit/<slug>/chapters.tsv [--cutlist edit/<slug>/cutlist.json]
       [--video exports/<slug>_final.mp4 --embed] -o edit/<slug>/chapters
   -> chapters.txt (paste into the description), chapters.json (Remotion), optional MP4 with
      chapter markers (<video>_chapters.mp4).
YouTube rules checked: first chapter at 00:00, at least 3 chapters, each at least 10 s long.
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reelkit  # noqa: E402


def parse_t(s):
    s = s.strip()
    if re.match(r"^[\d.]+$", s):
        return float(s)
    parts = [float(p) for p in s.split(":")]
    t = 0.0
    for p in parts:
        t = t * 60 + p
    return t


def fmt_t(t, hours):
    t = int(round(t))
    return f"{t // 3600}:{t // 60 % 60:02d}:{t % 60:02d}" if hours else f"{t // 60:02d}:{t % 60:02d}"


def to_edited(t, cl):
    """Source time -> edited time via cutlist segments (in removed material: next kept start)."""
    for s in sorted(cl["segments"], key=lambda s: s["in"]):
        if s["in"] - 0.05 <= t <= s["out"]:
            return s["new_in"] + max(0.0, t - s["in"])
        if t < s["in"]:
            return s["new_in"]
    return cl["duration_out"]


def outline(a):
    W = reelkit.read_words(a.words)
    out, cur, start = [], [], 0.0
    for w in W:
        if not cur:
            start = w["start"]
        cur.append(w["word"])
        if w["end"] - start >= a.every and w["word"].endswith((".", "?", "!")):
            out.append(f"**{fmt_t(start, W[-1]['end'] >= 3600)}** {' '.join(cur)}")
            cur = []
    if cur:
        out.append(f"**{fmt_t(start, W[-1]['end'] >= 3600)}** {' '.join(cur)}")
    print("\n\n".join(out))


def build(a):
    rows = []
    for line in Path(a.chapters).read_text().splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        t, _, title = line.partition("\t") if "\t" in line else line.partition(" ")
        rows.append([parse_t(t), title.strip()])
    rows.sort()
    if a.cutlist:
        cl = json.loads(Path(a.cutlist).read_text())
        rows = [[to_edited(t, cl), title] for t, title in rows]
        total = cl["duration_out"]
    else:
        total = reelkit.probe(a.video)["duration"] if a.video else rows[-1][0] + 60
    problems = []
    if rows and rows[0][0] > 0.5:
        problems.append(f"first chapter at {rows[0][0]:.1f}s: moved to 00:00 (YouTube requires it)")
    if rows:
        rows[0][0] = 0.0
    if len(rows) < 3:
        problems.append(f"only {len(rows)} chapters: YouTube needs at least 3")
    for (t, title), nxt in zip(rows, rows[1:] + [[total, ""]]):
        if nxt[0] - t < 10:
            problems.append(f"'{title}' is {nxt[0] - t:.1f}s long: chapters must be >= 10 s")
        if len(title) > 50:
            problems.append(f"'{title}' is long ({len(title)} chars): keep titles short")
    hours = total >= 3600
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    txt = "\n".join(f"{fmt_t(t, hours)} {title}" for t, title in rows)
    out.with_suffix(".txt").write_text(txt + "\n")
    out.with_suffix(".json").write_text(json.dumps(
        [{"at": round(t, 2), "number": i + 1, "title": title} for i, (t, title) in enumerate(rows)], indent=1))
    print(txt)
    for p in problems:
        print("WARNING:", p)
    if a.embed and a.video:
        meta = out.with_suffix(".ffmeta")
        lines = [";FFMETADATA1"]
        for (t, title), nxt in zip(rows, rows[1:] + [[total, ""]]):
            lines += ["[CHAPTER]", "TIMEBASE=1/1000", f"START={int(t * 1000)}", f"END={int(nxt[0] * 1000)}",
                      f"title={title}"]
        meta.write_text("\n".join(lines) + "\n")
        dst = Path(a.video).with_name(Path(a.video).stem + "_chapters.mp4")
        reelkit.ffmpeg("-i", a.video, "-i", meta, "-map_metadata", "1", "-map_chapters", "1", "-map", "0",
                       "-c", "copy", "-movflags", "+faststart", dst)
        print(f"chapters embedded -> {dst}")
    sys.exit(1 if any("needs" in p for p in problems) else 0)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    o = sub.add_parser("outline")
    o.add_argument("words")
    o.add_argument("--every", type=float, default=30.0, help="paragraph length (s)")
    b = sub.add_parser("build")
    b.add_argument("chapters")
    b.add_argument("--cutlist")
    b.add_argument("--video")
    b.add_argument("--embed", action="store_true")
    b.add_argument("-o", "--out", default="chapters")
    a = ap.parse_args()
    outline(a) if a.cmd == "outline" else build(a)


if __name__ == "__main__":
    main()
