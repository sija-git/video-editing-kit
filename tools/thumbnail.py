#!/usr/bin/env python3
r"""Make a cover/thumbnail from a video frame or an image.

reel/short: 1080x1920 cover, 1-2 line title on a band kept inside the 3:4 grid crop
(Instagram profile grid shows the centre 1080x1440).
long: 1280x720 YouTube thumbnail, 2-3 huge words on one side (--side), face on the other,
dark gradient behind the text, saved as JPEG under 2 MB. Make 3 variants for "Test & compare".

Usage: python -I tools/thumbnail.py SOURCE(.mp4|.png|.jpg) -o assets/<slug>/thumbnail.png [--format long --side left]
       --title "Three tools|under \$250" [--at 1.2] [--accent "\$250"] [--y 0.30]
       [--font assets/fonts/Manrope-ExtraBold.ttf] [--zoom 1.1] [--guides]

"|" splits lines. Words in --accent are yellow (#FFD400), the rest white, on a black 60%
band. --guides writes a second PNG with the grid-crop and IG UI zones drawn on top.
"""
import argparse
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reelkit  # noqa: E402
from PIL import Image, ImageDraw, ImageEnhance, ImageFont  # noqa: E402

W, H = 1080, 1920
YELLOW, WHITE = (255, 212, 0), (255, 255, 255)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("source")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--title", required=True)
    ap.add_argument("--at", type=float, default=1.0, help="frame time if SOURCE is a video")
    ap.add_argument("--accent", default="", help="comma separated words to colour yellow")
    ap.add_argument("--y", type=float, default=0.30, help="title band centre, fraction of height")
    ap.add_argument("--size", type=int, default=104)
    ap.add_argument("--font")
    ap.add_argument("--zoom", type=float, default=1.0)
    ap.add_argument("--guides", action="store_true")
    ap.add_argument("--format", default="reel", help="reel | short | long")
    ap.add_argument("--side", choices=["left", "right"], default="left", help="long: text side")
    ap.add_argument("--face-x", type=float, default=None, help="long: face centre in the source (0-1)")
    a = ap.parse_args()
    if a.format == "long":
        return youtube_thumb(a)

    src = Path(a.source)
    if src.suffix.lower() in (".mp4", ".mov", ".m4v", ".webm"):
        tmp = Path(tempfile.mkdtemp()) / "frame.png"
        reelkit.ffmpeg("-ss", f"{a.at}", "-i", src, "-frames:v", "1", tmp)
        src = tmp
    img = Image.open(src).convert("RGB")
    # fill 9:16, optional zoom on the upper-middle (face)
    s = max(W / img.width, H / img.height) * a.zoom
    img = img.resize((int(img.width * s), int(img.height * s)), Image.LANCZOS)
    x0 = (img.width - W) // 2
    y0 = int((img.height - H) * 0.4)
    img = img.crop((x0, y0, x0 + W, y0 + H))
    img = ImageEnhance.Contrast(img).enhance(1.06)
    img = ImageEnhance.Color(img).enhance(1.08)

    fp = reelkit.find_font(True, a.font)
    font = ImageFont.truetype(fp, a.size) if fp else ImageFont.load_default()
    accents = {w.strip().lower() for w in a.accent.split(",") if w.strip()}
    lines = [l.strip() for l in a.title.split("|")]
    d = ImageDraw.Draw(img, "RGBA")
    space = d.textlength(" ", font=font)
    lh = int(a.size * 1.18)
    widths = [sum(d.textlength(w, font=font) for w in l.split()) + space * (len(l.split()) - 1) for l in lines]
    bw = min(W - 60, int(max(widths)) + 90)
    bh = lh * len(lines) + 70
    cy = int(H * a.y)
    # keep the band inside the 3:4 grid crop (y 240..1680)
    top = max(240 + 20, min(cy - bh // 2, 1680 - 20 - bh))
    d.rounded_rectangle([(W - bw) // 2, top, (W + bw) // 2, top + bh], 36, fill=(0, 0, 0, 155))
    y = top + 35
    for l, lw in zip(lines, widths):
        x = (W - lw) / 2
        for w in l.split():
            col = YELLOW if w.lower().strip(".,!?") in accents or w.lower() in accents else WHITE
            d.text((x, y), w, font=font, fill=col)
            x += d.textlength(w, font=font) + space
        y += lh
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    img.save(a.out)
    msg = f"-> {a.out}"
    if a.guides:
        g = img.copy()
        gd = ImageDraw.Draw(g, "RGBA")
        gd.rectangle([0, 0, W, 240], fill=(255, 0, 0, 70))
        gd.rectangle([0, 1680, W, H], fill=(255, 0, 0, 70))
        gd.rectangle([0, int(H * 0.82), W, H], outline=(255, 255, 0, 255), width=4)
        gd.rectangle([int(W * 0.88), int(H * 0.45), W, H], outline=(255, 255, 0, 255), width=4)
        gp = Path(a.out).with_name(Path(a.out).stem + "_guides.png")
        g.save(gp)
        msg += f", {gp} (red = cut by 3:4 grid, yellow = IG UI)"
    print(msg)


def youtube_thumb(a):
    TW, TH = 1280, 720
    src = Path(a.source)
    if src.suffix.lower() in (".mp4", ".mov", ".m4v", ".webm", ".mkv"):
        tmp = Path(tempfile.mkdtemp()) / "frame.png"
        reelkit.ffmpeg("-ss", f"{a.at}", "-i", src, "-frames:v", "1", tmp)
        src = tmp
    img = Image.open(src).convert("RGB")
    s = max(TW / img.width, TH / img.height) * a.zoom
    img = img.resize((int(img.width * s), int(img.height * s)), Image.LANCZOS)
    # put the face on the opposite side of the text
    fx = a.face_x if a.face_x is not None else 0.5
    target = 0.70 if a.side == "left" else 0.30
    x0 = int(min(max(0, fx * img.width - target * TW), img.width - TW))
    y0 = int((img.height - TH) * 0.35)
    img = img.crop((x0, y0, x0 + TW, y0 + TH))
    img = ImageEnhance.Contrast(img).enhance(1.12)
    img = ImageEnhance.Color(img).enhance(1.15)
    # gradient under the text
    grad = Image.new("L", (TW, 1))
    for x in range(TW):
        k = x / TW if a.side == "right" else 1 - x / TW
        grad.putpixel((x, 0), int(235 * max(0.0, min(1.0, (k - 0.25) / 0.45))))
    img = Image.composite(Image.new("RGB", (TW, TH), (0, 0, 0)), img, grad.resize((TW, TH)))
    fp = reelkit.find_font(True, a.font)
    accents = {w.strip().lower() for w in a.accent.split(",") if w.strip()}
    lines = [l.strip() for l in a.title.split("|")]
    size = a.size if a.size != 104 else 150
    d = ImageDraw.Draw(img)
    while True:   # shrink until the longest line fits in ~52% of the width
        font = ImageFont.truetype(fp, size) if fp else ImageFont.load_default()
        if max(d.textlength(l, font=font) for l in lines) <= TW * 0.52 or size < 60:
            break
        size -= 6
    lh = int(size * 1.08)
    y = (TH - lh * len(lines)) // 2
    for l in lines:
        x = 60 if a.side == "left" else TW - 60 - d.textlength(l, font=font)
        for w in l.split():
            col = YELLOW if w.lower().strip(".,!?") in accents else WHITE
            d.text((x, y), w, font=font, fill=col, stroke_width=max(3, size // 22), stroke_fill=(0, 0, 0))
            x += d.textlength(w + " ", font=font)
        y += lh
    out = Path(a.out).with_suffix(".jpg")
    out.parent.mkdir(parents=True, exist_ok=True)
    q = 92
    img.save(out, quality=q)
    while out.stat().st_size > 2_000_000 and q > 60:
        q -= 8
        img.save(out, quality=q)
    print(f"-> {out} ({out.stat().st_size // 1024} KB). Check it at 320x180: can you read it?")


if __name__ == "__main__":
    main()
