#!/usr/bin/env python3
"""Compare our reel against one or more reference profiles (analyze_reference.py output).

Usage: python -I tools/style_compare.py references/a/profile.json [references/b/profile.json ...]
       --ours references/_ours_<slug>/profile.json [-o edit/<slug>/style_gap.md]

Make `--ours` by running analyze_reference.py on our export. The table shows each metric's
reference range (min-max across refs), our value, and what to change.
"""
import argparse
import json
from pathlib import Path

METRICS = [  # (label, path, unit, advice if ours is low, advice if high)
    ("cuts per 10 s", "pacing.cuts_per_10s", "", "cut more often / add punch-ins or B-roll", "fewer cuts, let lines land"),
    ("median shot length", "pacing.shot_median_s", "s", "hold shots longer", "cut tighter / add a visual change"),
    ("longest shot", "pacing.shot_max_s", "s", "", "break long shots with a punch-in, B-roll or graphic"),
    ("first cut", "pacing.first_cut_s", "s", "", "first visual change earlier (hook punch-in)"),
    ("slow-push shots", "cuts.slow_push_shots", "", "add slow pushes on long shots", ""),
    ("speech rate", "speech.wpm", "wpm", "tighten pauses (cutlist --max-pause lower)", "leave more air (--pause higher)"),
    ("first word", "speech.first_word_s", "s", "", "start on the first word (trim the lead)"),
    ("words in first 3 s", "speech.words_first_3s", "", "denser hook line", ""),
    ("pauses > 0.4 s", "speech.pauses_over_0.4s", "", "", "remove long pauses"),
    ("tail after last word", "speech.tail_after_last_word_s", "s", "", "end sooner after the payoff"),
    ("loudness", "sound.lufs", "LUFS", "louder (finish.py --lufs)", "quieter"),
    ("bed under voice", "sound.bed_under_voice_db", "dB", "music too loud / raise voice", "music too quiet or absent"),
    ("SFX on cuts", "sound.cuts_with_transient", "", "add whooshes/pops on cuts", "fewer SFX"),
    ("saturation", "look.saturation_mean", "", "more saturation in the grade", "less saturation"),
    ("contrast", "look.contrast", "", "more contrast", "less contrast"),
    ("duration", "duration_s", "s", "", "shorter"),
]


def get(d, path):
    for k in path.split("."):
        d = d.get(k) if isinstance(d, dict) else None
    return d


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("refs", nargs="+")
    ap.add_argument("--ours", required=True)
    ap.add_argument("-o", "--out")
    a = ap.parse_args()
    refs = [json.loads(Path(r).read_text()) for r in a.refs]
    ours = json.loads(Path(a.ours).read_text())
    lines = [f"# Style gap: {ours.get('name')} vs {', '.join(r.get('name', '?') for r in refs)}", "",
             "| metric | reference | ours | change |", "|---|---|---|---|"]
    for label, path, unit, low, high in METRICS:
        vals = [v for v in (get(r, path) for r in refs) if isinstance(v, (int, float))]
        mine = get(ours, path)
        if not vals or not isinstance(mine, (int, float)):
            continue
        lo, hi = min(vals), max(vals)
        pad = max(abs(hi - lo) * 0.15, abs(hi) * 0.1, 0.05)
        verdict = "ok"
        if mine < lo - pad and low:
            verdict = low
        elif mine > hi + pad and high:
            verdict = high
        rng = f"{lo}" if lo == hi else f"{lo}-{hi}"
        lines.append(f"| {label} | {rng} {unit} | {mine} {unit} | {verdict} |")
    text = "\n".join(lines) + "\n"
    if a.out:
        Path(a.out).write_text(text)
    print(text)


if __name__ == "__main__":
    main()
