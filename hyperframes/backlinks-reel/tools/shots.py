#!/usr/bin/env python3
"""Screen-only framing of the inserted laptop clip: for every shot, a window on the laptop screen (in the shot's
reference-frame coordinates, see tools/track.py) that leaves out the girl's hand, the pen, the keyboard, the room
and the clip's own burned-in captions. The window follows the tracked camera (alpha 1 = held steady, 0 = fixed in
the frame, keeps the camera move). Where the pen is over the screen for the whole shot, a pen-free frame is held.

    python3 tools/shots.py check      # window inside the frame and above the burned-in caption, every frame
    python3 tools/shots.py sheet      # contact sheets of the framed card, renders/sheet_<shot>.png
"""
import json, subprocess, sys
from pathlib import Path
import numpy as np, cv2

HERE = Path(__file__).resolve().parent
SRC = HERE / "../../../raw/backlinks_claude.mp4"
X0, Y0, W, H = 180, 320, 720, 1280
F0, F1 = 121, 1085
CW, CH = 984, 820                      # card size on the 1080x1920 canvas
TRACK = {int(k): np.array(v) for k, v in json.loads((HERE / "track.json").read_text()).items()}

# burned-in caption tops (clip coords) per caption segment, from the clip's static white text
CAPTION_TOP = [(121, 730), (138, 735), (165, 771), (244, 760), (302, 835), (342, 832), (414, 859), (451, 862),
               (500, 862), (551, 809), (608, 862), (675, 673), (736, 769), (798, 746), (885, 824), (993, 826)]

# name: first, last, ref, window (x0, y0, x1, y1) in ref coords, alpha x, alpha y, hold (frames -> source frame)
SHOTS = {
    "A": (121, 137, 125, (6, 45, 714, 635), 1, 1, {n: 128 for n in range(129, 138)}),   # pen from frame 129: hold 128
    "B": (138, 164, 150, (165, 241, 716, 700), 1, 1, {}),
    "C": (165, 201, 180, (10, 175, 710, 758), 1, 1, {}),
    "D": (202, 243, 220, (14, 274, 580, 746), 1, 1, {}),
    "E": (244, 301, 250, (120, 315, 640, 748), 0.6, 1, {}),                               # keeps most of the pan
    "F": (302, 341, 320, (12, 366, 556, 819), 1, 1, {}),                                  # below the pen
    "G": (342, 413, 370, (8, 230, 671, 783), 1, 1, {}),
    "H": (414, 450, 449, (40, 378, 600, 845), 1, 1, {n: 450 for n in range(414, 450)}),  # pen on screen until 449
    "I": (451, 499, 470, (28, 268, 713, 839), 1, 1, {}),
    "J": (500, 550, 520, (22, 280, 698, 843), 1, 1, {}),
    "K": (551, 674, 600, (60, 311, 610, 769), 1, 1, {}),
    "L": (675, 735, 700, (130, 240, 630, 657), 1, 1, {}),
    "M": (736, 884, 800, (65, 173, 705, 707), 1, 1, {}),
    "N": (885, 992, 940, (26, 250, 694, 807), 1, 1, {}),
    "O": (993, 1085, 1040, (16, 185, 699, 754), 1, 1, {}),
}

# The pen tip dips into the top-right corner of shot F's window for a few frames: that corner (plain page
# background) is taken from the nearest clean frame, aligned through the tracking. frame -> clean frame
PATCH = {312: 311, 313: 311, 314: 311, 315: 317, 316: 317, 325: 324, 326: 324, 327: 324, 328: 330, 329: 330}
PATCH_MASK = (790, 830, 85, 115)        # card px: fade in over x 790..830, fade out over y 85..115 (top-right corner)

# slow push-in per shot: zoom from 1 to z over the shot, about (fx, fy) of the window (0..1)
PUSH = {"A": (1.05, .5, .8), "B": (1.04, .2, .85), "C": (1.04, .2, .45), "D": (1.06, .35, .6), "E": (1.03, .5, .5),
        "F": (1.04, .5, .5), "G": (1.04, .3, .6), "H": (1.08, .3, .3), "I": (1.05, .7, .75), "J": (1.05, .4, .5),
        "K": (1.06, .4, .5), "L": (1.04, .5, .5), "M": (1.10, .45, .65), "N": (1.03, .5, .5), "O": (1.06, .4, .6)}


def shot_of(n):
    for name, s in SHOTS.items():
        if s[0] <= n <= s[1]: return name
    return None


def caption_top(n):
    top = 9999
    for f, t in CAPTION_TOP:
        if n >= f: top = t
    return top


def source_frame(n):
    s = SHOTS[shot_of(n)]
    return s[6].get(n, n)


