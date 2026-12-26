#!/usr/bin/env python3
"""Stills for the overlay, cut from the straightened page (same mapping as render_base.py):

  assets/shot_results.png   the tool's results ("35 queries for 'ai seo agency'", the tier tiles, the first rows),
                            source frame 1880 (62.7 s, no hand in front of the screen), for the hook card
YUV -> RGB with the BT.709 matrix (limited range), which is how the composite reads the overlay back.
"""
import subprocess, sys
from pathlib import Path
import numpy as np, cv2

sys.path.insert(0, str(Path(__file__).resolve().parent))
import render_base as rb

HERE = Path(__file__).resolve().parent


def page_rgb(n, box, scale=1.0):
    x0, y0, x1, y1 = box
    w, h = int(round((x1 - x0) * scale)), int(round((y1 - y0) * scale))
    planes = dict(rb.decode([n], np.zeros((rb.edl.N_SRC + 1, 3))))[n]
    Cinv = np.array([[1 / scale, 0, x0], [0, 1 / scale, y0], [0, 0, 1]])        # still pixel -> page
    M = rb.HS[n - rb.TRK0] @ rb.RINV @ Cinv
    Mc = rb.C_DN @ M @ rb.C_UP
    y = rb.warp_persp(planes[0], M, (w, h))
    u = cv2.resize(rb.warp_persp(planes[1], Mc, ((w + 1) // 2, (h + 1) // 2)), (w, h), interpolation=cv2.INTER_CUBIC)
    v = cv2.resize(rb.warp_persp(planes[2], Mc, ((w + 1) // 2, (h + 1) // 2)), (w, h), interpolation=cv2.INTER_CUBIC)
    Y, U, V = 1.164383 * (y - 16), u - 128, v - 128
    rgb = np.stack([Y + 1.792741 * V, Y - 0.213249 * U - 0.532909 * V, Y + 2.112402 * U], -1)
    return np.clip(np.rint(rgb), 0, 255).astype(np.uint8)


if __name__ == "__main__":
    img = page_rgb(1880, (160, 735, 1122, 1138))
    cv2.imwrite(str(HERE / "../assets/shot_results.png"), img[:, :, ::-1])
    print("Wrote assets/shot_results.png", img.shape[1], "x", img.shape[0])
