#!/usr/bin/env python3
"""Render a cutlist.json to a vertical MP4: trims, punch-ins/push-ins, click-free joins.

Usage: python -I tools/render.py cutlist.json -o exports/<slug>_cut.mp4 [--size 1080x1920]
       [--draft] [--fade 0.008]

- Every boundary is snapped to the frame grid so audio and video stay in sync.
- Each audio segment gets an 8 ms fade in/out: no clicks at cuts, no audible chop of a word
  (the cut points already sit in silence, see cutlist.py).
- Source is cropped to fill 9:16 (landscape footage: centre crop), then zoomed around
  (0.5, anchor_y) per segment. zoom_end makes a linear push-in across the segment.
--draft renders at half size, ultrafast, for checking the cut quickly.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reelkit  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cutlist")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--format", help="reel | short | long (default: the cutlist's format)")
    ap.add_argument("--size", help="WxH, default from the format (long = 1920x1080)")
    ap.add_argument("--fps", type=float, default=None, help="default: source fps")
    ap.add_argument("--fade", type=float, default=0.008)
    ap.add_argument("--draft", action="store_true")
    a = ap.parse_args()

    cl = json.loads(Path(a.cutlist).read_text())
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    F = reelkit.fmt(a.format or cl.get("format", "reel"))
    W, H = map(int, a.size.split("x")) if a.size else F["size"]
    if a.draft:
        W, H = W // 2, H // 2
    fps = a.fps or F["fps"] or cl.get("fps") or 30.0
    src = cl["source"]
    info = reelkit.probe(src)
    sw, sh = info["width"], info["height"]
    if info["rotation"] in (90, 270):
        sw, sh = sh, sw
    # fill 9:16 first (centre crop), at least output size
    if sw / sh > W / H:
        fill = f"crop=ih*{W}/{H}:ih,scale={W}:{H}"
    else:
        fill = f"crop=iw:iw*{H}/{W},scale={W}:{H}"

    tmp = Path(a.out).with_name(Path(a.out).stem + "_parts")
    tmp.mkdir(parents=True, exist_ok=True)
    enc = (["-preset", "ultrafast", "-crf", "26"] if a.draft else ["-preset", "medium", "-crf", "16"])
    files = []
    for k, s in enumerate(cl["segments"]):
        t0 = round(s["in"] * fps) / fps
        t1 = round(s["out"] * fps) / fps
        d = t1 - t0
        if d <= 0:
            continue
        z0 = float(s.get("zoom", 1.0))
        z1 = float(s.get("zoom_end", z0))
        ay = float(s.get("anchor_y", 0.4))
        if abs(z1 - z0) > 1e-3:
            n = max(1, int(round(d * fps)))
            # zoompan on a 2x frame so the slow push stays smooth (no 1px jitter)
            zf = (f"scale={W * 2}:{H * 2},zoompan=z='{z0}+({z1}-{z0})*on/{n}':x='(iw-iw/zoom)/2':"
                  f"y='(ih-ih/zoom)*{ay}':d=1:s={W}x{H}:fps={fps}")
        elif z0 > 1.001:
            zf = (f"crop=iw/{z0}:ih/{z0}:(iw-iw/{z0})/2:(ih-ih/{z0})*{ay},"
                  f"scale={W}:{H}:flags=lanczos")
        else:
            zf = "null"
        part = tmp / f"seg_{k:03d}.mov"
        # -ss before -i is frame accurate when re-encoding; -t keeps the exact length
        reelkit.ffmpeg("-ss", f"{t0:.4f}", "-i", src, "-t", f"{d:.4f}",
                       "-vf", f"{fill},{zf},setsar=1,fps={fps}",
                       "-af", f"aresample=48000,afade=t=in:d={a.fade},"
                              f"afade=t=out:st={max(0.0, d - a.fade):.4f}:d={a.fade}",
                       "-c:v", "libx264", *enc, "-pix_fmt", "yuv420p", "-video_track_timescale", "90000",
                       "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2", part)
        files.append(part)
    lst = tmp / "list.txt"
    lst.write_text("".join(f"file '{f.resolve()}'\n" for f in files))
    # video stream-copied; audio parts are PCM and get AAC-encoded once, so no priming gaps
    reelkit.ffmpeg("-f", "concat", "-safe", "0", "-i", lst, "-c:v", "copy",
                   "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", a.out)
    for f in files:
        f.unlink()
    lst.unlink()
    tmp.rmdir()
    out = reelkit.probe(a.out)
    print(f"{len(files)} segments -> {a.out} ({out['duration']:.2f}s, {out['width']}x{out['height']}; "
          f"cutlist says {cl['duration_out']:.2f}s)")


if __name__ == "__main__":
    main()
