#!/usr/bin/env python3
"""Edit decision list for Day 16 (10 things to do after your website goes live), from raw/day16.mp4 (39.9 s, four
takes cut at 3.77, 28.1 and 32.5 s; raw file in the DAY16 GitHub release, over 100 MB).

Pauses longer than 0.30 s are shortened (0.20 s kept after a word, 0.12 s before the next).

    python3 tools/edl.py   -> edl.json + edl.js
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
TAKES = [(0.0, 39.80)]
LEAD, TAIL, MIN_PAUSE = 0.20, 0.12, 0.30

sil = [tuple(map(float, l.split())) for l in open(HERE / "silences.txt") if l.strip()]
keep = []
for a, b in TAKES:
    t = a
    for s, e in sil:
        if e - s > MIN_PAUSE and s > a and e < b:
            if s + LEAD > t: keep.append([round(t, 3), round(s + LEAD, 3)])
            t = e - TAIL
    if b > t: keep.append([round(t, 3), round(b, 3)])
# merge joins that remove almost nothing (a cut there would only add a jump)
m = []
for a, b in keep:
    if m and a - m[-1][1] < 0.1: m[-1][1] = max(m[-1][1], b)
    else: m.append([a, b])
keep = m
# never show a few frames of the next camera take before a cut: split at take changes, drop slivers
TAKE_CUTS = [113 / 30, 843 / 30, 975 / 30]
sp = []
for a, b in keep:
    pts = [a] + [c for c in TAKE_CUTS if a < c < b] + [b]
    sp += [[x, y] for x, y in zip(pts, pts[1:]) if y - x >= 0.25]
keep = sp
dur = round(sum(b - a for a, b in keep), 3)
(HERE.parent / "edl.json").write_text(json.dumps({"keep": keep, "duration": dur}, indent=1))
(HERE.parent / "edl.js").write_text("window.KEEP = " + json.dumps(keep) + ";\nwindow.EDL_DURATION = " + str(dur) + ";\n")
print(len(keep), "segments, duration", dur)
