#!/usr/bin/env python3
"""Finisher: turn a Descript export (or render.py output) into the file you post.

Usage: python -I tools/finish.py IN.mp4 -o exports/<slug>_final.mp4 [--format reel|short|long]
       [--lufs -14] [--tp -1.5] [--grade punchy|natural|none] [--sharpen]
       [--trim-dead-air] [--fade-out 0.25] [--srt captions.srt] [--cover 1.2]

Steps (each optional except encode):
1. Normalise orientation (applies any rotation flag, then strips it: fixes "upside-down"
   phone clips).
2. Scale to the format's frame (reel/short 1080x1920, long 1920x1080 or 3840x2160 for 4K
   sources; lanczos; pads instead of stretching if the aspect is off).
3. Grade: punchy = +contrast/+saturation/slight warm-to-neutral; natural = gentle.
   Do NOT grade twice: if the grade was already done in Descript, use --grade none.
4. Trim dead air at both ends (--trim-dead-air) and a short audio fade-out at the end.
5. Burn captions from an SRT (fallback when captions weren't made in Descript).
6. Two-pass EBU R128 loudness normalisation to --lufs / --tp (Instagram plays around -14).
7. Encode H.264 High, yuv420p, CRF 17, closed GOP of half a second, 2 B-frames (YouTube's
   recommended upload settings), AAC 48 kHz 192k, +faststart. Reel/short at 30 fps; long keeps
   the source frame rate.
8. Run qa.py on the result; --cover T also saves a cover frame PNG at T seconds.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reelkit  # noqa: E402

GRADES = {
    "none": "",
    "natural": "eq=contrast=1.03:saturation=1.05",
    "punchy": "eq=contrast=1.08:saturation=1.12:gamma=0.98,colorbalance=rs=-0.02:bs=0.02",
}


def dead_air(path, dur):
    log = reelkit.ffmpeg_log("-i", path, "-vn", "-af", "silencedetect=n=-45dB:d=0.15", "-f", "null", "-")
    st = [float(x) for x in re.findall(r"silence_start:\s*(-?[\d.]+)", log)]
    en = [float(x) for x in re.findall(r"silence_end:\s*([\d.]+)", log)]
    start = en[0] - 0.08 if st and st[0] <= 0.02 and en else 0.0
    end = dur
    if st and (len(en) < len(st) or en[-1] >= dur - 0.05):
        end = min(dur, st[-1] + 0.35)  # keep a breath after the last word
    return max(0.0, start), end


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--lufs", type=float, default=-14.0)
    ap.add_argument("--tp", type=float, default=-1.5)
    ap.add_argument("--grade", choices=GRADES, default="none")
    ap.add_argument("--sharpen", action="store_true", help="light unsharp (helps 720p upscales)")
    ap.add_argument("--trim-dead-air", action="store_true")
    ap.add_argument("--fade-out", type=float, default=0.25, help="audio fade at the end (s), 0 = off")
    ap.add_argument("--srt", help="burn these captions in")
    ap.add_argument("--caption-style", default="FontName=Manrope ExtraBold,FontSize=13,PrimaryColour=&H00FFFFFF,"
                    "OutlineColour=&H00000000,BorderStyle=1,Outline=1.6,Shadow=0,Alignment=2,MarginV=110")
    ap.add_argument("--format", default="reel", help="reel | short | long")
    ap.add_argument("--size", help="WxH (default: format size; long keeps 4K sources at 3840x2160)")
    ap.add_argument("--fps", type=float, default=None, help="default: 30 for reel/short, source fps for long")
    ap.add_argument("--cover", type=float, help="also save a cover frame at this time")
    ap.add_argument("--no-qa", action="store_true")
    a = ap.parse_args()

    info = reelkit.probe(a.input)
    dur = info["duration"]
    F = reelkit.fmt(a.format)
    W, H = map(int, a.size.split("x")) if a.size else F["size"]
    if a.format == "long" and not a.size and max(info["width"], info["height"]) >= 3840:
        W, H = 3840, 2160
    a.fps = a.fps or F["fps"] or round(info["fps"], 3) or 30.0
    t0, t1 = dead_air(a.input, dur) if a.trim_dead_air else (0.0, dur)
    length = t1 - t0

    vf = [f"scale={W}:{H}:force_original_aspect_ratio=decrease:flags=lanczos",
          f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:black", "setsar=1"]
    if GRADES[a.grade]:
        vf.append(GRADES[a.grade])
    if a.sharpen:
        vf.append("unsharp=5:5:0.6:5:5:0.0")
    if a.srt:
        srt = str(Path(a.srt).resolve()).replace("\\", "/").replace(":", "\\:").replace("'", "\\'")
        fonts = reelkit.ROOT / "assets" / "fonts"
        fontsdir = f":fontsdir='{fonts}'" if fonts.exists() else ""
        vf.append(f"subtitles='{srt}'{fontsdir}:force_style='{a.caption_style}'")
    vf.append(f"fps={a.fps}")

    af = []
    if a.fade_out > 0:
        af.append(f"afade=t=out:st={max(0.0, length - a.fade_out):.3f}:d={a.fade_out}")
    # pass 1: measure loudness of the trimmed, faded audio
    pre = ",".join(af + [f"loudnorm=I={a.lufs}:TP={a.tp}:LRA=11:print_format=json"])
    log = reelkit.ffmpeg_log("-ss", f"{t0:.3f}", "-t", f"{length:.3f}", "-i", a.input, "-vn",
                             "-af", pre, "-f", "null", "-")
    m = json.loads(log[log.rfind("{"):log.rfind("}") + 1])
    norm = (f"loudnorm=I={a.lufs}:TP={a.tp}:LRA=11:measured_I={m['input_i']}:"
            f"measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:"
            f"measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    af += [norm, "aresample=48000"]

    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    # -ss before -i also applies the rotation flag (autorotate) and the output has none
    reelkit.ffmpeg("-ss", f"{t0:.3f}", "-t", f"{length:.3f}", "-i", a.input,
                   "-vf", ",".join(vf), "-af", ",".join(af),
                   "-c:v", "libx264", "-profile:v", "high", "-preset", "slow", "-crf", "17",
                   "-maxrate", "45M" if W >= 3840 else "16M", "-bufsize", "60M" if W >= 3840 else "32M",
                   "-g", str(int(round(a.fps / 2))), "-bf", "2", "-pix_fmt", "yuv420p", "-r", f"{a.fps}",
                   "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
                   "-metadata:s:v:0", "rotate=0", "-movflags", "+faststart", a.out)
    print(f"{a.input} ({dur:.2f}s) -> {a.out} ({length:.2f}s, trimmed {t0:.2f}s head / "
          f"{dur - t1:.2f}s tail), loudness {m['input_i']} -> {a.lufs} LUFS")
    if a.cover is not None:
        cover = Path(a.out).with_name(Path(a.out).stem + "_cover.png")
        reelkit.ffmpeg("-ss", f"{a.cover:.2f}", "-i", a.out, "-frames:v", "1", cover)
        print(f"cover frame -> {cover}")
    if not a.no_qa:
        qa = Path(a.out).with_name(Path(a.out).stem + "_qa.md")
        subprocess.run([sys.executable, "-I", str(Path(__file__).with_name("qa.py")), a.out,
                        "--format", a.format, "--tp", str(max(a.tp, -1.0)), "-o", str(qa)])


if __name__ == "__main__":
    main()
