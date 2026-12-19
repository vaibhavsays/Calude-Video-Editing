#!/usr/bin/env python3
"""Base picture for the Backlinks-in-Claude reel, worked directly on the decoded YUV planes:

  frames 0-120   Vaibhav's intro as shot, with the usual "ring light" (luma-only lift, gamma 1.16 +0.012, the
                 same soft oval as tools/ring.png at mask 0.8) following his face as he leans back.
  frames 121-    the laptop clip as a "screen card": a dark branded background and a rounded card that shows only
                 the laptop screen (window per shot from tools/shots.py, steadied on the tracked camera), so the
                 girl's hand, the pen, the keyboard, the room and the clip's own burned-in captions are left out.
                 One Lanczos resample per frame, straight from the source pixels; colours untouched.

Light deblock + spatial denoise on decode (no temporal filter: it would smear across the clip's cuts and holds).
Synthetic colours (background) use BT.709 limited range: players show this untagged HD video as BT.709.

    python3 tools/render_base.py            -> renders/base.mkv (FFV1, lossless)
"""
import subprocess, sys
from pathlib import Path
import numpy as np, cv2

sys.path.insert(0, str(Path(__file__).resolve().parent))
import shots as S

HERE = Path(__file__).resolve().parent
OUTDIR = HERE / "../renders"
FW, FH = 1080, 1920
END = 1056                                    # output frames (35.2 s): the music has faded out by then
CX, CY = 48, 560                              # card position (top-left) on the canvas
CW, CH, RAD = S.CW, S.CH, 30
POP = 9                                       # card pop-in frames at the cut into the tutorial
PRE = "deblock=filter=weak:block=8,hqdn3d=1.0:0.8:0:0"

# ring light on the intro: luma LUT exactly as ffmpeg eq=gamma=1.16:brightness=0.012
_v = np.arange(256) / 255.0 + 0.012
RING_LUT = np.where(_v <= 0, 0, np.minimum(255, np.floor(256.0 * np.power(np.maximum(_v, 0), 1 / 1.16)))).astype(np.float32)
RING = cv2.imread(str(HERE / "../../onpage-reel/tools/ring.png"), cv2.IMREAD_GRAYSCALE).astype(np.float32) / 255.0
RING_C = (477.0, 622.0)                       # peak of ring.png (mask 0.8)
# skin centre (x, y) and oval scale per intro frame (from face detection, checked on frames 0/60/90/105/112/120)
FACE = [(0, 570, 700, 1.0), (60, 575, 700, 1.0), (75, 595, 690, 1.05), (80, 636, 670, 1.03), (85, 700, 655, 1.0),
        (90, 795, 645, .96), (95, 857, 633, .87), (100, 914, 636, .76), (105, 945, 645, .68), (112, 950, 675, .70),
        (120, 875, 690, .73)]


def face_at(n):
    for (a, xa, ya, sa), (b, xb, yb, sb) in zip(FACE, FACE[1:]):
        if a <= n <= b:
            t = (n - a) / (b - a)
            return xa + (xb - xa) * t, ya + (yb - ya) * t, sa + (sb - sa) * t
    return FACE[-1][1:]


def ring_mask(n):
    x, y, s = face_at(n)
    M = np.array([[1 / s, 0, RING_C[0] - x / s], [0, 1 / s, RING_C[1] - y / s]])   # canvas -> ring.png
    return cv2.warpAffine(RING, M, (FW, FH), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP,
                          borderMode=cv2.BORDER_CONSTANT, borderValue=0)


def rgb_to_yuv(rgb):
    """BT.709 limited range, float arrays 0..255 in, float Y/U/V out."""
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    yl = .2126 * r + .7152 * g + .0722 * b
    return 16 + yl * 219 / 255, 128 + (b - yl) / 1.8556 * 224 / 255, 128 + (r - yl) / 1.5748 * 224 / 255


def rounded_alpha(w, h, rad, x0, y0, fw=FW, fh=FH, feather=1.0):
    """Anti-aliased rounded-rect alpha on an fw x fh canvas, rect at (x0, y0) size w x h; also the signed distance."""
    ys, xs = np.mgrid[0:fh, 0:fw].astype(np.float32)
    cx, cy = x0 + w / 2, y0 + h / 2
    qx = np.abs(xs + 0.5 - cx) - (w / 2 - rad)
    qy = np.abs(ys + 0.5 - cy) - (h / 2 - rad)
    d = np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qy, 0) ** 2) + np.minimum(np.maximum(qx, qy), 0) - rad
    return np.clip(0.5 - d / feather, 0, 1), d


