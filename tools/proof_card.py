#!/usr/bin/env python3
"""Turn a screenshot (article, paper, tweet, website) into a reel-ready proof card: the
relevant line highlighted, everything else dimmed, optional zoom-in video.

Usage: python -I tools/proof_card.py SHOT.png --box X,Y,W,H -o assets/<slug>/proof_1
       [--style marker|box|underline] [--size 1080x1920|1080x960] [--zoom 2.2]
       [--dur 2.5] [--hold 0.6] [--crop-top 0] [--source "nytimes.com, 2026-03-04"]

--box is the highlighted line in screenshot pixels (highlight.js prints it for you).
Writes <out>.png (still, highlight on) and <out>.mp4 (full page -> highlight drawn ->
push-in on the line, ease in-out) unless --still. --crop-top removes browser chrome rows
that slipped in. --source adds a small citation chip at the bottom.
"""
import argparse
import math
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reelkit  # noqa: E402
from PIL import Image, ImageDraw, ImageFilter, ImageFont  # noqa: E402

YELLOW = (255, 212, 0)


def ease(x):
    return 0.5 - 0.5 * math.cos(math.pi * max(0.0, min(1.0, x)))


def highlighted(shot, box, style, amount):
    """Screenshot with the highlight drawn `amount` (0..1) of the way across, rest dimmed."""
    img = shot.convert("RGB").copy()
    x, y, w, h = box
    if amount > 0:
        dim = Image.new("RGB", img.size, (0, 0, 0))
        mask = Image.new("L", img.size, int(110 * amount))
        ImageDraw.Draw(mask).rounded_rectangle([x - 8, y - 6, x + w + 8, y + h + 6], 10, fill=0)
        img = Image.composite(dim, img, mask)
        over = Image.new("RGBA", img.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(over)
        xe = x - 6 + (w + 12) * amount
        if style == "marker":
            d.rectangle([x - 6, y - 2, xe, y + h + 2], fill=YELLOW + (110,))
        elif style == "box":
            d.rounded_rectangle([x - 10, y - 8, x + w + 10, y + h + 8], 10, outline=YELLOW + (255,),
                                width=max(4, h // 8))
        else:
            d.rectangle([x - 4, y + h + 1, xe, y + h + max(5, h // 7)], fill=YELLOW + (255,))
        img = Image.alpha_composite(img.convert("RGBA"), over).convert("RGB")
    return img


def backdrop(page, W, H):
    bg = page.resize((W, int(page.height * W / page.width))).filter(ImageFilter.GaussianBlur(30))
    canvas = Image.new("RGB", (W, H), (12, 12, 12))
    canvas.paste(bg.point(lambda v: v * 0.45), (0, (H - bg.height) // 2))
    return canvas


def compose(page, W, H, center, zoom, chip, font, bg=None):
    """Place `page` on a WxH canvas (blurred backdrop), scaled to fit width * zoom, centred
    on `center` (page pixel) when zoomed."""
    canvas = (bg or backdrop(page, W, H)).copy()
    margin = 0.92
    s = W * margin / page.width * zoom
    pw, ph = int(page.width * s), int(page.height * s)
    big = page.resize((pw, ph), Image.LANCZOS)
    cx, cy = center[0] * s, center[1] * s
    # zoom 1 = page centred; zoomed = line centred, blended by zoom progress
    t = 0 if zoom <= 1.0001 else 1
    ox = (W - pw) / 2 * (1 - t) + (W / 2 - cx) * t
    oy = (H - ph) / 2 * (1 - t) + (H * 0.45 - cy) * t
    if t == 0 and ph > H * 0.8:          # tall page: keep the line on screen anyway
        oy = min(0, max(H - ph, H * 0.45 - cy))
    ox = min(0, max(W - pw, ox)) if pw > W else ox
    shadow = Image.new("RGBA", (pw + 40, ph + 40), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle([20, 20, pw + 20, ph + 20], 24, fill=(0, 0, 0, 140))
    canvas.paste(shadow.filter(ImageFilter.GaussianBlur(14)), (int(ox) - 20, int(oy) - 8),
                 shadow.filter(ImageFilter.GaussianBlur(14)))
    rmask = Image.new("L", (pw, ph), 0)
    ImageDraw.Draw(rmask).rounded_rectangle([0, 0, pw, ph], max(8, int(18 * s)), fill=255)
    canvas.paste(big, (int(ox), int(oy)), rmask)
    if chip:
        d = ImageDraw.Draw(canvas)
        tw = d.textlength(chip, font=font)
        y = int(H * 0.80)
        d.rounded_rectangle([(W - tw) / 2 - 22, y - 14, (W + tw) / 2 + 22, y + font.size + 14], 26,
                            fill=(0, 0, 0))
        d.text(((W - tw) / 2, y), chip, font=font, fill=(255, 255, 255))
    return canvas


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("shot")
    ap.add_argument("--box", required=True, help="X,Y,W,H of the line to highlight")
    ap.add_argument("-o", "--out", required=True, help="output path without extension")
    ap.add_argument("--style", choices=["marker", "box", "underline"], default="marker")
    ap.add_argument("--size", default="1080x1920")
    ap.add_argument("--zoom", type=float, default=2.2)
    ap.add_argument("--dur", type=float, default=2.5)
    ap.add_argument("--hold", type=float, default=0.6, help="seconds on the full page first")
    ap.add_argument("--crop-top", type=int, default=0)
    ap.add_argument("--source", help="citation chip text")
    ap.add_argument("--font")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--still", action="store_true")
    a = ap.parse_args()

    W, H = map(int, a.size.split("x"))
    shot = Image.open(a.shot).convert("RGB")
    box = [int(v) for v in a.box.split(",")]
    if a.crop_top:
        shot = shot.crop((0, a.crop_top, shot.width, shot.height))
        box[1] -= a.crop_top
    fp = reelkit.find_font(True, a.font)
    font = ImageFont.truetype(fp, 34) if fp else ImageFont.load_default()
    center = (box[0] + box[2] / 2, box[1] + box[3] / 2)
    # zoom so the line fills ~85% of the width, capped by --zoom
    zmax = max(1.0, min(a.zoom, (W * 0.85) / (box[2] * W * 0.92 / shot.width)))
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)

    still = compose(highlighted(shot, box, a.style, 1.0), W, H, center, zmax, a.source, font)
    still.save(out.with_suffix(".png"))
    if a.still:
        print(f"-> {out.with_suffix('.png')}")
        return

    bg = backdrop(shot, W, H)
    n = int(a.dur * a.fps)
    cmd = [reelkit.tool("ffmpeg") or "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(a.fps), "-i", "-",
           "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
           str(out.with_suffix(".mp4"))]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(n):
        t = i / a.fps
        draw = ease((t - a.hold * 0.5) / 0.5)                 # highlight sweeps in
        zp = ease((t - a.hold) / max(0.3, a.dur - a.hold - 0.5))  # then push in
        z = 1 + (zmax - 1) * zp
        page = highlighted(shot, box, a.style, draw)
        # interpolate centre from page centre to line centre while zooming
        c = (shot.width / 2 + (center[0] - shot.width / 2) * zp,
             shot.height / 2 + (center[1] - shot.height / 2) * zp)
        frame = compose(page, W, H, c, z if z > 1.0001 else 1.0, a.source, font, bg)
        p.stdin.write(frame.tobytes())
    p.stdin.close()
    p.wait()
    print(f"-> {out.with_suffix('.png')}, {out.with_suffix('.mp4')} ({a.dur}s, zoom x{zmax:.2f})")


if __name__ == "__main__":
    main()
