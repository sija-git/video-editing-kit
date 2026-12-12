"""Shared helpers for the reel tools (ffmpeg lookup, probing, audio envelope, words.tsv).

Scripts in tools/ import this with an explicit sys.path entry for their own folder, so they
still work under `python -I`.
"""
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def tool(name):
    """Path to ffmpeg/ffprobe: $FFMPEG/$FFPROBE, then .venv/bin, then PATH."""
    env = os.environ.get(name.upper())
    if env:
        return env
    venv = ROOT / ".venv" / "bin" / name
    if venv.exists():
        return str(venv)
    found = shutil.which(name)
    if found:
        return found
    if name == "ffmpeg":
        try:  # imageio-ffmpeg ships a binary inside the package
            import imageio_ffmpeg
            return imageio_ffmpeg.get_ffmpeg_exe()
        except ImportError:
            pass
    return None


def ffmpeg(*args, quiet=True, check=True):
    """Run ffmpeg with args; returns CompletedProcess (stderr as text)."""
    cmd = [tool("ffmpeg") or "ffmpeg", "-hide_banner", "-nostdin", "-y"]
    if quiet:
        cmd += ["-loglevel", "error"]
    cmd += [str(a) for a in args]
    p = subprocess.run(cmd, capture_output=True, text=True)
    if check and p.returncode != 0:
        sys.exit(f"ffmpeg failed ({p.returncode}): {' '.join(cmd)}\n{p.stderr[-2000:]}")
    return p


def ffmpeg_log(*args):
    """Run ffmpeg at info level and return stderr (for filters that print stats)."""
    cmd = [tool("ffmpeg") or "ffmpeg", "-hide_banner", "-nostdin", "-y"] + [str(a) for a in args]
    return subprocess.run(cmd, capture_output=True, text=True).stderr


def probe(path):
    """Return dict: duration, width, height, fps, rotation, has_audio, sample_rate."""
    info = {"duration": 0.0, "width": 0, "height": 0, "fps": 30.0, "rotation": 0,
            "has_audio": False, "has_video": False, "sample_rate": 0}
    fp = tool("ffprobe")
    if fp:
        out = subprocess.run([fp, "-v", "error", "-print_format", "json", "-show_format",
                              "-show_streams", str(path)], capture_output=True, text=True).stdout
        data = json.loads(out or "{}")
        info["duration"] = float(data.get("format", {}).get("duration", 0) or 0)
        for s in data.get("streams", []):
            if s.get("codec_type") == "video" and not info["has_video"]:
                info["has_video"] = True
                info["width"], info["height"] = s.get("width", 0), s.get("height", 0)
                num, _, den = (s.get("avg_frame_rate") or "30/1").partition("/")
                if float(den or 1) and float(num or 0):
                    info["fps"] = float(num) / float(den or 1)
                rot = s.get("tags", {}).get("rotate")
                for sd in s.get("side_data_list", []):
                    if "rotation" in sd:
                        rot = sd["rotation"]
                info["rotation"] = int(float(rot or 0)) % 360
            if s.get("codec_type") == "audio" and not info["has_audio"]:
                info["has_audio"] = True
                info["sample_rate"] = int(s.get("sample_rate", 0) or 0)
        return info
    # No ffprobe (imageio-ffmpeg only ships ffmpeg): parse `ffmpeg -i` banner.
    err = subprocess.run([tool("ffmpeg") or "ffmpeg", "-hide_banner", "-i", str(path)],
                         capture_output=True, text=True).stderr
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", err)
    if m:
        info["duration"] = int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3])
    m = re.search(r"Stream #.*Video:.*?(\d{2,5})x(\d{2,5})", err)
    if m:
        info["has_video"] = True
        info["width"], info["height"] = int(m[1]), int(m[2])
    m = re.search(r"([\d.]+) fps", err)
    if m:
        info["fps"] = float(m[1])
    m = re.search(r"rotation of (-?[\d.]+) degrees", err) or re.search(r"rotate\s*:\s*(-?\d+)", err)
    if m:
        info["rotation"] = int(float(m[1])) % 360
    m = re.search(r"Stream #.*Audio:.*?(\d+) Hz", err)
    if m:
        info["has_audio"] = True
        info["sample_rate"] = int(m[1])
    return info


def load_audio(path, sr=16000):
    """Decode mono float32 samples at `sr` with ffmpeg."""
    import numpy as np
    cmd = [tool("ffmpeg") or "ffmpeg", "-hide_banner", "-nostdin", "-loglevel", "error",
           "-i", str(path), "-vn", "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"]
    raw = subprocess.run(cmd, capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32)


def envelope(samples, sr=16000, hop=0.01):
    """RMS level in dBFS every `hop` seconds (window = 2*hop)."""
    import numpy as np
    n = int(sr * hop)
    if len(samples) < n:
        return np.full(1, -100.0)
    frames = len(samples) // n
    x = samples[: frames * n].reshape(frames, n).astype(np.float64)
    ms = (x ** 2).mean(axis=1)
    ms = (ms + np.concatenate([ms[1:], ms[-1:]])) / 2  # 2-hop window, smoother
    return 10 * np.log10(ms + 1e-12)


