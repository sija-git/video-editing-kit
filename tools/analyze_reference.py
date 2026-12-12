#!/usr/bin/env python3
"""Measure how a reference reel is edited -> references/<name>/profile.json + profile.md.

Usage: python -I tools/analyze_reference.py CLIP.mp4 references/<name> [--whisper small.en|none]
       [--title "..."] [--url https://...] [--tags "talking head, tool demo"]

Measures (numbers the editor/animator/sfx skills can copy):
- pacing: shots, cuts per 10 s, shot length (mean/median/min/max), first cut time
- cut types: each cut classified as punch-in (with zoom factor), zoom-out, or new shot/B-roll
  by matching the frames either side of the cut at zoom factors 1.0-1.5
- speech: words per minute, time to first word, pauses (count, longest), words in first 3 s
- sound: loudness, level under the voice in pauses (music bed or silence), sharp transients
  at cuts (SFX on cuts)
- look: brightness, contrast, saturation; bands of the frame that hold text most of the
  time (caption/header position)
- ending: tail after the last word, fade to black or not
Also builds a kit (sheets/frames) in <dir>/kit so you can LOOK at it: the profile.md has a
"Watched" section to fill in by eye (caption style, graphics, transitions, hook, ending).
"""
import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reelkit  # noqa: E402
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
GW, GH = 108, 192   # analysis frame size (9:16; 16:9 sources are analysed at 192x108)


def gray_frames(path, fps, wide=False):
    gw, gh = (GH, GW) if wide else (GW, GH)
    cmd = [reelkit.tool("ffmpeg") or "ffmpeg", "-hide_banner", "-loglevel", "error", "-i", str(path),
           "-vf", f"fps={fps},scale={gw}:{gh}:force_original_aspect_ratio=increase,crop={gw}:{gh},format=gray",
           "-f", "rawvideo", "-"]
    raw = subprocess.run(cmd, capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.uint8).reshape(-1, gh, gw)   # uint8: long videos stay small


def zoom_crop(img, z):
    """Centre-crop by 1/z and resize back (nearest-free bilinear via numpy)."""
    h, w = img.shape
    ch, cw = h / z, w / z
    ys = np.linspace((h - ch) / 2, (h + ch) / 2 - 1, h)
    xs = np.linspace((w - cw) / 2, (w + cw) / 2 - 1, w)
    y0, x0 = np.floor(ys).astype(int), np.floor(xs).astype(int)
    y1, x1 = np.minimum(y0 + 1, h - 1), np.minimum(x0 + 1, w - 1)
    fy, fx = (ys - y0)[:, None], (xs - x0)[None, :]
    a = img[y0][:, x0] * (1 - fx) + img[y0][:, x1] * fx
    b = img[y1][:, x0] * (1 - fx) + img[y1][:, x1] * fx
    return a * (1 - fy) + b * fy


def corr(a, b):
    a = a - a.mean()
    b = b - b.mean()
    d = np.sqrt((a * a).sum() * (b * b).sum())
    return float((a * b).sum() / d) if d else 0.0


