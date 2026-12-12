#!/usr/bin/env python3
"""Technical pass/fail QA of a finished reel (run on every export, before posting).

Usage: python -I tools/qa.py VIDEO [--format reel|short|long] [--lufs -14] [--tol 1] [--tp -1]
       [--max-pause S] [--min S --max S] [-o qa.md]

Checks: resolution 1080x1920 (or 9:16), fps, duration window, integrated loudness and
true peak, black frames, white flashes, frozen video, silent holes, audio/video length
mismatch, leading/trailing dead air. Exit code 1 if anything fails.
"""
import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reelkit  # noqa: E402


def spans(log, start_key, end_key):
    starts = [float(x) for x in re.findall(start_key + r":\s*(-?[\d.]+)", log)]
    ends = [float(x) for x in re.findall(end_key + r":\s*(-?[\d.]+)", log)]
    return list(zip(starts, ends + [None] * (len(starts) - len(ends))))


def measure(path, max_pause=0.4, freeze=1.0):
    info = reelkit.probe(path)
    r = {"duration_s": round(info["duration"], 2), "size": f"{info['width']}x{info['height']}",
         "fps": round(info["fps"], 2), "rotation": info["rotation"]}
    if info["has_audio"]:
        log = reelkit.ffmpeg_log("-i", path, "-vn", "-af", "ebur128=peak=true", "-f", "null", "-")
        summ = log[log.rfind("Summary:"):]
        m = re.search(r"I:\s*(-?[\d.]+) LUFS", summ)
        r["lufs_integrated"] = float(m[1]) if m else None
        m = re.search(r"Peak:\s*(-?[\d.]+|-inf) dBFS", summ)
        r["true_peak_dbtp"] = float(m[1]) if m and m[1] != "-inf" else None
        log = reelkit.ffmpeg_log("-i", path, "-vn", "-af", f"silencedetect=n=-45dB:d={max_pause}",
                                 "-f", "null", "-")
        r["silences"] = [(round(s, 2), round(e, 2) if e is not None else None)
                         for s, e in spans(log, "silence_start", "silence_end")]
    else:
        r["lufs_integrated"] = r["true_peak_dbtp"] = None
        r["silences"] = []
    log = reelkit.ffmpeg_log("-i", path, "-an", "-vf",
                             f"blackdetect=d=0.05:pix_th=0.10,freezedetect=n=0.003:d={freeze},"
                             "signalstats,metadata=print:key=lavfi.signalstats.YAVG", "-f", "null", "-")
    r["black"] = [(round(s, 2), round(e, 2)) for s, e in
                  zip(map(float, re.findall(r"black_start:([\d.]+)", log)),
                      map(float, re.findall(r"black_end:([\d.]+)", log)))]
    r["frozen"] = [(round(s, 2), round(e, 2) if e is not None else None)
                   for s, e in spans(log, "freeze_start", "freeze_end")]
    # white flashes: frames with average luma > 235 (blank white screens, flashy transitions)
    times = [float(t) for t in re.findall(r"pts_time:([\d.]+)", log)]
    yavg = [float(y) for y in re.findall(r"YAVG=([\d.]+)", log)]
    white = [t for t, y in zip(times, yavg) if y > 235]
    r["white_frames"] = len(white)
    r["white_first_at"] = round(white[0], 2) if white else None
    # flashes = white runs shorter than 0.3 s (a white web page held on screen is not a flash)
    runs, cur = [], []
    for t in white:
        if cur and t - cur[-1] > 0.1:
            runs.append(cur)
            cur = []
        cur.append(t)
    if cur:
        runs.append(cur)
    r["white_flashes"] = [round(x[0], 2) for x in runs if x[-1] - x[0] < 0.3]
    return r


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video")
    ap.add_argument("--lufs", type=float, default=-14.0)
    ap.add_argument("--tol", type=float, default=1.0)
    ap.add_argument("--tp", type=float, default=-1.0)
    ap.add_argument("--format", default="reel", help="reel | short | long")
    ap.add_argument("--max-pause", type=float, default=None)
    ap.add_argument("--min", type=float, default=None, help="min duration (s)")
    ap.add_argument("--max", type=float, default=None, help="max duration (s)")
    ap.add_argument("-o", "--out")
    a = ap.parse_args()
    F = reelkit.fmt(a.format)
    a.max_pause = F["qa_pause"] if a.max_pause is None else a.max_pause
    a.min = F["min"] if a.min is None else a.min
    a.max = F["max"] if a.max is None else a.max
    TW, TH = F["size"]

    r = measure(a.video, a.max_pause, freeze=1.0 if a.format != "long" else 4.0)
    dur = r["duration_s"]
    w, h = map(int, r["size"].split("x"))
    inner = [s for s in r["silences"] if s[0] > 0.05 and (s[1] or dur) < dur - 0.05]
    lead = next((s for s in r["silences"] if s[0] <= 0.05), None)
    tail = next((s for s in r["silences"] if (s[1] or dur) >= dur - 0.05 and s[0] > 0.05), None)
    checks = [
        (f"{a.format}: {TW}x{TH}", (w, h) == (TW, TH) or (a.format == "long" and (w, h) == (3840, 2160)),
         r["size"] + ("" if abs(w / h - TW / TH) < 0.01 else " (wrong aspect)")),
        ("fps 23.976-60", 23.9 <= r["fps"] <= 60, r["fps"]),
        (f"duration {a.min:.0f}-{a.max:.0f}s", a.min <= dur <= a.max, dur),
        (f"loudness {a.lufs}±{a.tol} LUFS", r["lufs_integrated"] is not None and
         abs(r["lufs_integrated"] - a.lufs) <= a.tol, r["lufs_integrated"]),
        (f"true peak <= {a.tp} dBTP", r["true_peak_dbtp"] is not None and r["true_peak_dbtp"] <= a.tp,
         r["true_peak_dbtp"]),
        (f"no pause > {a.max_pause}s", not inner, inner[:6]),
        ("no dead air at start", lead is None, lead),
        ("tail silence <= 0.6s" if a.format != "long" else "tail silence <= 25s (end screen)",
         tail is None or dur - tail[0] <= (0.6 if a.format != "long" else 25), tail),
        ("no black frames", not r["black"], r["black"][:6]),
        ("no white frames" if a.format != "long" else "no white flashes",
         (r["white_frames"] == 0) if a.format != "long" else not r["white_flashes"],
         f"{r['white_frames']} frames, first {r['white_first_at']}, flashes {r['white_flashes'][:6]}"),
        ("no frozen video > 1s" if a.format != "long" else "no frozen video > 4s", not r["frozen"], r["frozen"][:6]),
        ("no rotation flag", r["rotation"] == 0, r["rotation"]),
    ]
    lines = [f"# QA: {Path(a.video).name}", "", "| check | result | value |", "|---|---|---|"]
    for name, ok, val in checks:
        lines.append(f"| {name} | {'PASS' if ok else 'FAIL'} | {val} |")
    fails = [c for c in checks if not c[1]]
    lines += ["", f"**{len(checks) - len(fails)}/{len(checks)} pass**"]
    text = "\n".join(lines) + "\n"
    if a.out:
        Path(a.out).write_text(text)
    print(text)
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
