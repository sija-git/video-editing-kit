#!/usr/bin/env python3
"""Prepare a screen recording (or a Chrome GIF capture) for the reel before it goes into
Descript: fix rotation, crop browser chrome, cut idle time, speed up, fit to a layout.

Usage: python -I tools/screenrec_prep.py REC.(mp4|mov|gif|webm) -o assets/<slug>/sr_tool.mp4
       [--layout top|full|pip] [--crop X,Y,W,H] [--crop-top 0] [--start 0 --end 0]
       [--speed 1.0] [--drop-idle] [--zoom-box X,Y,W,H --zoom-at 1.0]

--layout top   1080x960 for the split-screen top half (face below, caption on the seam):
               the classic vertical tool-demo layout.
--layout full  1080x1920, recording fitted to width over a blurred copy of itself.
--layout pip   1080x1920 like full, but leaves the bottom 40% dark for a face bubble.
--layout wide  1920x1080 for long-form YouTube (fills 16:9; use --zoom-box to punch in).
--crop-top N   drop N px of browser tabs/address bar (reviewers fail visible browser bars).
--drop-idle    removes frames where nothing changes (mpdecimate) = no dead scrolling time.
--zoom-box     after --zoom-at seconds, ease into this region (source pixels) and stay.
Output is always rotation-flag free, 30 fps, H.264, no audio (Descript keeps the voice).
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reelkit  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("rec")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--layout", choices=["top", "full", "pip", "wide"], default="top")
    ap.add_argument("--crop", help="X,Y,W,H region of the recording to keep")
    ap.add_argument("--crop-top", type=int, default=0)
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--end", type=float, default=0.0)
    ap.add_argument("--speed", type=float, default=1.0)
    ap.add_argument("--drop-idle", action="store_true")
    ap.add_argument("--zoom-box")
    ap.add_argument("--zoom-at", type=float, default=0.8)
    ap.add_argument("--zoom-dur", type=float, default=0.6)
    a = ap.parse_args()

    info = reelkit.probe(a.rec)
    sw, sh = info["width"], info["height"]
    if info["rotation"] in (90, 270):
        sw, sh = sh, sw
    W, H = {"top": (1080, 960), "wide": (1920, 1080)}.get(a.layout, (1080, 1920))
    f = []
    if a.crop:
        x, y, w, h = map(int, a.crop.split(","))
        f.append(f"crop={w}:{h}:{x}:{y}")
        sw, sh = w, h
    elif a.crop_top:
        f.append(f"crop=iw:ih-{a.crop_top}:0:{a.crop_top}")
        sh -= a.crop_top
    if a.drop_idle:
        f += ["mpdecimate=hi=768:lo=320:frac=0.5", "setpts=N/FRAME_RATE/TB"]
    if a.speed != 1.0:
        f.append(f"setpts=PTS/{a.speed}")
    f.append("fps=30")
    if a.zoom_box:
        zx, zy, zw, zh = map(int, a.zoom_box.split(","))
        if a.crop:
            cx, cy = map(int, a.crop.split(",")[:2])
            zx, zy = zx - cx, zy - cy
        elif a.crop_top:
            zy -= a.crop_top
        # ease from the full frame into the box (smoothstep), then hold
        n0 = int(a.zoom_at * 30)
        nd = max(1, int(a.zoom_dur * 30))
        zmax = min(sw / zw, sh / zh)
        p = f"(min(1,max(0,(on-{n0})/{nd})))"
        p = f"({p}*{p}*(3-2*{p}))"
        f.append(f"zoompan=z='1+({zmax:.4f}-1)*{p}':x='{zx + zw / 2:.1f}-iw/zoom/2':"
                 f"y='{zy + zh / 2:.1f}-ih/zoom/2':d=1:s={sw}x{sh}:fps=30")
    base = ",".join(f)
    if a.layout in ("top", "wide"):
        # fill the 1080x960 band (crop the overflow) so there are no bars on the seam
        graph = f"[0:v]{base},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1[v]"
    else:
        hh = H if a.layout == "full" else int(H * 0.6)
        graph = (f"[0:v]{base},split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,"
                 f"crop={W}:{H},boxblur=30:3,eq=brightness=-0.25[bg];"
                 f"[b]scale={W - 60}:{hh - 60}:force_original_aspect_ratio=decrease[fg];"
                 f"[bg][fg]overlay=(W-w)/2:({hh}-h)/2,setsar=1[v]")
    args = []
    if a.start:
        args += ["-ss", f"{a.start}"]
    if a.end:
        args += ["-to", f"{a.end}"]
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    reelkit.ffmpeg(*args, "-i", a.rec, "-filter_complex", graph, "-map", "[v]", "-an",
                   "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p", "-metadata:s:v:0", "rotate=0",
                   "-movflags", "+faststart", a.out)
    o = reelkit.probe(a.out)
    print(f"{a.rec} ({info['duration']:.1f}s, {info['width']}x{info['height']}, rot {info['rotation']}) -> "
          f"{a.out} ({o['duration']:.1f}s, {o['width']}x{o['height']})")


if __name__ == "__main__":
    main()