def classify(before, after):
    """Return (kind, zoom, score). Same shot at a different zoom -> punch-in / zoom-out."""
    before, after = before.astype(np.float32), after.astype(np.float32)
    best = ("cut", 1.0, corr(before, after))
    for z in np.arange(1.04, 1.52, 0.02):
        c_in = corr(zoom_crop(before, z), after)
        c_out = corr(before, zoom_crop(after, z))
        if c_in > best[2]:
            best = ("punch-in", round(float(z), 2), c_in)
        if c_out > best[2]:
            best = ("zoom-out", round(float(z), 2), c_out)
    kind, z, c = best
    if c < 0.75:
        return "new shot / B-roll", 1.0, c
    if kind == "cut":
        return "jump cut (same framing)", 1.0, c
    return kind, z, c


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("clip")
    ap.add_argument("outdir")
    ap.add_argument("--whisper", default="small.en")
    ap.add_argument("--title", default="")
    ap.add_argument("--url", default="")
    ap.add_argument("--tags", default="")
    ap.add_argument("--format", default=None, help="reel | short | long (default: from the aspect ratio)")
    a = ap.parse_args()

    out = Path(a.outdir)
    out.mkdir(parents=True, exist_ok=True)
    clip = out / ("clip" + Path(a.clip).suffix.lower())
    if Path(a.clip).resolve() != clip.resolve():
        shutil.copyfile(a.clip, clip)
    info = reelkit.probe(clip)
    dur = info["duration"]

    # kit for eyes: sheets, frames, words, silences, stats
    a.format = a.format or ("long" if info["width"] > info["height"] else "reel")
    subprocess.run([sys.executable, "-I", str(HERE / "build_kit.py"), str(clip), str(out / "kit"),
                    "--whisper", a.whisper, "--no-spec", "--format", a.format], check=False)
    kit = out / "kit"
    (kit / "reel.mp4").unlink(missing_ok=True)   # clip.mp4 already holds it

    # ---- cuts from frame differences
    fps = 15.0 if dur <= 300 else 6.0      # long-form: coarser, still catches cuts
    fr = gray_frames(clip, fps, wide=info["width"] > info["height"])
    diff = np.array([np.abs(fr[i + 1].astype(np.int16) - fr[i]).mean() for i in range(len(fr) - 1)]) \
        if len(fr) > 1 else np.zeros(1)
    # a cut = a frame-difference spike well above its own neighbourhood (±1 s), so subtle
    # punch-ins on a static talking head are caught and camera motion isn't
    w = int(fps)
    idx = []
    for i in range(1, len(diff) - 1):
        local = float(np.median(diff[max(0, i - w):i + w + 1]))
        # cuts are one-frame spikes; camera moves/gestures rise and fall smoothly
        if diff[i] > max(5.0, local * 2.8) and diff[i] >= 2 * diff[i - 1] and diff[i] >= 2 * diff[i + 1]:
            idx.append(i)
    cuts = []
    for i in idx:
        if cuts and (i + 1) / fps - cuts[-1]["t"] < 0.2:
            continue
        kind, z, c = classify(fr[i], fr[i + 1])
        cuts.append({"t": round((i + 1) / fps, 2), "kind": kind, "zoom": z, "match": round(c, 2)})
    bounds = [0.0] + [c["t"] for c in cuts] + [dur]
    shots = np.diff(bounds)
    kinds = {}
    for c in cuts:
        kinds[c["kind"]] = kinds.get(c["kind"], 0) + 1
    zooms = [c["zoom"] for c in cuts if c["kind"] in ("punch-in", "zoom-out")]

    # ---- slow push-ins inside shots (scale drift between shot start and end)
    pushes = 0
    for s0, s1 in zip(bounds[:-1], bounds[1:]):
        if s1 - s0 < 2.0:
            continue
        i0, i1 = int((s0 + 0.2) * fps), min(len(fr) - 1, int((s1 - 0.2) * fps))
        k, z, c = classify(fr[i0], fr[i1])
        if k == "punch-in" and c > 0.85:
            pushes += 1

    # ---- text bands: share of frames where a band's edge density stands out
    sub = fr[::max(1, len(fr) // 600)].astype(np.float32)     # at most ~600 frames
    ed = np.abs(np.diff(sub, axis=2)).mean(axis=2)          # per-row horizontal edge energy
    rows = ed.shape[1] - ed.shape[1] % 12
    bands = ed[:, :rows].reshape(len(sub), 12, -1).mean(axis=2)      # 12 horizontal bands
    hot = (bands > np.median(bands, axis=1, keepdims=True) * 1.6).mean(axis=0)
    text_bands = [f"{int(b * 100 / 12)}-{int((b + 1) * 100 / 12)}%" for b in np.argsort(-hot)[:3] if hot[b] > 0.35]

    # ---- look
    lum = sub.mean() if len(sub) else 0
    contrast = sub.std(axis=(1, 2)).mean() if len(sub) else 0
    log = reelkit.ffmpeg_log("-i", clip, "-vf", "fps=2,signalstats,metadata=print:key=lavfi.signalstats.SATAVG",
                             "-an", "-f", "null", "-")
    import re
    sat = [float(x) for x in re.findall(r"SATAVG=([\d.]+)", log)]
    tail_lum = fr[-int(fps * 0.4):].mean() if len(fr) > fps else lum

    # ---- sound
    env_rows = [l.split("\t") for l in (kit / "envelope_10ms.tsv").read_text().splitlines()] \
        if (kit / "envelope_10ms.tsv").exists() else []
    env = np.array([float(r[1]) for r in env_rows]) if env_rows else np.zeros(1)
    words = reelkit.read_words(kit / "words.tsv") if (kit / "words.tsv").exists() else []
    speech_db = float(np.percentile(env, 90)) if len(env) > 1 else None
    if words:
        gaps = [(w1["end"] + 0.05, w2["start"] - 0.05) for w1, w2 in zip(words, words[1:])
                if w2["start"] - w1["end"] > 0.25]
        pause_lv = [float(np.median(env[int(s * 100):int(e * 100)])) for s, e in gaps if int(e * 100) > int(s * 100)]
        under = float(np.median(pause_lv)) if pause_lv else float(np.percentile(env, 10))
        wpm = len(words) / max(0.1, (words[-1]["end"] - words[0]["start"])) * 60
        first_word = words[0]["start"]
        first3 = sum(1 for w in words if w["start"] < 3.0)
        tail = dur - words[-1]["end"]
        pauses = [w2["start"] - w1["end"] for w1, w2 in zip(words, words[1:])]
        long_p = sum(1 for p in pauses if p > 0.4)
        max_p = max(pauses) if pauses else 0
    else:
        # no transcript: use the detected silences/pauses as "pauses" (may be music-free gaps)
        sil = [l.split("\t") for l in (kit / "silences.tsv").read_text().splitlines()[1:]] \
            if (kit / "silences.tsv").exists() else []
        lv = [float(np.median(env[int(float(r[0]) * 100):int(float(r[1]) * 100)])) for r in sil
              if len(r) > 1 and r[-1] == "pause"]
        under = float(np.median(lv)) if lv else None
        wpm = first_word = first3 = tail = long_p = max_p = None
    # transients at cuts: a jump > 12 dB within 0.25 s of the cut while no word starts there
    # (a word onset right after a cut is normal speech, not an SFX). Without words it's a guess.
    sfx_hits = 0
    for c in cuts:
        i = int(c["t"] * 100)
        seg = env[max(0, i - 25):i + 25]
        if len(seg) > 6 and np.max(np.diff(seg)) > 12:
            if words and any(abs(w["start"] - c["t"]) < 0.3 for w in words):
                continue
            sfx_hits += 1
    stats = (kit / "stats.txt").read_text() if (kit / "stats.txt").exists() else ""
    lufs = re.search(r"lufs_integrated: (-?[\d.]+)", stats)

    prof = {
        "name": out.name, "format": a.format, "title": a.title, "url": a.url, "tags": [t.strip() for t in a.tags.split(",") if t.strip()],
        "duration_s": round(dur, 2), "size": f"{info['width']}x{info['height']}",
        "pacing": {
            "shots": len(shots), "cuts_per_10s": round(len(cuts) / dur * 10, 2) if dur else 0,
            "shot_mean_s": round(float(shots.mean()), 2), "shot_median_s": round(float(np.median(shots)), 2),
            "shot_min_s": round(float(shots.min()), 2), "shot_max_s": round(float(shots.max()), 2),
            "first_cut_s": cuts[0]["t"] if cuts else None,
        },
        "cuts": {"by_kind": kinds, "zoom_factors": sorted(set(zooms)), "slow_push_shots": pushes, "list": cuts},
        "speech": {"wpm": round(wpm) if wpm else None, "first_word_s": first_word, "words_first_3s": first3,
                   "pauses_over_0.4s": long_p, "longest_pause_s": round(max_p, 2) if max_p is not None else None,
                   "tail_after_last_word_s": round(tail, 2) if tail is not None else None},
        "sound": {"lufs": float(lufs[1]) if lufs else None, "speech_db": speech_db,
                  "pause_level_db": round(under, 1) if under is not None else None,
                  "bed_under_voice_db": round(speech_db - under, 1) if speech_db is not None and under is not None else None,
                  "cuts_with_transient": sfx_hits, "transients_checked_against_words": bool(words)},
        "look": {"luma_mean": round(float(lum), 1), "contrast": round(float(contrast), 1),
                 "saturation_mean": round(float(np.mean(sat)), 1) if sat else None,
                 "text_bands_from_top": text_bands, "ends_black": bool(tail_lum < 20)},
    }
    (out / "profile.json").write_text(json.dumps(prof, indent=1))

    p, s, sp, so, lk = prof["pacing"], prof["cuts"], prof["speech"], prof["sound"], prof["look"]
    bed = so["bed_under_voice_db"]
    bed_txt = "n/a (no pauses found)" if bed is None else (f"{bed} dB under the voice in pauses " +
                                         ("(music bed likely)" if so["pause_level_db"] > -50 else "(silence: no music)"))
    md = f"""# Reference: {a.title or out.name}

{('URL: ' + a.url) if a.url else ''}
Tags: {', '.join(prof['tags']) or '-'}. Clip: `{clip.name}` ({prof['duration_s']} s, {prof['size']}). Kit: `kit/` (sheets every 0.5 s).

## Measured
| | |
|---|---|
| shots / cuts per 10 s | {p['shots']} / {p['cuts_per_10s']} |
| shot length mean / median / min / max | {p['shot_mean_s']} / {p['shot_median_s']} / {p['shot_min_s']} / {p['shot_max_s']} s |
| first cut | {p['first_cut_s']} s |
| cut types | {', '.join(f'{k}: {v}' for k, v in s['by_kind'].items()) or '-'} |
| zoom factors used | {', '.join(map(str, s['zoom_factors'])) or '-'}; slow push in {s['slow_push_shots']} shots |
| speech rate | {sp['wpm']} wpm; first word at {sp['first_word_s']} s; {sp['words_first_3s']} words in first 3 s |
| pauses | {sp['pauses_over_0.4s']} over 0.4 s; longest {sp['longest_pause_s']} s; tail after last word {sp['tail_after_last_word_s']} s |
| loudness | {so['lufs']} LUFS |
| under the voice | {bed_txt} |
| SFX-like transients on cuts | {so['cuts_with_transient']} of {len(cuts)}{'' if words else ' (no transcript: speech onsets counted too, check the spectrogram)'} |
| look | luma {lk['luma_mean']}, contrast {lk['contrast']}, saturation {lk['saturation_mean']} |
| text most often in bands (from top) | {', '.join(lk['text_bands_from_top']) or '-'} |
| ends on black | {lk['ends_black']} |

Numbers are automatic: cut detection can miss soft transitions, and "text bands" is a heuristic. Trust the sheets.

## Watched (fill in after reading every sheet in kit/sheets)
- Hook (first 3 s): what is said/shown, first frame, text on screen:
- Captions: font feel, size (% of width), case, colours/highlight, position, words per page, animation:
- Header / titles:
- B-roll and graphics: types (screenshots, screen recording, stock, motion graphics), layout (full/split/card), length:
- Transitions:
- Zoom style (punch-ins on what words? slow pushes?):
- Colour / look:
- Sound: music genre and level, SFX types and where:
- Ending:

## Steal this (3-5 rules to copy, each measurable)
1.
"""
    (out / "profile.md").write_text(md)
    print(f"-> {out}/profile.md, profile.json, kit/ ({len(cuts)} cuts, {p['cuts_per_10s']}/10s)")


if __name__ == "__main__":
    main()
