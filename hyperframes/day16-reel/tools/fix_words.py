#!/usr/bin/env python3
"""Pin a few words in words.json to Parakeet's measured onsets where the fuzzy alignment slipped
("XML sitemaps and HTML sitemaps": Parakeet hears "site maps" as two words; "H1s" heard as "at once";
"Capterra" heard as "Capturea"). Run after align_words.py, before make_captions.py."""
import json
from pathlib import Path
p = Path(__file__).resolve().parent / "words.json"
W = json.loads(p.read_text())
PIN = [("*XML", 14.36), ("sitemaps*", 14.84), ("and", 15.24), ("*HTML", 15.32), ("sitemaps*.", 15.88),
       ("*H1s*", 24.70), ("*Capterra*,", 36.14)]
for word, t in PIN:
    cand = [w for w in W if w["w"] == word and abs(w["s"] - t) < 1.5]
    assert cand, word
    w = min(cand, key=lambda w: abs(w["s"] - t))
    w["s"] = t
p.write_text(json.dumps(W, ensure_ascii=False, indent=0))
print("pinned", len(PIN), "words")
