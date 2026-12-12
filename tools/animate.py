#!/usr/bin/env python3
"""Animate Figma exports (PNG layers) and text into a motion-graphics clip.

Usage: python -I tools/animate.py spec.json -o assets/<slug>/mg_hook [--alpha]

Without --alpha: <out>.mp4 on the spec's background colour (full-frame graphic).
With --alpha:    <out>.mov ProRes 4444 with transparency (overlay layer for Descript;
                 if Descript won't take it, use <out>.webm (VP9 alpha) or render on a
                 background colour and blend in Descript).

spec.json:
{
  "size": [1080, 1920], "fps": 30, "duration": 3.0, "background": "#000000",
  "layers": [
    {"png": "assets/<slug>/figma/title.png", "x": 540, "y": 360, "anchor": "center",
     "in": 0.0, "out": 3.0, "anim": "pop"},
    {"text": "$250", "font": "assets/fonts/Manrope-ExtraBold.ttf", "size": 220,
     "color": "#FFD400", "x": 540, "y": 900, "in": 0.3, "anim": "count", "from": 0, "to": 250,
     "prefix": "$", "count_dur": 0.8},
    {"text": "per month", "size": 72, "color": "#FFFFFF", "x": 540, "y": 1080,
     "in": 0.9, "anim": "slide_up"}
  ]
}
anim: pop (scale 0.6 -> 1.06 -> 1, fade) | fade | slide_up | slide_left | wipe (reveal
left to right) | count (number ticks from -> to) | none. Each layer also fades out over
the last 0.2 s before its "out" (default = duration). x/y is the anchor point in pixels.
"""
import argparse
import json
import math
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reelkit  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402


def ease_out(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


def back_out(x):
    x = max(0.0, min(1.0, x))
    c = 1.70158
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


def rgba(h, alpha=255):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (alpha,)


def text_img(text, L, fonts):
    fp = L.get("font") or reelkit.find_font(True)
    key = (fp, L.get("size", 96))
    if key not in fonts:
        fonts[key] = ImageFont.truetype(fp, key[1]) if fp else ImageFont.load_default()
    f = fonts[key]
    stroke = L.get("stroke", 0)
    box = ImageDraw.Draw(Image.new("RGBA", (1, 1))).textbbox((0, 0), text, font=f, stroke_width=stroke)
    pad = L.get("pad", 0)
    img = Image.new("RGBA", (box[2] - box[0] + 2 * pad, box[3] - box[1] + 2 * pad), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if L.get("bg"):
        d.rounded_rectangle([0, 0, img.width - 1, img.height - 1], L.get("radius", 24), fill=rgba(L["bg"],
                            int(255 * L.get("bg_opacity", 1.0))))
    d.text((pad - box[0], pad - box[1]), text, font=f, fill=rgba(L.get("color", "#FFFFFF")),
           stroke_width=stroke, stroke_fill=rgba(L.get("stroke_color", "#000000")))
    return img


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec")
    ap.add_argument("-o", "--out", required=True, help="output path without extension")
    ap.add_argument("--alpha", action="store_true")
    a = ap.parse_args()

    spec = json.loads(Path(a.spec).read_text())
    W, H = spec.get("size", [1080, 1920])
    fps, dur = spec.get("fps", 30), spec.get("duration", 3.0)
    base = Path(a.spec).resolve().parent
    pngs, fonts = {}, {}
    for L in spec["layers"]:
        if "png" in L:
            p = Path(L["png"])
            p = p if p.is_absolute() or p.exists() else base / p
            img = Image.open(p).convert("RGBA")
            if L.get("scale"):
                img = img.resize((int(img.width * L["scale"]), int(img.height * L["scale"])), Image.LANCZOS)
            pngs[id(L)] = img

    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    if a.alpha:
        target = out.with_suffix(".mov")
        enc = ["-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le"]
    else:
        target = out.with_suffix(".mp4")
        enc = ["-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
    cmd = [reelkit.tool("ffmpeg") or "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
           "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-", *enc,
           str(target)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    bgc = (0, 0, 0, 0) if a.alpha else rgba(spec.get("background", "#000000"))
    for i in range(int(round(dur * fps))):
        t = i / fps
        frame = Image.new("RGBA", (W, H), bgc)
        for L in spec["layers"]:
            t_in, t_out = L.get("in", 0.0), L.get("out", dur)
            if not t_in <= t < t_out:
                continue
            lt = t - t_in
            anim = L.get("anim", "fade")
            k = ease_out(lt / L.get("anim_dur", 0.35))
            if anim == "count":
                kc = ease_out(lt / L.get("count_dur", 0.8))
                v = L.get("from", 0) + (L.get("to", 100) - L.get("from", 0)) * kc
                dec = L.get("decimals", 0)
                img = text_img(f"{L.get('prefix', '')}{v:,.{dec}f}{L.get('suffix', '')}", L, fonts)
            elif "text" in L:
                img = text_img(L["text"], L, fonts)
            else:
                img = pngs[id(L)]
            alpha, dx, dy, sc = 1.0, 0, 0, 1.0
            if anim in ("fade", "count", "wipe"):
                alpha = k
            elif anim == "pop":
                alpha = min(1.0, lt / 0.12)
                sc = 0.6 + 0.4 * back_out(lt / L.get("anim_dur", 0.35))
            elif anim == "slide_up":
                alpha, dy = k, (1 - k) * 80
            elif anim == "slide_left":
                alpha, dx = k, (1 - k) * 120
            alpha *= min(1.0, (t_out - t) / 0.2) if t_out < dur + 1e-6 and L.get("fade_out", True) else 1.0
            if anim == "wipe":
                alpha = 1.0
                cut = Image.new("L", img.size, 0)
                ImageDraw.Draw(cut).rectangle([0, 0, int(img.width * k), img.height], fill=255)
                img = img.copy()
                img.putalpha(Image.composite(img.getchannel("A"), cut, cut))
            if sc != 1.0:
                img = img.resize((max(1, int(img.width * sc)), max(1, int(img.height * sc))), Image.BILINEAR)
            if alpha < 1.0:
                img = img.copy()
                img.putalpha(img.getchannel("A").point(lambda v: int(v * max(0.0, alpha))))
            ax, ay = (0.5, 0.5) if L.get("anchor", "center") == "center" else (0, 0)
            pos = (int(L.get("x", W / 2) - img.width * ax + dx), int(L.get("y", H / 2) - img.height * ay + dy))
            frame.alpha_composite(img, (max(0, pos[0]), max(0, pos[1])),
                                  (max(0, -pos[0]), max(0, -pos[1])))
        p.stdin.write(frame.tobytes())
    p.stdin.close()
    p.wait()
    if a.alpha:  # VP9-alpha copy too, some editors prefer it
        reelkit.ffmpeg("-i", target, "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-b:v", "4M",
                       "-auto-alt-ref", "0", out.with_suffix(".webm"))
    print(f"-> {target}" + (f", {out.with_suffix('.webm')}" if a.alpha else "") + f" ({dur}s)")


if __name__ == "__main__":
    main()