def ref_to_frame(n, k):
    """2x3: ref coords of shot(n) -> coords in source frame k, with the shot's follow alpha."""
    s = SHOTS[shot_of(n)]
    A = TRACK[k]
    ax, ay = s[4], s[5]
    return np.array([[1 + ax * (A[0, 0] - 1), ax * A[0, 1], ax * A[0, 2]],
                     [ay * A[1, 0], 1 + ay * (A[1, 1] - 1), ay * A[1, 2]]])


def push(n):
    """Zoom of the slow push-in at output frame n and its focus (fx, fy) in the window."""
    name = shot_of(n)
    a, b = SHOTS[name][0], SHOTS[name][1]
    z, fx, fy = PUSH[name]
    return 1 + (z - 1) * (n - a) / max(1, b - a + 1), fx, fy


def card_matrix(n, zoom=None, src=None):
    """2x3 for cv2.warpAffine(..., WARP_INVERSE_MAP): card pixel (u, v) -> clip pixel of the source frame
    (or of frame src, e.g. a clean frame lent to cover the pen, see PATCH)."""
    s = SHOTS[shot_of(n)]
    x0, y0, x1, y1 = s[3]
    z, fx, fy = push(n)
    if zoom is not None: z = zoom
    px, py = x0 + fx * (x1 - x0), y0 + fy * (y1 - y0)          # focus point stays put while zooming
    x0, x1 = px + (x0 - px) / z, px + (x1 - px) / z
    y0, y1 = py + (y0 - py) / z, py + (y1 - py) / z
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    sw, sh = (x1 - x0), (y1 - y0)
    sx, sy = sw / CW, sh / CH
    S = np.array([[sx, 0, cx - sw / 2 + 0.5 * sx - 0.5], [0, sy, cy - sh / 2 + 0.5 * sy - 0.5], [0, 0, 1]])
    R = np.vstack([ref_to_frame(n, source_frame(n) if src is None else src), [0, 0, 1]])
    return (R @ S)[:2]


def corners(n):
    M = card_matrix(n)
    c = np.array([[0, 0, 1], [CW, 0, 1], [CW, CH, 1], [0, CH, 1]], float)
    return (M @ c.T).T


def check():
    bad = 0
    for n in range(F0, F1 + 1):
        p = corners(n)
        xs, ys = p[:, 0], p[:, 1]
        why = []
        if xs.min() < 0: why.append(f"left {xs.min():.0f}")
        if xs.max() > W: why.append(f"right {xs.max():.0f}")
        if ys.min() < 0: why.append(f"top {ys.min():.0f}")
        if ys.max() > caption_top(n) - 10: why.append(f"bottom {ys.max():.0f} > caption {caption_top(n)}")
        if why:
            bad += 1
            print(n, shot_of(n), source_frame(n), "; ".join(why))
    print("frames with problems:", bad)


def frames(which):
    """Decode only the needed clip frames (BGR, 720x1280)."""
    which = sorted(set(which))
    sel = "+".join(f"eq(n,{k})" for k in which)
    cmd = ["ffmpeg", "-v", "error", "-i", str(SRC), "-vf", f"select='{sel}',crop={W}:{H}:{X0}:{Y0}",
           "-vsync", "0", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"]
    raw = subprocess.run(cmd, check=True, capture_output=True).stdout
    arr = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)
    return dict(zip(which, arr))


def sheet(names=None, step=2):
    out = HERE / "../renders"
    out.mkdir(exist_ok=True)
    for name, s in SHOTS.items():
        if names and name not in names: continue
        ns = list(range(s[0], s[1] + 1, step))
        fr = frames([source_frame(n) for n in ns])
        tiles = []
        for n in ns:
            img = cv2.warpAffine(fr[source_frame(n)], card_matrix(n), (CW, CH),
                                 flags=cv2.INTER_LANCZOS4 | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_CONSTANT,
                                 borderValue=(255, 0, 255))
            t = cv2.resize(img, (CW // 3, CH // 3), interpolation=cv2.INTER_AREA)
            cv2.putText(t, str(n), (6, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
            tiles.append(t)
        cols = 6
        while len(tiles) % cols: tiles.append(np.zeros_like(tiles[0]))
        rows = [np.hstack(tiles[i:i + cols]) for i in range(0, len(tiles), cols)]
        cv2.imwrite(str(out / f"sheet_{name}.png"), np.vstack(rows))
        print("sheet", name, len(ns))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "check"
    if cmd == "check": check()
    elif cmd == "sheet": sheet(sys.argv[2].split(",") if len(sys.argv) > 2 else None,
                               int(sys.argv[3]) if len(sys.argv) > 3 else 2)
