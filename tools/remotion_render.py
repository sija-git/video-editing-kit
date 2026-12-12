#!/usr/bin/env python3
"""Render a Remotion composition (remotion/) from a props JSON that uses normal repo paths.

Usage: python -I tools/remotion_render.py COMPOSITION props.json -o exports/<slug>_x.mp4
       [--alpha] [--still FRAME] [--scale 0.5]

- Any string in the props that is an existing local file (mp4, png, wav...) is copied into
  remotion/public/_assets/ and replaced by its public path, so you write
  "src": "exports/<slug>_cut.mp4" in the props.
- "words": "edit/<slug>/words_cut.tsv" (a .tsv or .srt path) is expanded to the word list the
  Captions composition needs; an .srt is spread evenly over each caption's words.
- "duration": "auto" is set from the base video (Reel) or the words' last end.
- --alpha renders ProRes 4444 with transparency (overlays for Descript); else H.264.
Chrome: uses $REMOTION_CHROME, else a Playwright headless shell in /opt/pw-browsers if
present, else lets Remotion download its own.
Compositions: MotionGraphic, Captions, HeaderBand, ProofZoom, ListReveal, Reel.
"""
import argparse
import glob
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reelkit  # noqa: E402

RDIR = reelkit.ROOT / "remotion"
PUB = RDIR / "public"
MEDIA = {".mp4", ".mov", ".webm", ".m4v", ".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg",
         ".wav", ".mp3", ".m4a", ".aac", ".ogg"}


def localize(obj, base):
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            if k == "words" and isinstance(v, str):
                p = (base / v) if not Path(v).is_absolute() else Path(v)
                p = p if p.exists() else reelkit.ROOT / v
                out[k] = [{"start": w["start"], "end": w["end"], "word": w["word"]} for w in reelkit.read_words(p)]
            else:
                out[k] = localize(v, base)
        return out
    if isinstance(obj, list):
        return [localize(v, base) for v in obj]
    if isinstance(obj, str) and Path(obj).suffix.lower() in MEDIA and not obj.startswith(("http:", "https:")):
        for cand in (Path(obj), base / obj, reelkit.ROOT / obj):
            if cand.exists():
                cand = cand.resolve()
                h = hashlib.sha1(str(cand).encode()).hexdigest()[:8]
                dest = PUB / "_assets" / f"{h}_{cand.name}"
                dest.parent.mkdir(parents=True, exist_ok=True)
                if not dest.exists() or dest.stat().st_mtime < cand.stat().st_mtime:
                    shutil.copy2(cand, dest)
                return f"_assets/{dest.name}"
    return obj


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("composition")
    ap.add_argument("props")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--alpha", action="store_true")
    ap.add_argument("--still", type=int, help="render one frame (PNG) instead of a video")
    ap.add_argument("--scale", type=float, default=1.0, help="0.5 = fast half-size draft")
    a = ap.parse_args()

    if not (RDIR / "node_modules").exists():
        subprocess.run(["npm", "install", "--no-audit", "--no-fund"], cwd=RDIR, check=True)
    props_path = Path(a.props).resolve()
    props = localize(json.loads(props_path.read_text()), props_path.parent)
    if props.get("duration") == "auto":
        if "base" in props:
            props["duration"] = round(reelkit.probe(PUB / props["base"]["src"])["duration"], 3)
        elif props.get("words"):
            props["duration"] = round(props["words"][-1]["end"] + 0.3, 3)
    tmp = RDIR / ".props" / f"{props_path.stem}.json"
    tmp.parent.mkdir(exist_ok=True)
    tmp.write_text(json.dumps(props))

    env = dict(os.environ)
    if not env.get("REMOTION_CHROME"):
        shells = sorted(glob.glob("/opt/pw-browsers/chromium_headless_shell-*/chrome-linux/headless_shell"))
        if shells:
            env["REMOTION_CHROME"] = shells[-1]
    out = Path(a.out).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    if a.still is not None:
        cmd = ["npx", "remotion", "still", "src/index.ts", a.composition, str(out.with_suffix(".png")),
               f"--frame={a.still}", f"--props={tmp}"]
    else:
        cmd = ["npx", "remotion", "render", "src/index.ts", a.composition, str(out), f"--props={tmp}",
               f"--scale={a.scale}", "--log=error"]
        if a.alpha:
            cmd += ["--codec=prores", "--prores-profile=4444", "--pixel-format=yuva444p10le", "--image-format=png"]
            if out.suffix != ".mov":
                cmd[5] = str(out.with_suffix(".mov"))
        else:
            cmd += ["--codec=h264", "--crf=16", "--audio-codec=aac"]
    r = subprocess.run(cmd, cwd=RDIR, env=env)
    if r.returncode:
        sys.exit(r.returncode)
    print(f"{a.composition} -> {cmd[5] if a.still is None else out.with_suffix('.png')}")


if __name__ == "__main__":
    main()
