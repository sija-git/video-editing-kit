#!/usr/bin/env python3
r"""Decide punch-ins (zoom in) and resets (zoom out) for a cutlist.json, in place.

Usage: python -I tools/zooms.py cutlist.json [--keywords "\$250,BrandName"]
       [--hook 2.0] [--in 1.12] [--strong 1.2] [--anchor-y 0.40] [--push 4.0]

Rules (talking-head reels):
- Hook: the segment(s) in the first --hook seconds get the strong punch-in (1.2x) so the
  first frame is tight and loud.
- Jump cuts: consecutive segments alternate between 1.0x and --in (1.12x) so a cut inside
  one camera angle reads as intentional, not a glitch.
- Emphasis: a segment that says a keyword, a number or a money amount gets --strong.
- Section starts ("One", "First", "Second", "Next", "Finally", "Three"...) reset to 1.0x
  (zoom out = breathing room before a new point).
- Segments longer than --push seconds get a slow push-in (zoom ramps +6% across the shot)
  instead of a static frame, so long shots don't feel dead.
- --anchor-y: where the face is (0 = top, 1 = bottom); the crop keeps that line in place.
- --keep-above 0.78 [--src-range S E]: segments in that source range are zoomed and anchored so
  the frame's bottom edge stays above 78% of the height (hides burned-in captions/watermarks).
Edit the "zoom"/"zoom_end" values in cutlist.json by hand afterwards if a shot needs it.
"""
import argparse
import json
import re
import sys
from pathlib import Path

SECTION = re.compile(r"^(one|two|three|four|five|first|second|third|fourth|next|finally|"
                     r"step|number|lastly|but|now)\b", re.I)
NUMBER = re.compile(r"(\$\s?\d|\d+%|\b\d[\d,.]*\b|\bhundred|\bthousand|\bmillion|\bdollars?\b)", re.I)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cutlist")
    ap.add_argument("--keywords", default="", help="comma separated words worth a punch-in")
    ap.add_argument("--format", help="reel | short | long (default: the cutlist's format)")
    ap.add_argument("--hook", type=float, default=None)
    ap.add_argument("--in", dest="zin", type=float, default=None)
    ap.add_argument("--strong", type=float, default=None)
    ap.add_argument("--anchor-y", type=float, default=0.40)
    ap.add_argument("--push", type=float, default=None)
    ap.add_argument("--keep-above", type=float, default=None,
                    help="frame bottom must stay above this fraction of the height (e.g. 0.78 to crop "
                         "out burned-in captions or a lower watermark)")
    ap.add_argument("--src-range", nargs=2, type=float, metavar=("START", "END"),
                    help="SOURCE time range where --keep-above applies (default: whole video)")
    a = ap.parse_args()

    cl = json.loads(Path(a.cutlist).read_text())
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import reelkit
    F = reelkit.fmt(a.format or cl.get("format", "reel"))
    a.hook = F["hook"] if a.hook is None else a.hook
    a.zin = F["zoom_in"] if a.zin is None else a.zin
    a.strong = F["zoom_strong"] if a.strong is None else a.strong
    a.push = F["push_after"] if a.push is None else a.push
    keys = [k.strip().lower() for k in a.keywords.split(",") if k.strip()]
    prev = 1.0
    for k, s in enumerate(cl["segments"]):
        text, why = s["text"], ""
        if s["new_in"] < a.hook and (k == 0 or a.hook <= 3):
            z, why = a.strong, "hook"
        elif SECTION.match(text.strip()):
            z, why = 1.0, "new section: zoom out"
        elif any(key in text.lower() for key in keys) or NUMBER.search(text):
            z, why = a.strong, "emphasis"
        else:
            z = a.zin if prev == 1.0 else 1.0
            why = "jump cut alternate"
        if k and abs(z - prev) < 0.01 and why != "hook":
            # same framing twice in a row hides nothing: force a change on a jump cut
            z = {a.strong: a.zin, a.zin: 1.0}.get(z, a.zin)
            why += " (alternated)"
        s["zoom"], s["anchor_y"], s["why"] = round(z, 3), a.anchor_y, why
        s.pop("zoom_end", None)
        if s["new_out"] - s["new_in"] > a.push:
            s["zoom_end"] = round(min(z * 1.06, 1.3), 3)
            s["why"] += " + slow push"
        prev = z
    if a.keep_above:
        lo, hi = a.src_range or (0.0, 1e9)
        zmin = 1.0 / a.keep_above + 0.01
        alt, prev_safe = False, None
        for s in cl["segments"]:
            if s["out"] <= lo or s["in"] >= hi:
                continue
            if s["new_out"] - s["new_in"] < 0.4 and prev_safe:   # tiny shot: keep the framing
                s["zoom"], s["anchor_y"] = prev_safe
                s.pop("zoom_end", None)
                s["why"] = "short shot: same framing as previous"
                continue
            z = round(zmin + (0.10 if alt else 0.0), 3)   # still alternate on jump cuts
            alt = not alt
            ay = max(0.0, (a.keep_above - 1 / z) / (1 - 1 / z)) * 0.9
            s["zoom"], s["anchor_y"] = z, round(min(ay, a.anchor_y), 3)
            s.pop("zoom_end", None)    # pushes would need their own bottom check: keep static
            s["why"] = f"keep frame above {a.keep_above:.2f} (hide burned-in band)"
            prev_safe = (s["zoom"], s["anchor_y"])
    Path(a.cutlist).write_text(json.dumps(cl, indent=1))
    for s in cl["segments"]:
        end = f"->{s['zoom_end']}" if "zoom_end" in s else ""
        print(f"{s['new_in']:6.2f}  {s['zoom']}{end:7} {s['why']:28} {s['text'][:50]}")


if __name__ == "__main__":
    main()
