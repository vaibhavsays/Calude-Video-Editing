#!/usr/bin/env python3
"""Track the camera in every shot of the inserted laptop-screen clip (the 720x1280 clip at x 180, y 320 of the
source, frames 121-1085), so each shot can be cropped to the screen only and held steady.

For every shot: ECC (OpenCV) at half size, chained frame to frame from a reference frame, on a region of the
screen that has texture and no pen or burned-in caption (ROI given in reference-frame coordinates, carried to
each frame by the previous estimate). Output: tools/track.json  {frame: 2x3 affine, ref coords -> frame coords}.

    python3 tools/track.py
"""
import json, subprocess, sys
from pathlib import Path
import numpy as np, cv2

HERE = Path(__file__).resolve().parent
SRC = HERE / "../../../raw/backlinks_claude.mp4"
X0, Y0, W, H = 180, 320, 720, 1280      # where the clip sits in the 1080x1920 source
F0, F1 = 121, 1085                       # clip frames (inclusive)

# shot: (first, last, reference frame, ROI rects in reference coords, motion)
SHOTS = {
    "A": (121, 137, 125, [(0, 0, 720, 230), (300, 520, 720, 630)], "T"),
    "B": (138, 164, 150, [(150, 180, 720, 700)], "A"),
    "C": (165, 201, 180, [(0, 0, 720, 480)], "A"),
    "D": (202, 243, 220, [(0, 180, 600, 740)], "A"),
    "E": (244, 301, 250, [(110, 320, 720, 740)], "A"),
    "F": (302, 341, 320, [(0, 340, 460, 800)], "A"),
    "G": (342, 413, 370, [(0, 0, 720, 800)], "A"),
    "H": (414, 450, 449, [(0, 150, 330, 830)], "A"),
    "I": (451, 499, 470, [(0, 0, 720, 830)], "A"),
    "J": (500, 550, 520, [(0, 100, 720, 830)], "A"),
    "K": (551, 674, 600, [(0, 100, 720, 780)], "A"),
    "L": (675, 735, 700, [(0, 150, 720, 650)], "A"),
    "M": (736, 884, 800, [(0, 0, 720, 730)], "A"),
    "N": (885, 992, 940, [(0, 140, 720, 280)], "T"),
    "O": (993, 1085, 1040, [(0, 100, 720, 280)], "T"),
}


def load_frames():
    """Gray clip frames F0..F1 at half size (360x640) as float32."""
    cmd = ["ffmpeg", "-v", "error", "-i", str(SRC), "-vf",
           f"select='between(n,{F0},{F1})',crop={W}:{H}:{X0}:{Y0},scale={W // 2}:{H // 2}:flags=area",
           "-vsync", "0", "-f", "rawvideo", "-pix_fmt", "gray", "-"]
    raw = subprocess.run(cmd, check=True, capture_output=True).stdout
    n = len(raw) // (W // 2 * H // 2)
    fr = np.frombuffer(raw, np.uint8).reshape(n, H // 2, W // 2).astype(np.float32)
    assert n == F1 - F0 + 1, n
    return {F0 + i: fr[i] for i in range(n)}


def roi_mask(rects, M, shape):
    """Rects (ref coords, full size) carried by M (ref->frame, half size) into a frame mask."""
    m = np.zeros(shape, np.uint8)
    for x0, y0, x1, y1 in rects:
        pts = np.array([[x0, y0], [x1, y0], [x1, y1], [x0, y1]], np.float32) / 2
        p = (M[:, :2] @ pts.T).T + M[:, 2]
        cv2.fillConvexPoly(m, p.astype(np.int32), 255)
    return m


def main():
    fr = load_frames()
    crit = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 200, 1e-5)
    out = {}
    for name, (a, b, ref, rects, mot) in SHOTS.items():
        tmpl = cv2.GaussianBlur(fr[ref], (0, 0), 1.0)
        mt = cv2.MOTION_TRANSLATION if mot == "T" else cv2.MOTION_AFFINE
        est = {ref: np.eye(2, 3, dtype=np.float32)}
        cc_min = 1.0
        for order in (range(ref + 1, b + 1), range(ref - 1, a - 1, -1)):
            M = np.eye(2, 3, dtype=np.float32)
            for k in order:
                img = cv2.GaussianBlur(fr[k], (0, 0), 1.0)
                mask = roi_mask(rects, M, img.shape)
                try:
                    cc, M2 = cv2.findTransformECC(tmpl, img, M.copy(), mt, crit, mask, 5)
                    M = M2
                    cc_min = min(cc_min, cc)
                except cv2.error as e:
                    print(f"  {name} frame {k}: ECC failed, keeping previous", file=sys.stderr)
                est[k] = M.copy()
        for k, M in est.items():
            Mf = M.astype(np.float64).copy()
            Mf[:, 2] *= 2                      # half size -> full size (linear part unchanged)
            out[k] = Mf.round(5).tolist()
        tx = [est[k][0, 2] * 2 for k in range(a, b + 1)]
        ty = [est[k][1, 2] * 2 for k in range(a, b + 1)]
        sc = [float(np.sqrt(abs(np.linalg.det(est[k][:, :2])))) for k in range(a, b + 1)]
        print(f"{name} {a}-{b}: tx {min(tx):.0f}..{max(tx):.0f}  ty {min(ty):.0f}..{max(ty):.0f}  "
              f"scale {min(sc):.3f}..{max(sc):.3f}  min cc {cc_min:.3f}")
    (HERE / "track.json").write_text(json.dumps({str(k): out[k] for k in sorted(out)}))


if __name__ == "__main__":
    main()