def background():
    """Dark brand background (RGB float): soft yellow + Claude-orange glows, faint dot grid, vignette."""
    ys, xs = np.mgrid[0:FH, 0:FW].astype(np.float32)
    top, bot = np.array([26, 22, 36], np.float32), np.array([11, 10, 16], np.float32)
    t = (ys / FH)[..., None]
    img = top * (1 - t) + bot * t
    for (gx, gy, rad, col, a) in [(120, 300, 620, (255, 212, 38), .16), (990, 1600, 760, (217, 119, 87), .20),
                                  (900, 420, 420, (255, 140, 60), .06)]:
        g = np.exp(-((xs - gx) ** 2 + (ys - gy) ** 2) / (2 * (rad / 2.2) ** 2))[..., None] * a
        img = img * (1 - g) + np.array(col, np.float32) * g
    dd = np.sqrt(((xs % 40) - 20) ** 2 + ((ys % 40) - 20) ** 2)
    dots = np.clip(1.6 - dd, 0, 1)[..., None] * .07
    img = img * (1 - dots) + 255 * dots
    vig = 1 - .28 * np.clip(((xs - FW / 2) / (FW * .75)) ** 2 + ((ys - FH / 2) / (FH * .72)) ** 2, 0, 1)
    return img * vig[..., None]


def geometry(k):
    """Card rect (x0, y0, w, h) and opacity at tutorial frame k (pop-in with a slight overshoot)."""
    if k >= POP:
        return CX, CY, CW, CH, 1.0
    x = (k + 1) / POP - 1
    p = 1 + x * x * (2.4 * x + 1.4)                           # ease-out-back
    sc = .86 + .14 * p
    w, h = CW * sc, CH * sc
    return CX + (CW - w) / 2, CY + (CH - h) / 2, w, h, min(1.0, (k + 1) / 4)


