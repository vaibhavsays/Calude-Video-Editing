#!/usr/bin/env python3
"""Base picture for the "For content writing" reel, worked directly on the decoded YUV planes (colours exactly as shot).

  * per tools/edl.py: the whole take, nothing cut; last frame held for the end card
  * light cleanup on decode: weak deblock + mild hqdn3d (no colour change)
  * "ring light": luma-only lift (same LUT as ffmpeg eq=gamma=1.16:brightness=0.012) inside the usual soft oval
    (../onpage-reel/tools/ring.png, peak 0.8), following his face (tools/faces.json, Haar track, smoothed)
  * camera: zoom-out reveal on frame 0, slow push-ins per cheat-sheet card, a small kick on every card change;
    one Lanczos resample per frame straight from the source pixels, chroma resampled on its own (left-sited) grid
  * end card: the held last frame keeps pushing in and softly blurs behind the CTA

    python3 tools/render_base.py            -> renders/base.mkv (FFV1, lossless, untagged like the source)
"""
import json, subprocess, sys
from pathlib import Path
import numpy as np, cv2

sys.path.insert(0, str(Path(__file__).resolve().parent))
import edl

HERE = Path(__file__).resolve().parent
SRC = HERE / "../../../raw/content_writing.mp4"
OUT = HERE / "../renders/base.mkv"
W, H, FPS = 1080, 1920, 30
PRE = "deblock=filter=weak:block=8,hqdn3d=1.0:0.8:2:2"

# ring light: luma LUT exactly as ffmpeg eq=gamma=1.16:brightness=0.012, blended by the oval mask
_v = np.arange(256) / 255.0 + 0.012
RING_LUT = np.where(_v <= 0, 0, np.minimum(255, np.floor(256.0 * np.power(np.maximum(_v, 0), 1 / 1.16)))).astype(np.float32)
RING = cv2.imread(str(HERE / "../../onpage-reel/tools/ring.png"), cv2.IMREAD_GRAYSCALE).astype(np.float32) / 255.0
RING_C = (477.0, 622.0)          # peak of ring.png (mask 0.8)
RING_UP = 12                     # oval peak a little above the Haar box centre (eyes / nose)
RING_W = 391.0                   # Haar face width ring.png was drawn for (scale = w / RING_W)


def face_track(n_frames):
    f = json.loads((HERE / "faces.json").read_text())
    ks = np.array(sorted(int(k) for k in f))
    v = np.array([f[str(k)] for k in ks], dtype=float)
    # drop the few false boxes (face + hair, ~700 px wide, in the first 7 s): width >20% off the local median
    med = np.array([np.median(v[max(0, i - 5):i + 6, 2]) for i in range(len(ks))])
    ok = np.abs(v[:, 2] / med - 1) <= 0.2
    ks, v = ks[ok], v[ok]
    allf = np.arange(n_frames)
    cols = [np.interp(allf, ks, v[:, i]) for i in range(3)]
    g = cv2.getGaussianKernel(25, 4.0).ravel()
    sm = [np.convolve(np.pad(c, 12, mode="edge"), g, mode="valid") for c in cols]
    return np.stack(sm, 1)        # per source frame: cx, cy, w


