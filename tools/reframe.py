#!/usr/bin/env python3
"""Reframe 16:9 footage to 9:16 (or any aspect) by following the speaker's face, like a camera
operator: hold still while the face stays in a dead zone, glide when it leaves.

Usage: python -I tools/reframe.py IN.mp4 -o OUT.mp4 [--start S --end E] [--size 1080x1920]
       [--deadzone 0.12] [--keys "0:0.5,12.5:0.3"] [--preview]

- Face detection: OpenCV Haar cascade every 0.2 s (needs `opencv-python-headless<5` in .venv,
  which bundles the cascade files). Several faces -> the largest. No face -> the last
  position (or the centre).
- --keys: manual crop centres "time:x" (x = 0..1 of the source width) that override detection,
  for two-person shots or when the face detector fails. Times are relative to --start.
- --preview: writes OUT_track.png, a sheet of frames with the chosen crop box drawn, to check.
Audio is copied from the same range. Best source: 4K (a 9:16 crop of 1080p is only 608 px
wide and gets upscaled).
"""
import argparse
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reelkit  # noqa: E402
import numpy as np  # noqa: E402


def detect_track(src, t0, dur, sw, sh, step=0.2):
    """Face centre x (0..1) and width every `step` seconds; None where no face."""
    try:
        import cv2
    except ImportError:
        print("opencv missing (.venv/bin/pip install 'opencv-python-headless<5'): using centre/keys only")
        return []
    casc = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    w = 960
    h = int(round(sh * w / sw / 2) * 2)
    cmd = [reelkit.tool("ffmpeg") or "ffmpeg", "-hide_banner", "-loglevel", "error", "-ss", f"{t0}", "-t", f"{dur}",
           "-i", str(src), "-vf", f"fps={1 / step},scale={w}:{h},format=gray", "-f", "rawvideo", "-"]
    raw = subprocess.run(cmd, capture_output=True).stdout
    frames = np.frombuffer(raw, dtype=np.uint8).reshape(-1, h, w)
    out = []
    for i, f in enumerate(frames):
        faces = casc.detectMultiScale(f, scaleFactor=1.1, minNeighbors=4, minSize=(w // 40, w // 40))
        if len(faces):
            x, y, fw, fh = max(faces, key=lambda r: r[2] * r[3])
            out.append((i * step, (x + fw / 2) / w))
        else:
            out.append((i * step, None))
    return out


def smooth_path(track, keys, dur, fps, deadzone, crop_frac):
    """Per-frame crop centre (0..1). Dead zone + easing so the virtual camera doesn't jitter."""
    n = int(round(dur * fps))
    times = np.arange(n) / fps
    # raw target per sample, filled forward/backward through gaps
    tt = [t for t, x in track if x is not None]
    xx = [x for t, x in track if x is not None]
    if keys:
        tt, xx = [k[0] for k in keys], [k[1] for k in keys]
    if not tt:
        target = np.full(n, 0.5)
    else:
        # median over 1 s windows kills detector blips
        target = np.interp(times, tt, xx)
        k = max(1, int(fps))
        pad = np.pad(target, (k // 2, k // 2), mode="edge")
        target = np.array([np.median(pad[i:i + k]) for i in range(n)])
    if keys:
        path = target          # manual keys: follow exactly (linear between keys)
    else:
        path = np.empty(n)
        cur, vel = target[0], 0.0
        for i in range(n):
            err = target[i] - cur
            if abs(err) > deadzone * crop_frac:          # outside the dead zone: glide toward it
                vel = 0.85 * vel + 0.15 * err * 0.25
            else:
                vel *= 0.8
            cur += vel
            path[i] = cur
    half = crop_frac / 2
    return np.clip(path, half, 1 - half)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--end", type=float, default=0.0)
    ap.add_argument("--size", default="1080x1920")
    ap.add_argument("--deadzone", type=float, default=0.12, help="fraction of the crop width")
    ap.add_argument("--keys", default="", help='"t:x,t:x" manual crop centres')
    ap.add_argument("--preview", action="store_true")
    a = ap.parse_args()

    info = reelkit.probe(a.input)
    sw, sh, fps = info["width"], info["height"], info["fps"] or 30.0
    if info["rotation"] in (90, 270):
        sw, sh = sh, sw
    t0 = a.start
    dur = (a.end or info["duration"]) - t0
    OW, OH = map(int, a.size.split("x"))
    cw = int(round(sh * OW / OH / 2) * 2)          # crop width in source pixels
    if cw > sw:
        sys.exit("source is already narrower than the target aspect: nothing to reframe")
    crop_frac = cw / sw
    keys = [(float(k.split(":")[0]), float(k.split(":")[1])) for k in a.keys.split(",") if ":" in k]
    track = [] if keys else detect_track(a.input, t0, dur, sw, sh)
    found = sum(1 for _, x in track if x is not None)
    path = smooth_path(track, keys, dur, fps, a.deadzone, crop_frac)

    dec = [reelkit.tool("ffmpeg") or "ffmpeg", "-hide_banner", "-loglevel", "error", "-ss", f"{t0}", "-t", f"{dur}",
           "-i", a.input, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    enc = [reelkit.tool("ffmpeg") or "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{cw}x{sh}", "-r", f"{fps}", "-i", "-",
           "-ss", f"{t0}", "-t", f"{dur}", "-i", a.input, "-map", "0:v", "-map", "1:a?",
           "-vf", f"scale={OW}:{OH}:flags=lanczos,setsar=1", "-c:v", "libx264", "-crf", "17", "-preset", "medium",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", a.out]
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    pd = subprocess.Popen(dec, stdout=subprocess.PIPE)
    pe = subprocess.Popen(enc, stdin=subprocess.PIPE)
    fsize = sw * sh * 3
    previews = []
    i = 0
    while True:
        buf = pd.stdout.read(fsize)
        if len(buf) < fsize:
            break
        fr = np.frombuffer(buf, dtype=np.uint8).reshape(sh, sw, 3)
        cx = path[min(i, len(path) - 1)]
        x0 = int(round(cx * sw - cw / 2))
        x0 = max(0, min(sw - cw, x0))
        pe.stdin.write(np.ascontiguousarray(fr[:, x0:x0 + cw]).tobytes())
        if a.preview and i % int(fps * max(1, dur / 12)) == 0 and len(previews) < 12:
            previews.append((fr[::4, ::4].copy(), x0 // 4, cw // 4))
        i += 1
    pe.stdin.close()
    pe.wait()
    pd.wait()
    msg = f"{a.input} [{t0:.1f}-{t0 + dur:.1f}s] -> {a.out} ({OW}x{OH}, crop {cw}px of {sw}); "
    msg += f"faces found in {found}/{len(track)} samples" if track else ("manual keys" if keys else "centre crop")
    if a.preview and previews:
        from PIL import Image, ImageDraw
        h4, w4 = previews[0][0].shape[:2]
        sheet = Image.new("RGB", (w4 * 4, h4 * ((len(previews) + 3) // 4)), "gray")
        for k, (img, x, w) in enumerate(previews):
            im = Image.fromarray(img)
            ImageDraw.Draw(im).rectangle([x, 0, x + w, h4 - 1], outline=(255, 212, 0), width=3)
            sheet.paste(im, ((k % 4) * w4, (k // 4) * h4))
        pp = Path(a.out).with_name(Path(a.out).stem + "_track.png")
        sheet.save(pp)
        msg += f"; preview {pp}"
    print(msg)


if __name__ == "__main__":
    main()
