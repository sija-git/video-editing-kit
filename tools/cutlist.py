#!/usr/bin/env python3
"""Build a tight cut from words.tsv + the audio: removes silences, the ranges in removals.tsv
and dead air at both ends, without clipping words.

Usage: python -I tools/cutlist.py MEDIA words.tsv [--remove removals.tsv] [-o cutlist.json]
       [--format reel|short|long] [--max-pause S] [--pause S] [--head 0.05] [--tail 0.10]

Why words don't get clipped: transcript word times are only ~±80 ms accurate (and a number
token like "$250" or "0-10" can be timed a whole second short), so each kept word's edges are
re-found on the 10 ms audio envelope: walk outwards until the level stays below the silence
threshold for longer than --bridge (up to --search s, never into a neighbouring word), then padded (--head before
onsets for plosives, --tail after offsets for decays/breaths-out).

Pauses <= --max-pause inside a sentence are left alone (natural rhythm). Longer pauses and
every join over removed material are closed to about --pause seconds of silence.

Writes: cutlist.json (segments for render.py/zooms.py), cutlist.md (human list, also the
deletion list for doing the same cut by hand in Descript), words_cut.tsv (words on the new
timeline, for captions/SFX cues).
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reelkit  # noqa: E402

HOP = 0.01


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("media")
    ap.add_argument("words")
    ap.add_argument("--remove", help="removals.tsv (start, end, reason)")
    ap.add_argument("-o", "--out", default="cutlist.json")
    ap.add_argument("--format", default="reel", help="reel | short | long (sets pause defaults)")
    ap.add_argument("--max-pause", type=float, default=None, help="keep pauses up to this long")
    ap.add_argument("--pause", type=float, default=None, help="silence left at each cut")
    ap.add_argument("--head", type=float, default=0.05, help="pad before a word onset")
    ap.add_argument("--tail", type=float, default=0.10, help="pad after a word offset")
    ap.add_argument("--thr", default="auto", help="silence threshold dBFS or auto")
    ap.add_argument("--search", type=float, default=1.5,
                    help="how far past the transcript's word edge to follow the sound (spoken numbers like "
                         "\"$250\" are often timed far too short by transcripts)")
    ap.add_argument("--bridge", type=float, default=0.12,
                    help="dips shorter than this inside a word don't end it")
    ap.add_argument("--range", nargs=2, type=float, metavar=("START", "END"),
                    help="only keep words inside this source range (cutting a Short out of a long video)")
    a = ap.parse_args()
    F = reelkit.fmt(a.format)
    a.max_pause = F["max_pause"] if a.max_pause is None else a.max_pause
    a.pause = F["pause"] if a.pause is None else a.pause

    info = reelkit.probe(a.media)
    env = reelkit.envelope(reelkit.load_audio(a.media), hop=HOP)
    thr = reelkit.auto_threshold(env)[0] if a.thr == "auto" else float(a.thr)
    dur = info["duration"] or len(env) * HOP
    W = reelkit.read_words(a.words)
    R = reelkit.read_ranges(a.remove)
    if a.range:
        R = sorted(R + [(-1.0, a.range[0] - 0.001, "outside range"), (a.range[1] + 0.001, dur + 1, "outside range")])

    def removed(w):
        mid = (w["start"] + w["end"]) / 2
        return next((r for r in R if r[0] <= mid <= r[1]), None)

    def loud(t):
        i = int(round(t / HOP))
        return 0 <= i < len(env) and env[i] >= thr

    def sounding(t, direction):
        """Speech at t, or resuming within --bridge (a stop consonant or a breath between
        "two hundred" and "fifty" is not the end of the word)."""
        n = int(round(a.bridge / HOP))
        return any(loud(t + direction * k * HOP) for k in range(n + 1))

    def onset(i):
        lo = max(W[i - 1]["end"] if i else 0.0, W[i]["start"] - a.search)
        t = W[i]["start"]
        while t - HOP >= lo and sounding(t - HOP, -1):
            t -= HOP
        while t < W[i]["start"] and not loud(t):   # land on sound, not inside the bridged gap
            t += HOP
        return t

    def offset(i):
        hi = min(W[i + 1]["start"] if i + 1 < len(W) else dur, W[i]["end"] + a.search)
        t = W[i]["end"]
        while t + HOP <= hi and sounding(t, +1):
            t += HOP
        while t > W[i]["end"] and not loud(t - HOP):   # trim the bridged tail back to the last sound
            t -= HOP
        return t

    # group kept words into continuous runs
    runs, cur = [], None
    for i, w in enumerate(W):
        if removed(w):
            cur = None
            continue
        on, off = onset(i), offset(i)
        if cur and on - cur["off"] <= a.max_pause:
            cur.update(last=i, off=off)
        else:
            cur = {"first": i, "last": i, "on": on, "off": off}
            runs.append(cur)

    segs = []
    for k, r in enumerate(runs):
        f, l = r["first"], r["last"]
        before = r["on"] - (W[f - 1]["end"] if f else 0.0)        # silence available before
        after = (W[l + 1]["start"] if l + 1 < len(W) else dur) - r["off"]
        head = max(0.0, min(before, a.head))
        tail = max(0.0, min(after, max(a.tail, a.pause - a.head)))
        segs.append({"in": round(r["on"] - head, 3), "out": round(min(dur, r["off"] + tail), 3),
                     "text": " ".join(w["word"] for w in W[f:l + 1]), "zoom": 1.0,
                     "words": [f, l]})
    # merge segments that touch (no real cut between them)
    merged = []
    for s in segs:
        if merged and s["in"] - merged[-1]["out"] < 0.04:
            merged[-1].update(out=s["out"], text=merged[-1]["text"] + " " + s["text"],
                              words=[merged[-1]["words"][0], s["words"][1]])
        else:
            merged.append(s)
    segs = merged

    # removed material = everything between kept segments
    gone, prev = [], 0.0
    for s in segs + [{"in": dur, "out": dur}]:
        if s["in"] - prev > 0.02:
            txt = " ".join(w["word"] for w in W if prev <= (w["start"] + w["end"]) / 2 < s["in"])
            why = sorted({r[2].split(":")[0] for r in R if r[0] < s["in"] and r[1] > prev and r[2]})
            gone.append({"in": round(prev, 3), "out": round(s["in"], 3), "text": txt,
                         "reason": ", ".join(why) or ("silence" if not txt else "")})
        prev = s["out"]

    t = 0.0
    for s in segs:
        s["new_in"] = round(t, 3)
        t += s["out"] - s["in"]
        s["new_out"] = round(t, 3)
    out = {"source": str(Path(a.media).resolve()), "words_file": str(Path(a.words).resolve()),
           "remove_file": str(Path(a.remove).resolve()) if a.remove else None, "duration_in": round(dur, 3),
           "duration_out": round(t, 3), "fps": info["fps"], "width": info["width"],
           "height": info["height"], "threshold_db": round(thr, 1),
           "format": a.format, "params": {k: getattr(a, k) for k in ("max_pause", "pause", "head", "tail")},
           "segments": segs, "removed": gone}
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(out, indent=1))

    # words on the new timeline
    rows = []
    for s in segs:
        f, l = s["words"]
        for w in W[f:l + 1]:
            if removed(w):
                continue
            shift = s["new_in"] - s["in"]
            rows.append(f"{max(s['new_in'], w['start'] + shift):.2f}\t"
                        f"{min(s['new_out'], w['end'] + shift):.2f}\t{w['prob']:.2f}\t{w['word']}")
    Path(a.out).with_name("words_cut.tsv").write_text("\n".join(rows) + "\n")

    md = [f"# Cut list: {Path(a.media).name}", "",
          f"{reelkit.ts(dur)} -> {reelkit.ts(t)} ({len(segs)} segments, {len(segs) - 1} cuts, "
          f"silence threshold {thr:.1f} dBFS)", "", "## Keep", "",
          "| # | source | new | text |", "|---|---|---|---|"]
    for k, s in enumerate(segs, 1):
        md.append(f"| {k} | {reelkit.ts(s['in'])}-{reelkit.ts(s['out'])} | "
                  f"{reelkit.ts(s['new_in'])}-{reelkit.ts(s['new_out'])} | {s['text']} |")
    md += ["", "## Removed (delete these in Descript, in order, if cutting there by hand)", "",
           "| # | source | dur | reason | text |", "|---|---|---|---|---|"]
    for k, g in enumerate(gone, 1):
        md.append(f"| {k} | {reelkit.ts(g['in'])}-{reelkit.ts(g['out'])} | {g['out'] - g['in']:.2f}s | "
                  f"{g['reason']} | {g['text'] or '(silence)'} |")
    short = [s for s in segs if s["out"] - s["in"] < 0.3]
    if short:
        md += ["", "Warning: segments under 0.3s (fragments? check): " +
               ", ".join(reelkit.ts(s["new_in"]) for s in short)]
    Path(a.out).with_suffix(".md").write_text("\n".join(md) + "\n")
    print(f"{reelkit.ts(dur)} -> {reelkit.ts(t)}, {len(segs)} segments -> {a.out}, "
          f"{Path(a.out).with_suffix('.md').name}, words_cut.tsv")


if __name__ == "__main__":
    main()