def ring_mask(cx, cy, w):
    s = w / RING_W
    x, y = cx, cy - RING_UP
    M = np.array([[1 / s, 0, RING_C[0] - x / s], [0, 1 / s, RING_C[1] - y / s]])   # canvas -> ring.png
    return cv2.warpAffine(RING, M, (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP,
                          borderMode=cv2.BORDER_CONSTANT, borderValue=0)


# ---- camera (output clock) -----------------------------------------------------------------------------------
ORIGIN = (420.0, 722.0)           # zoom about the face (mean Haar centre; he sits left of centre)
CARDS = [2.84, 5.56, 8.44, 11.40, 15.08, 18.92]    # cheat-sheet card changes (tools/items.json "switch")
END_T = edl.src_to_out(edl.KEEP[-1][1] / FPS)      # 22.167: end card starts (held frame)
# (from, to, zoom from, zoom to, ease): reveal, then alternate slow push-in / ease-out per card
_b = [0.5] + CARDS + [END_T]
SPANS = [(0.0, 0.5, 1.08, 1.0, "out")] + \
        [(_b[i], _b[i + 1], (1.0, 1.03)[i % 2], (1.03, 1.0)[i % 2], "io") for i in range(len(_b) - 1)] + \
        [(END_T, END_T + 1.4, 1.03, 1.065, "out")]
# kicks: a small punch on every card change, a bigger one into the end card; (time, strength)
KICKS = [(t, .025) for t in CARDS] + [(END_T, .035)]


def ease(c, kind):
    if kind == "out": return 1 - (1 - c) ** 3
    return c * c * (3 - 2 * c)


def zoom_at(t):
    z = SPANS[-1][3]
    for a, b, z0, z1, k in SPANS:
        if a <= t < b:
            z = z0 + (z1 - z0) * ease((t - a) / (b - a), k)
            break
    kick = 0.0
    for t0, s in KICKS:
        if t >= t0: kick = s * np.exp(-(t - t0) / 0.14) if t - t0 < 1.0 else 0.0
    return z * (1 + kick)


def warp(plane, M, size):
    return cv2.warpAffine(plane, M, size, flags=cv2.INTER_LANCZOS4 | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REFLECT)


def main():
    seq = edl.out_frames()
    need = sorted(set(seq))
    track = face_track(edl.KEEP[-1][1])
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(SRC), "-vf", PRE, "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"],
                           stdout=subprocess.PIPE)
    OUT.parent.mkdir(exist_ok=True)
    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", f"{W}x{H}", "-r", str(FPS),
                            "-i", "-", "-c:v", "ffv1", "-level", "3", "-g", "1", "-slices", "16", str(OUT)], stdin=subprocess.PIPE)
    fsz = W * H * 3 // 2
    cache, n_read = {}, 0
    ox, oy = ORIGIN
    for k, n in enumerate(seq):
        while n not in cache:                       # decode forward until source frame n is in hand
            buf = dec.stdout.read(fsz)
            if len(buf) < fsz: raise SystemExit(f"source ended at frame {n_read}")
            if n_read in need:
                y = np.frombuffer(buf, np.uint8, W * H).reshape(H, W).astype(np.float32)
                u = np.frombuffer(buf, np.uint8, W * H // 4, W * H).reshape(H // 2, W // 2).astype(np.float32)
                v = np.frombuffer(buf, np.uint8, W * H // 4, W * H * 5 // 4).reshape(H // 2, W // 2).astype(np.float32)
                cx, cy, fw = track[n_read]
                m = ring_mask(cx, cy, fw)
                y = y + (RING_LUT[y.astype(np.uint8)] - y) * m       # luma only; chroma untouched
                cache = {k2: v2 for k2, v2 in cache.items() if k2 >= n_read - 1}
                cache[n_read] = (y, u, v)
            n_read += 1
        y, u, v = cache[n]
        t = k / FPS
        z = zoom_at(t)
        if abs(z - 1) > 1e-4:
            M = np.array([[1 / z, 0, ox - ox / z], [0, 1 / z, oy - oy / z]])
            Mc = np.array([[1 / z, 0, (ox - ox / z) / 2], [0, 1 / z, (0.5 / z - oy / z + oy - 0.5) / 2]])
            y, u, v = warp(y, M, (W, H)), warp(u, Mc, (W // 2, H // 2)), warp(v, Mc, (W // 2, H // 2))
        if t >= END_T - 1e-6:                      # end card: soft blur ramps in behind the CTA
            s = min(1.0, (t - END_T) / 0.35) * 7.0
            if s > 0.2:
                y = cv2.GaussianBlur(y, (0, 0), s)
                u = cv2.GaussianBlur(u, (0, 0), s / 2)
                v = cv2.GaussianBlur(v, (0, 0), s / 2)
        out = np.concatenate([np.clip(np.rint(p), 0, 255).astype(np.uint8).ravel() for p in (y, u, v)])
        enc.stdin.write(out.tobytes())
    enc.stdin.close(); enc.wait(); dec.kill()
    print("Wrote", OUT.resolve(), len(seq), "frames")


if __name__ == "__main__":
    main()
