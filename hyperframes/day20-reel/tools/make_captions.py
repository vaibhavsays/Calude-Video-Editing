#!/usr/bin/env python3
"""words.json -> captions.js (WCUES on the ORIGINAL clock; index.html maps them through T()).

Words marked "drop" (fillers and false starts, ^word in caption_script.txt) are left out. A few word starts are moved
to the onset seen in the waveform where the aligner was late (the cuts make these words start right after a jump).
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
W = json.loads((HERE / "words.json").read_text())
# (word, aligned start) -> onset from the waveform / Descript's word times
FIX = {("aapka", 90.83): 91.06,   # "101%" is said in full ("hundred one percent"): aapka starts after it
       ("cover", 30.01): 30.20, ("karte", 30.28): 30.42}   # after "topics" (k closure 30.19)
for w in W:
    for (txt, t0), t in FIX.items():
        if w["w"] == txt and abs(w["s"] - t0) < 0.02: w["s"] = t
cues = []
for w in W:
    if w["brk"] or not cues: cues.append([])
    if not w["drop"]: cues[-1].append(w)
cues = [c for c in cues if c]
out = []
for k, c in enumerate(cues):
    s = round(c[0]["s"] - 0.04, 3)
    e = round(cues[k + 1][0]["s"] - 0.04, 3) if k + 1 < len(cues) else round(c[-1]["e"] + 0.3, 3)
    if k + 1 < len(cues) and e - c[-1]["e"] > 0.6: e = round(c[-1]["e"] + 0.35, 3)
    out.append([s, e, [[round(w["s"], 3), w["w"]] for w in c]])
js = ("// Word-timed Hinglish captions (Roman script) on the ORIGINAL (raw/query_fanout_day20.mp4) clock: Descript segment\n"
      "// starts + Parakeet anchors + voiced-audio fit (tools/align_words.py). Each cue: [start, end, [[word_start, word], ...]].\n"
      "const WCUES = " + json.dumps(out, ensure_ascii=False) + ";\n"
      "WCUES.forEach(([s, e, ws]) => CUES.push([T(s), T(e), ws.map(([t, x]) => [T(t), x])]));\n")
(HERE.parent / "captions.js").write_text(js)
for c in out: print(f"{c[0]:6.2f} {c[1]:6.2f}  " + " ".join(f"{w}@{t:.2f}" for t, w in c[2]))
print(len(out), "cues")
