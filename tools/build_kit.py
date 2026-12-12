#!/usr/bin/env python3
"""Build a review kit from a video (an export to review, or raw footage to "watch").

Usage: python -I tools/build_kit.py VIDEO review/vN [--whisper small.en] [--no-spec]
       [--glossary edit/<slug>/glossary.txt]

Writes into the kit folder:
  reel.mp4 (copy, gitignored), audio.wav, audio16k.wav
  words.tsv (Whisper, if faster-whisper is installed), envelope_10ms.tsv, silences.tsv
  sheets/sheet_NN.png  frames every 0.5s, 6x2 grid, 6s per sheet, timestamp burned in
  frames/f_NN.jpg      full-size frame at second NN-1
  spec/spec_<t>s.png   6s spectrogram windows (0-8 kHz)
  cuts.txt             scene changes (B-roll in/out, jump cuts)
  stats.txt            loudness (LUFS/true peak), black/frozen/white frames
  README.md            what is where + measured facts (reviewers read this first)
"""
import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reelkit  # noqa: E402

HERE = Path(__file__).resolve().parent


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video")
    ap.add_argument("kit")
    ap.add_argument("--whisper", default="small.en", help="model name, or 'none'")
    ap.add_argument("--glossary")
    ap.add_argument("--no-spec", action="store_true")
    ap.add_argument("--scene", type=float, default=0.3, help="scene-change threshold")
    ap.add_argument("--format", default="reel", help="reel | short | long (long: sheets every 2 s, "
                    "frames every 5 s, no spectrograms unless --spec)")
    ap.add_argument("--spec", action="store_true", help="force spectrograms (long format)")
    a = ap.parse_args()
    F = reelkit.fmt(a.format)
    every = F["sheet_every"]
    frame_every = 1 if a.format != "long" else 5
    if a.format == "long" and not a.spec:
        a.no_spec = True

    kit = Path(a.kit)
    for d in ("sheets", "frames", "spec"):
        (kit / d).mkdir(parents=True, exist_ok=True)
    reel = kit / "reel.mp4"
    if Path(a.video).resolve() != reel.resolve():
        shutil.copyfile(a.video, reel)
    info = reelkit.probe(reel)
    dur = info["duration"]
    print(f"{reel}: {dur:.2f}s {info['width']}x{info['height']} {info['fps']:.2f}fps")

    reelkit.ffmpeg("-i", reel, "-vn", "-ac", "2", "-ar", "44100", kit / "audio.wav")
    reelkit.ffmpeg("-i", reel, "-vn", "-ac", "1", "-ar", "16000", kit / "audio16k.wav")
    py = sys.executable
    subprocess.run([py, "-I", str(HERE / "silences.py"), str(kit / "audio16k.wav"), "-o",
                    str(kit / "silences.tsv"), "--envelope", str(kit / "envelope_10ms.tsv"), "--min", "0.2"])

    words = False
    if a.whisper != "none":
        cmd = [py, "-I", str(HERE / "transcribe.py"), str(reel), "-o", str(kit / "words.tsv"),
               "--model", a.whisper]
        if a.glossary:
            cmd += ["--glossary", a.glossary]
        words = subprocess.run(cmd).returncode == 0
    if words:  # relabel silences with word context
        subprocess.run([py, "-I", str(HERE / "silences.py"), str(kit / "audio16k.wav"), "-o",
                        str(kit / "silences.tsv"), "--words", str(kit / "words.tsv"), "--min", "0.2"])

    font = reelkit.find_font(bold=True)
    fontopt = f"fontfile='{font}':" if font else ""
    stamp = (f"drawtext={fontopt}text='%{{eif\\:t\\:d}}.%{{eif\\:mod(t*10\\,10)\\:d}}s':x=6:y=6:"
             f"fontsize=22:fontcolor=yellow:box=1:boxcolor=black@0.6")
    vertical = info["height"] >= info["width"]
    tile, thumb = ("6x2", "scale=270:-2") if vertical else ("4x4", "scale=384:-2")
    per_sheet = every * (12 if vertical else 16)
    stamp = stamp.replace("%{eif\\:t\\:d}.%{eif\\:mod(t*10\\,10)\\:d}s",
                          "%{eif\\:t/60\\:d}m%{eif\\:mod(t\\,60)\\:d\\:2}s") if a.format == "long" else stamp
    reelkit.ffmpeg("-i", reel, "-vf", f"fps=1/{every},{thumb},{stamp},tile={tile}:padding=4:color=gray",
                   "-fps_mode", "vfr", kit / "sheets" / "sheet_%03d.png")
    reelkit.ffmpeg("-i", reel, "-vf", f"fps=1/{frame_every}", "-q:v", "3", kit / "frames" / "f_%04d.jpg")
    if not a.no_spec:
        t = 0.0
        while t < dur:
            reelkit.ffmpeg("-ss", f"{t:.2f}", "-t", "6", "-i", kit / "audio16k.wav", "-lavfi",
                           "showspectrumpic=s=1200x400:legend=1:scale=log:stop=8000",
                           kit / "spec" / f"spec_{int(t):02d}s.png")
            t += 6

    log = reelkit.ffmpeg_log("-i", reel, "-vf", f"select='gt(scene,{a.scene})',showinfo", "-an",
                             "-f", "null", "-")
    cuts = [float(m) for m in re.findall(r"pts_time:([\d.]+)", log)]
    (kit / "cuts.txt").write_text("".join(f"{c:.2f}\n" for c in cuts))

    stats = stats_for(reel)
    (kit / "stats.txt").write_text(stats)
    readme = [f"# Review kit: {kit.name}", "",
              f"Source: `{a.video}`. **Format: {a.format}** (STYLE.md section; reviewers judge in this mode)", "",
              f"- reel.mp4: {dur:.2f}s, {info['width']}x{info['height']}, {info['fps']:.2f} fps",
              "- audio.wav (44.1k stereo), audio16k.wav (mono)",
              "- words.tsv: Whisper word timings (start, end, prob, word)" if words else
              "- words.tsv: NOT built (faster-whisper missing); use the Descript SRT",
              "- envelope_10ms.tsv: RMS dB every 10 ms. silences.tsv: start, end, dur, kind "
              "(pause/gap/lead/tail; gap = silence inside a Whisper word = clipped word?)",
              f"- sheets/sheet_NNN.png: a frame every {every} s, {tile} grid, {per_sheet:g} s per sheet "
              f"(sheet_001 = 0-{per_sheet:g} s), timestamp top-left",
              f"- frames/f_NNNN.jpg: full-size frame every {frame_every} s (f_0001 = 0 s)",
              "- spec/spec_<t>s.png: 6 s spectrogram windows (0-8 kHz)" if not a.no_spec else "",
              f"- cuts.txt: {len(cuts)} scene changes (threshold {a.scene})",
              "- stats.txt: loudness, black/frozen/white frames", "",
              "## Measured", "", "```", stats.strip(), "```", "",
              "Tools: `.venv/bin/python -I`, `.venv/bin/ffmpeg`, `tools/qa.py` for pass/fail checks."]
    (kit / "README.md").write_text("\n".join(l for l in readme if l is not None) + "\n")
    print(f"kit ready: {kit}/README.md")


def stats_for(path):
    sys.path.insert(0, str(HERE))
    import qa
    r = qa.measure(path)
    return "\n".join(f"{k}: {v}" for k, v in r.items()) + "\n"


if __name__ == "__main__":
    main()