def auto_threshold(env_db):
    """Silence threshold from the level distribution: between room tone and speech."""
    import numpy as np
    floor = float(np.percentile(env_db, 2))   # low percentile: tight cuts have little room tone
    speech = float(np.percentile(env_db, 90))
    thr = min(max(floor + 10.0, speech - 32.0, -60.0), speech - 12.0)
    return thr, floor, speech


def srt_words(path):
    """Words from an SRT (Descript export): each caption's time spread evenly over its words."""
    words = []
    for b in re.split(r"\n\s*\n", Path(path).read_text(encoding="utf-8-sig").strip()):
        m = re.search(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)", b)
        if not m:
            continue
        g = list(map(int, m.groups()))
        st = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000
        en = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000
        lines = b.splitlines()
        text = " ".join(lines[[i for i, l in enumerate(lines) if "-->" in l][0] + 1:])
        text = re.sub(r"^[A-Z][\w .'-]{0,30}:\s+", "", text)   # speaker label "Name: "
        toks = text.split()
        for i, t in enumerate(toks):
            words.append({"start": st + (en - st) * i / len(toks), "end": st + (en - st) * (i + 1) / len(toks),
                          "prob": 1.0, "word": t})
    return words


def read_words(path):
    """words.tsv rows: start, end, prob, word (tab separated, no header). An .srt also works
    (word times are then estimates: run transcribe.py when exact timing matters)."""
    if str(path).lower().endswith(".srt"):
        return srt_words(path)
    words = []
    for line in Path(path).read_text().splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) < 4 or not re.match(r"^-?[\d.]+$", parts[0]):
            continue
        words.append({"start": float(parts[0]), "end": float(parts[1]),
                      "prob": float(parts[2]), "word": parts[3].strip()})
    return words


def read_ranges(path):
    """removals.tsv rows: start, end[, reason]. Lines starting with # are ignored."""
    out = []
    if not path:
        return out
    for line in Path(path).read_text().splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        parts = line.split("\t") if "\t" in line else line.split(None, 2)
        if len(parts) < 2 or not re.match(r"^-?[\d.]+$", parts[0].strip()):
            continue
        out.append((float(parts[0]), float(parts[1]), parts[2].strip() if len(parts) > 2 else ""))
    return sorted(out)


def norm(word):
    return re.sub(r"[^\w$%']+", "", word.lower())


def ts(t):
    """Seconds -> m:ss.ss"""
    return f"{int(t // 60)}:{t % 60:05.2f}"


def find_font(bold=True, explicit=None):
    """Font path for PIL/drawtext: explicit, assets/fonts, then common system fonts."""
    if explicit:
        return explicit
    names = (["Manrope-ExtraBold", "Manrope-Bold", "Manrope", "Montserrat-Bold", "Inter-Bold",
              "InterDisplay-Bold", "DejaVuSans-Bold", "Arial Bold", "Helvetica"]
             if bold else ["Manrope-Medium", "Manrope", "Inter-Regular", "DejaVuSans", "Arial"])
    dirs = [ROOT / "assets" / "fonts", Path.home() / "Library/Fonts", Path("/Library/Fonts"),
            Path("/System/Library/Fonts"), Path("/usr/share/fonts"), Path.home() / ".fonts"]
    files = []
    for d in dirs:
        if d.exists():
            files += [p for p in d.rglob("*") if p.suffix.lower() in (".ttf", ".otf", ".ttc")]
    for name in names:
        for p in files:
            if p.stem.lower().replace(" ", "") == name.lower().replace(" ", ""):
                return str(p)
    for name in names:
        for p in files:
            if p.stem.lower().startswith(name.lower().split("-")[0]):
                return str(p)
    return None


# Per-format numbers (STYLE.md table). Tools take --format and read defaults from here.
FORMATS = {
    "reel": {"size": (1080, 1920), "fps": 30, "min": 15, "max": 90, "pause": 0.18, "max_pause": 0.30,
             "qa_pause": 0.4, "zoom_in": 1.12, "zoom_strong": 1.2, "push_after": 4.0, "hook": 2.0,
             "caption_words": 4, "caption_chars": 24, "thumb": (1080, 1920), "sheet_every": 0.5},
    "short": {"size": (1080, 1920), "fps": 30, "min": 10, "max": 180, "pause": 0.18, "max_pause": 0.30,
              "qa_pause": 0.4, "zoom_in": 1.12, "zoom_strong": 1.2, "push_after": 4.0, "hook": 2.0,
              "caption_words": 4, "caption_chars": 24, "thumb": (1080, 1920), "sheet_every": 0.5},
    "long": {"size": (1920, 1080), "fps": None, "min": 60, "max": 7200, "pause": 0.25, "max_pause": 0.45,
             "qa_pause": 0.7, "zoom_in": 1.08, "zoom_strong": 1.15, "push_after": 8.0, "hook": 30.0,
             "caption_words": 10, "caption_chars": 84, "thumb": (1280, 720), "sheet_every": 2.0},
}


def fmt(name):
    if name not in FORMATS:
        sys.exit(f"unknown --format {name!r}: use reel, short or long")
    return FORMATS[name]