def planes_for(bg, x0, y0, w, h, al, dither):
    """Background with the card's drop shadow, as float Y/U/V planes."""
    a, _ = rounded_alpha(w, h, RAD * w / CW, x0, y0 + 26 * w / CW)
    sh = cv2.GaussianBlur(a, (0, 0), 36) * .62 * al
    y, u, v = rgb_to_yuv(bg * (1 - sh)[..., None])
    u = cv2.resize(u, (FW // 2, FH // 2), interpolation=cv2.INTER_AREA)
    v = cv2.resize(v, (FW // 2, FH // 2), interpolation=cv2.INTER_AREA)
    return y + dither, u, v


def main():
    OUTDIR.mkdir(exist_ok=True)
    bg = background()
    rng = np.random.default_rng(7)
    dither = (rng.random((FH, FW), np.float32) - rng.random((FH, FW), np.float32)) * .7   # static, against banding
    static_planes = planes_for(bg, CX, CY, CW, CH, 1.0, dither)
    static_alpha = rounded_alpha(CW, CH, RAD, CX, CY)

    # held (pen-free) frames that some shots show for their whole length, decoded up front (one is in the future)
    held = sorted({S.source_frame(n) for n in range(S.F0, END) if S.source_frame(n) != n} | set(S.PATCH.values()))
    fsz = FW * FH * 3 // 2
    sel = "+".join(f"eq(n,{k})" for k in held)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(S.SRC), "-vf", f"select='{sel}',{PRE}", "-vsync", "0",
                          "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"], check=True, capture_output=True).stdout
    assert len(raw) == fsz * len(held), (len(raw), held)
    HELD = {k: raw[i * fsz:(i + 1) * fsz] for i, k in enumerate(held)}
    print("held frames", held)

    def split(buf):
        fr = np.frombuffer(buf, np.uint8)
        return (fr[:FW * FH].reshape(FH, FW), fr[FW * FH:FW * FH * 5 // 4].reshape(FH // 2, FW // 2),
                fr[FW * FH * 5 // 4:].reshape(FH // 2, FW // 2))

    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(S.SRC), "-vf", PRE, "-frames:v", str(END),
                            "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", f"{FW}x{FH}",
                            "-r", "30", "-i", "-", "-c:v", "ffv1", "-level", "3", "-pix_fmt", "yuv420p",
                            str(OUTDIR / "base.mkv")], stdin=subprocess.PIPE)
    # chroma pixel -> luma pixel, H.264 "left" siting (co-sited horizontally, centred vertically)
    D = np.array([[2, 0, 0], [0, 2, .5], [0, 0, 1.]])
    Di = np.linalg.inv(D)
    q = lambda p: np.clip(p + .5, 0, 255).astype(np.uint8).tobytes()
    for n in range(END):
        buf = dec.stdout.read(fsz)
        assert len(buf) == fsz, n
        if n < S.F0:                                                        # intro: ring light, luma only
            Y, U, V = split(buf)
            Yf = Y.astype(np.float32)
            enc.stdin.write(q(Yf + (RING_LUT[Y] - Yf) * ring_mask(n)) + U.tobytes() + V.tobytes())
            continue
        src = S.source_frame(n)
        Ys, Us, Vs = split(HELD[src] if src != n else buf)
        cy_ = Ys[S.Y0:S.Y0 + S.H, S.X0:S.X0 + S.W]
        cu_ = Us[S.Y0 // 2:(S.Y0 + S.H) // 2, S.X0 // 2:(S.X0 + S.W) // 2]
        cv_ = Vs[S.Y0 // 2:(S.Y0 + S.H) // 2, S.X0 // 2:(S.X0 + S.W) // 2]
        k = n - S.F0
        x0, y0, w, h, al = geometry(k)
        if k >= POP:
            by, bu, bv = static_planes
            ca, d = static_alpha
        else:
            by, bu, bv = planes_for(bg, x0, y0, w, h, al, dither)
            ca, d = rounded_alpha(w, h, RAD * w / CW, x0, y0)
            ca = ca * al
        cb = np.clip(1 - np.abs(d + 1.0) / 1.2, 0, 1) * .16 * al          # thin light rim just inside the edge
        M = np.vstack([S.card_matrix(n), [0, 0, 1]])                       # card px -> clip px
        kx, ky = CW / w, CH / h                                            # canvas px -> card px (pixel centres)
        Cinv = np.array([[kx, 0, (0.5 - x0) * kx - 0.5], [0, ky, (0.5 - y0) * ky - 0.5], [0, 0, 1]])
        # work only inside the card's bounding box (even-aligned for the 4:2:0 chroma)
        bx0, by0 = (int(np.floor(x0)) - 2) & ~1, (int(np.floor(y0)) - 2) & ~1
        bx1, by1 = (int(np.ceil(x0 + w)) + 3) & ~1, (int(np.ceil(y0 + h)) + 3) & ~1
        bw, bh = bx1 - bx0, by1 - by0
        T = np.array([[1, 0, bx0], [0, 1, by0], [0, 0, 1.]])
        Tc = np.array([[1, 0, bx0 / 2], [0, 1, by0 / 2], [0, 0, 1.]])
        fl = cv2.INTER_LANCZOS4 | cv2.WARP_INVERSE_MAP
        ycard = cv2.warpAffine(cy_, (M @ Cinv @ T)[:2], (bw, bh), flags=fl, borderMode=cv2.BORDER_REPLICATE)
        Muv = (Di @ M @ Cinv @ D @ Tc)[:2]
        ucard = cv2.warpAffine(cu_, Muv, (bw // 2, bh // 2), flags=fl, borderMode=cv2.BORDER_REPLICATE)
        vcard = cv2.warpAffine(cv_, Muv, (bw // 2, bh // 2), flags=fl, borderMode=cv2.BORDER_REPLICATE)
        if n in S.PATCH:                                                   # cover the pen with a clean frame
            Yd, Ud, Vd = split(HELD[S.PATCH[n]])
            Md = np.vstack([S.card_matrix(n, src=S.PATCH[n]), [0, 0, 1]])
            yd = cv2.warpAffine(Yd[S.Y0:S.Y0 + S.H, S.X0:S.X0 + S.W], (Md @ Cinv @ T)[:2], (bw, bh), flags=fl,
                                borderMode=cv2.BORDER_REPLICATE)
            Mdc = (Di @ Md @ Cinv @ D @ Tc)[:2]
            ud = cv2.warpAffine(Ud[S.Y0 // 2:(S.Y0 + S.H) // 2, S.X0 // 2:(S.X0 + S.W) // 2], Mdc, (bw // 2, bh // 2),
                                flags=fl, borderMode=cv2.BORDER_REPLICATE)
            vd = cv2.warpAffine(Vd[S.Y0 // 2:(S.Y0 + S.H) // 2, S.X0 // 2:(S.X0 + S.W) // 2], Mdc, (bw // 2, bh // 2),
                                flags=fl, borderMode=cv2.BORDER_REPLICATE)
            mx0, mx1, my0, my1 = S.PATCH_MASK
            uu = np.arange(bw, dtype=np.float32) + bx0 - x0                 # card px of the box columns / rows
            vv = np.arange(bh, dtype=np.float32) + by0 - y0
            pm = np.outer(1 - np.clip((vv - my0) / (my1 - my0), 0, 1), np.clip((uu - mx0) / (mx1 - mx0), 0, 1))
            pmc = cv2.resize(pm, (bw // 2, bh // 2), interpolation=cv2.INTER_AREA)
            ycard = ycard * (1 - pm) + yd * pm
            ucard = ucard * (1 - pmc) + ud * pmc
            vcard = vcard * (1 - pmc) + vd * pmc
        a = ca[by0:by1, bx0:bx1]
        b = cb[by0:by1, bx0:bx1]
        oy = by.copy()
        oy[by0:by1, bx0:bx1] = (oy[by0:by1, bx0:bx1] * (1 - a) + ycard * a) * (1 - b) + 235 * b
        ac = cv2.resize(a, (bw // 2, bh // 2), interpolation=cv2.INTER_AREA)
        bc = cv2.resize(b, (bw // 2, bh // 2), interpolation=cv2.INTER_AREA)
        sl = (slice(by0 // 2, by1 // 2), slice(bx0 // 2, bx1 // 2))
        ou, ov = bu.copy(), bv.copy()
        ou[sl] = (ou[sl] * (1 - ac) + ucard * ac) * (1 - bc) + 128 * bc
        ov[sl] = (ov[sl] * (1 - ac) + vcard * ac) * (1 - bc) + 128 * bc
        enc.stdin.write(q(oy) + q(ou) + q(ov))
        if n % 100 == 0: print("frame", n, flush=True)
    enc.stdin.close(); enc.wait(); dec.stdout.close(); dec.wait()
    print("wrote", (OUTDIR / "base.mkv").resolve())


if __name__ == "__main__":
    main()
