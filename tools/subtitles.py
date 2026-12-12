#!/usr/bin/env python3
"""Subtitles from word timings, in the reference styles, as SRT + styled ASS, optionally burned in.

Usage: python -I tools/subtitles.py WORDS.tsv -o edit/<slug>/subs [--preset minimal|bold]
       [--glossary edit/<slug>/glossary.txt] [--burn IN.mp4 --video-out OUT.mp4] [--size 1920x1080]

Presets:
  minimal  1-3 words, white Inter SemiBold ~4.2% of the frame height, no box, a soft
           dark halo instead of an outline, no punctuation, natural casing, on the chest (~72% height,
           below the chin in tight shots; ~62% suits wider framing). Default.
  bold     reel captions: 2-4 words, white Inter Bold ~6% of width, 3 px black outline, ~60% height.
WORDS can be words.tsv / words_cut.tsv (start, end, prob, word) or an .srt.
Writes <out>.srt (plain, for YouTube upload) and <out>.ass (styled, for burning). --burn renders
the video with the ASS burned in (audio copied).
"""
import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reelkit  # noqa: E402

PRESETS = {
    # outline 2 + blur = a soft dark halo (no visible box/stroke) so white text reads on bright sets too
    "minimal": {"words": 3, "chars": 20, "font": "Inter SemiBold", "size_h": 0.042, "outline": 2, "shadow": 2,
                "blur": 6, "y": 0.72, "strip": True, "back": "&H60000000", "outline_colour": "&H70000000"},
    "bold": {"words": 4, "chars": 24, "font": "Inter Bold", "size_h": 0.034 * 16 / 9, "outline": 3, "shadow": 0,
             "blur": 0, "y": 0.60, "strip": True, "back": "&H00000000", "outline_colour": "&H00000000"},
}


def ass_time(t):
    cs = int(round(t * 100))
    return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"


def srt_time(t):
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def clean(word, strip):
    w = word.strip()
    if strip:
        w = re.sub(r'^["“”\'(]+|[.,!?;:"“”\')]+$', "", w)
    return w


def pages(words, max_words, max_chars):
    out, cur = [], []
    for i, w in enumerate(words):
        cur.append(w)
        nxt = words[i + 1] if i + 1 < len(words) else None
        text = " ".join(x["text"] for x in cur)
        if (not nxt or len(cur) >= max_words or re.search(r"[.?!,;:]$", w["word"])
                or nxt["start"] - w["end"] > 0.35 or len(text) + 1 + len(nxt["text"]) > max_chars):
            out.append(cur)
            cur = []
    # no orphans: a lone word joins its neighbour when it fits and no sentence ends between them
    merged = []
    for p in out:
        if merged and (len(p) == 1 or len(merged[-1]) == 1) and len(merged[-1]) + len(p) <= max_words + 1 \
                and not re.search(r"[.?!]$", merged[-1][-1]["word"]) \
                and len(" ".join(x["text"] for x in merged[-1] + p)) <= max_chars + 4 \
                and p[0]["start"] - merged[-1][-1]["end"] < 0.35:
            merged[-1] = merged[-1] + p
        else:
            merged.append(p)
    timed = []
    for k, p in enumerate(merged):
        st = p[0]["start"]
        en = max(p[-1]["end"], st + 0.25)
        if k + 1 < len(merged):
            nst = merged[k + 1][0]["start"]
            en = nst if nst - en < 1.0 else en + 0.15    # hold through short gaps (transcripts time numbers too short)
        timed.append((st, en, " ".join(x["text"] for x in p)))
    return timed


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("words")
    ap.add_argument("-o", "--out", required=True, help="output path without extension")
    ap.add_argument("--preset", choices=PRESETS, default="minimal")
    ap.add_argument("--glossary", help='"wrong = Right" lines fix spellings')
    ap.add_argument("--size", default=None, help="video WxH (default: from --burn input, else 1920x1080)")
    ap.add_argument("--burn", help="video to burn the subtitles into")
    ap.add_argument("--video-out", help="output video (with --burn)")
    a = ap.parse_args()

    P = PRESETS[a.preset]
    fix = {}
    if a.glossary:
        for line in Path(a.glossary).read_text().splitlines():
            if "=" in line and not line.startswith("#"):
                bad, good = [x.strip() for x in line.split("=", 1)]
                fix[bad.lower()] = good
    W = reelkit.read_words(a.words)
    for w in W:
        t = clean(w["word"], P["strip"])
        w["text"] = fix.get(t.lower(), t)
    W = [w for w in W if w["text"]]
    caps = pages(W, P["words"], P["chars"])

    if a.size:
        vw, vh = map(int, a.size.split("x"))
    elif a.burn:
        info = reelkit.probe(a.burn)
        vw, vh = info["width"], info["height"]
    else:
        vw, vh = 1920, 1080
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.with_suffix(".srt").write_text("\n".join(f"{k}\n{srt_time(s)} --> {srt_time(e)}\n{t}\n"
                                                 for k, (s, e, t) in enumerate(caps, 1)))
    size = round(vh * P["size_h"]) if a.preset == "minimal" else round(vw * 0.034 * (1 if vh > vw else 0.6))
    margin_v = round(vh * (1 - P["y"]) - size / 2)
    bold = -1 if "Bold" in P["font"] and "Semi" not in P["font"] else 0
    ass = ["[Script Info]", "ScriptType: v4.00+", f"PlayResX: {vw}", f"PlayResY: {vh}", "WrapStyle: 2",
           "ScaledBorderAndShadow: yes", "", "[V4+ Styles]",
           "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, "
           "Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, "
           "MarginL, MarginR, MarginV, Encoding",
           f"Style: Sub,{P['font']},{size},&H00FFFFFF,&H00FFFFFF,{P['outline_colour']},{P['back']},{bold},0,0,0,100,100,0,0,1,"
           f"{P['outline']},{P['shadow']},2,{round(vw * 0.1)},{round(vw * 0.1)},{margin_v},1",
           "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    tag = "{\\blur%d}" % P["blur"] if P["blur"] else ""
    ass += [f"Dialogue: 0,{ass_time(s)},{ass_time(e)},Sub,,0,0,0,,{tag}{t}" for s, e, t in caps]
    out.with_suffix(".ass").write_text("\n".join(ass) + "\n")
    print(f"{len(caps)} captions ({a.preset}, {size}px at {vw}x{vh}) -> {out.with_suffix('.srt')}, {out.with_suffix('.ass')}")

    if a.burn:
        if not a.video_out:
            sys.exit("--burn needs --video-out")
        fonts = reelkit.ROOT / "assets" / "fonts"
        assp = str(out.with_suffix(".ass").resolve()).replace(":", "\\:").replace("'", "\\'")
        reelkit.ffmpeg("-i", a.burn, "-vf", f"ass='{assp}':fontsdir='{fonts}'", "-c:v", "libx264", "-crf", "17",
                       "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart",
                       a.video_out)
        print(f"burned -> {a.video_out}")


if __name__ == "__main__":
    main()
