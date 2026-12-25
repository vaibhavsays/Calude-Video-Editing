#!/usr/bin/env python3
"""Base picture for Day 19 (query fan-out), worked directly on the decoded YUV planes (colours exactly as shot).

  * cut per tools/edl.py (one long pause and the pauses at his own cuts shortened, a repeat, a filler and a false start
    removed; the last frame held for the end card)
  * light cleanup on decode: weak deblock + mild hqdn3d (no colour change)
  * "ring light": luma-only lift (same LUT as ffmpeg eq=gamma=1.16:brightness=0.012) inside the usual soft oval
    (../onpage-reel/tools/ring.png, peak 0.8), following his face (tools/faces.json, Haar track, smoothed within each
    kept piece, and split at his own cuts in the source, so a cut never drags the light across the frame)
  * camera: zoom-out reveal on frame 0; at every cut (ours and his) and every new graphic the framing steps between two levels
    (1.0 / 1.05, so a jump cut reads as a deliberate punch-in) with a small kick, then drifts in slowly; zoom about
    his face, one Lanczos resample per frame straight from the source pixels, chroma on its own (left-sited) grid
  * end card: the held last frame keeps pushing in and softly blurs behind the CTA

    python3 tools/render_base.py            -> renders/base.mkv (FFV1, lossless, untagged like the source)
"""
import json, subprocess, sys
from pathlib import Path
import numpy as np, cv2

sys.path.insert(0, str(Path(__file__).resolve().parent))
import edl

HERE = Path(__file__).resolve().parent
SRC = HERE / "../../../raw/query_fanout_day19.mp4"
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


def pieces():
    """Kept pieces, split again at his own hard cuts in the source: the face jumps there, so nothing is smoothed across."""
    out = []
    for a, b in edl.KEEP:
        cuts = [c for c in edl.SRC_CUTS if a < c < b]
        for x, y in zip([a] + cuts, cuts + [b]): out.append((x, y))
    return out


def face_track():
    """Per source frame: cx, cy, w, per piece. His hands often come up to his face here, and the Haar box then grows up to
    1.5x and jumps upward for a second or more, so each piece keeps one face width (its median; he sits at a fixed
    distance), drops boxes more than 15% off it, and follows the centre with a 1.5 s rolling median before smoothing."""
    f = json.loads((HERE / "faces.json").read_text())
    ks = np.array(sorted(int(k) for k in f))
    v = np.array([f[str(k)] for k in ks], dtype=float)
    track = np.zeros((edl.N_SRC, 3))
    g = cv2.getGaussianKernel(25, 4.0).ravel()
    rmed = lambda x, r: np.array([np.median(x[max(0, i - r):i + r + 1]) for i in range(len(x))])
    for a, b in pieces():
        sel = (ks >= a) & (ks < b)
        kk, vv = (ks[sel], v[sel]) if sel.sum() >= 2 else (ks, v)
        wm = np.median(vv[:, 2])
        ok = np.abs(vv[:, 2] / wm - 1) <= 0.15
        if ok.sum() >= 2: kk, vv = kk[ok], vv[ok]
        fr = np.arange(a, b)
        cols = [np.interp(fr, kk, rmed(vv[:, i], 7)) for i in range(2)]
        cx, cy = [np.convolve(np.pad(c, 12, mode="edge"), g, mode="valid") for c in cols]
        track[a:b] = np.stack([cx, cy, np.full(b - a, wm)], 1)
    return track


def ring_mask(cx, cy, w):
    s = w / RING_W
    x, y = cx, cy - RING_UP
    M = np.array([[1 / s, 0, RING_C[0] - x / s], [0, 1 / s, RING_C[1] - y / s]])   # canvas -> ring.png
    return cv2.warpAffine(RING, M, (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP,
                          borderMode=cv2.BORDER_CONSTANT, borderValue=0)


# ---- camera (output clock) -----------------------------------------------------------------------------------
CUTS = [edl.src_to_out(a / FPS) for a, _ in edl.KEEP[1:]]                         # our cuts
SECTIONS = [edl.src_to_out(t) for t in (11.01, 21.28, 29.38, 38.49, 59.12, 67.82, 78.82, 81.62)]   # new graphics
END_T = edl.src_to_out(edl.KEEP[-1][1] / FPS)                                     # end card starts (held frame)
BEATS = sorted(set(round(t, 3) for t in CUTS + SECTIONS))
LEVELS = (1.0, 1.05)
DRIFT = 0.02                     # slow push-in between beats


def ease(c, kind):
    if kind == "out": return 1 - (1 - c) ** 3
    return c * c * (3 - 2 * c)


def zoom_at(t):
    if t < 0.5:                                        # reveal
        return 1.08 + (1.0 - 1.08) * ease(t / 0.5, "out")
    bs = [0.5] + [b for b in BEATS if b < END_T] + [END_T]
    k = max(i for i, b in enumerate(bs) if b <= t + 1e-9) if t < END_T else len(bs) - 2
    a, b = bs[k], bs[k + 1]
    base = LEVELS[k % 2]
    if t >= END_T:                                     # end card: keep pushing in
        z_end = base * (1 + DRIFT)
        z = z_end * (1 + 0.035 * ease(min(1.0, (t - END_T) / 1.5), "out"))
    else:
        z = base * (1 + DRIFT * ease((t - a) / (b - a), "io"))
    kick = 0.0
    for t0 in BEATS + [END_T]:
        if 0 <= t - t0 < 1.0: kick = 0.02 * np.exp(-(t - t0) / 0.14)
    return z * (1 + kick)


def warp(plane, M, size):
    return cv2.warpAffine(plane, M, size, flags=cv2.INTER_LANCZOS4 | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REFLECT)


def main():
    seq = edl.out_frames()
    need = sorted(set(seq))
    track = face_track()
    # zoom origin: the face, held steady per piece (its mean position), so the push-ins never wobble
    origin = {}
    for a, b in pieces():
        cx, cy = track[a:b, 0].mean(), track[a:b, 1].mean()
        for n in range(a, b): origin[n] = (cx, cy)
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(SRC), "-vf", PRE, "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"],
                           stdout=subprocess.PIPE)
    OUT.parent.mkdir(exist_ok=True)
    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", f"{W}x{H}", "-r", str(FPS),
                            "-i", "-", "-c:v", "ffv1", "-level", "3", "-g", "1", "-slices", "16", str(OUT)], stdin=subprocess.PIPE)
    fsz = W * H * 3 // 2
    cache, n_read = {}, 0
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
        ox, oy = origin[n]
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
