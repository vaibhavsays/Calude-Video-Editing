#!/usr/bin/env python3
"""Edit decision list for Day 20 (query fan-out, practical: the free Wellows "Query Fan-Out Generator" turns one seed
keyword into the related searches AI engines run, scored and sorted by tier), from raw/query_fanout_day20.mp4
(1080x1920, 30 fps CFR, 3052 frames, 101.73 s, untagged colour; raw file in the DAY20 GitHub release, over 100 MB).

The take: talking head (0-42.9 s), a handheld pan to his PC (42.9-46 s), the phone filming the monitor while he fills
in the tool and reads the results (46-97.9 s), and his own hard cut on source frame 2937 back to the talking head for
the sign-off.

Cuts, all whole frames on the source's own 30 fps grid, with the audio cut at the same instants:
  * 0.24 s of silence before "Okay": 3 frames trimmed, 0.14 s kept before his first word
  * long pauses (voice under -40.7 dBFS, 15 dB below his speech median, for > 0.25 s) shortened to ~0.32 s (0.20 s kept
    after the last word, 0.12 s before the next) when that removes at least 8 frames; the pause before his own cut is
    trimmed so our cut lands exactly on his (frames 2929-2936 before frame 2937)
  * one false start, three fillers and one stumble, cut where the waveform has a clean boundary on the frame grid
    (10 ms level + high-band share), each join re-transcribed (Parakeet) to check it reads as one clean phrase:
      frames 156-175   "jaise ki las|t week, uh, las|t video"   t-closure of the 1st "last" -> t-closure of the 2nd
      frames 294-305   "keywords, | uh, | phrase"                silence after "keywords" -> silence before "phrase"
      frames 580-591   "search, | uh, | kya"                     end of "search" -> k-closure of "kya"
      frames 1348-1378 "ek | well, well-uh, well-uh, | Wellows"  silence after "ek" -> the w of "Wellows" (under the
                                                                 tool card, so the picture cut is not seen)
      frames 2834-2857 "with your | uh | website"               silence after "your" -> the w of "website"
The take ends on frame 3051 (0.1 s after "see you in the next one"), held for 45 frames (1.5 s) under the end card.

    python3 tools/edl.py   -> ../edl.json + ../edl.js
"""
import json, math
from pathlib import Path

HERE = Path(__file__).resolve().parent
FPS = 30
N_SRC = 3052
FIRST = 3                                   # keep source frames >= FIRST
LAST = 3052                                 # keep source frames < LAST
HOLD = 45                                   # end card: frame LAST-1 held for 45 frames (1.5 s)
LEAD, TAIL, MIN_CUT = 0.20, 0.12, 8
# pauses from the voice envelope (start, end in s): under -40.7 dBFS (speech median -25.7) for >= 0.25 s
PAUSES = [(3.724, 4.16), (8.62, 8.992), (16.328, 16.652), (17.576, 17.972), (25.104, 25.496), (28.532, 28.928),
          (30.664, 31.116), (32.396, 32.768), (36.064, 36.48), (39.768, 40.216), (42.468, 42.78), (48.552, 49.168),
          (53.728, 54.104), (54.824, 55.12), (56.5, 56.804), (61.196, 61.648), (65.452, 66.16), (68.244, 68.668),
          (76.808, 77.22), (78.98, 79.304), (81.256, 81.512), (85.852, 86.232), (89.676, 90.076), (94.448, 94.788),
          (97.432, 97.98)]
MANUAL = [(156, 176), (294, 306), (580, 592), (1348, 1379), (2834, 2858), (2929, 2937)]   # removed source frames [a, b)
SRC_CUTS = [2937]                          # his own hard cut in the source (first frame after it)
# the pan to his PC (shaky): under the tool card the picture holds the first steady screen frame instead
PAN = (1286, 1392)                         # source frames [a, b) shown as frame b


def removed():
    cuts = list(MANUAL)
    for s, e in PAUSES:
        a, b = math.ceil((s + LEAD) * FPS), math.floor((e - TAIL) * FPS)
        if b - a >= MIN_CUT and not any(x < b and a < y for x, y in MANUAL):
            cuts.append((a, b))
    return sorted(cuts)


def keep_ranges():
    k, t = [], FIRST
    for a, b in removed():
        if a > t: k.append((t, a))
        t = b
    k.append((t, LAST))
    return k


KEEP = keep_ranges()                        # source frame ranges [a, b)


def out_frames():
    """Source frame index for every output frame (the hold repeats the last kept frame)."""
    seq = [n for a, b in KEEP for n in range(a, b)]
    return seq + [KEEP[-1][1] - 1] * HOLD


def src_to_out(t):
    """Source time (s) -> output time (s); times inside a removed span map to the cut point."""
    acc = 0.0
    for a, b in KEEP:
        a, b = a / FPS, b / FPS
        if t < a: return acc
        if t <= b: return acc + t - a
        acc += b - a
    return acc


if __name__ == "__main__":
    seq = out_frames()
    video_s = sum(b - a for a, b in KEEP) / FPS
    total = len(seq) / FPS
    keep_s = [[round(a / FPS, 6), round(b / FPS, 6)] for a, b in KEEP]
    data = {"fps": FPS, "keep_frames": KEEP, "keep": keep_s, "removed_frames": removed(), "hold_frames": HOLD,
            "video_duration": round(video_s, 6), "duration": round(total, 6), "frames": len(seq)}
    (HERE.parent / "edl.json").write_text(json.dumps(data, indent=1))
    (HERE.parent / "edl.js").write_text(
        "// generated by tools/edl.py\nwindow.KEEP = " + json.dumps(keep_s) + ";\nwindow.EDL_DURATION = " + str(round(total, 6)) +
        ";\nwindow.T = (t) => { let acc = 0; for (const [a, b] of window.KEEP) { if (t < a) return acc; if (t <= b) return acc + t - a; acc += b - a; } return acc; };\n")
    print("removed", removed())
    print("KEEP", KEEP)
    print(len(seq), "frames,", round(total, 3), "s (", round(video_s, 3), "s of footage +", HOLD, "held )")
