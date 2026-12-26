#!/usr/bin/env python3
"""Base picture for Day 20 (query fan-out, practical: the free Wellows tool), worked directly on the decoded YUV planes
(colours exactly as shot).

  * cut per tools/edl.py (fillers, a false start, a stammer and long pauses removed; the last frame held for the end card)
  * light cleanup on decode: weak deblock + mild hqdn3d (no colour change)
  * talking head (0-42.9 s and the sign-off): "ring light" (luma-only lift, same LUT as ffmpeg eq=gamma=1.16:brightness=0.012,
    inside the usual soft oval ../onpage-reel/tools/ring.png, following his face) and the usual 1.0 / 1.05 punch-ins
  * the screen part (his phone filming the monitor, 46.4-97.6 s): the monitor is locked with the per-frame homography in
    tools/screen_track.json (keyframe-registered, sub-pixel within each page state), straightened (the form card's four
    edges define the page plane, so text rows are level and the keystone is gone), then filmed by a virtual camera that
    follows what he talks about (the form fields one by one, the results, the table columns). One Lanczos resample per
    frame: output pixel -> page -> reference frame -> source frame. Chroma on its own (left-sited) grid.
  * the shaky pan from his face to the monitor (42.9-46.4 s) is replaced by the first clean frame of the page (1392),
    blurred under the overlay's tool card; the blur clears as the card leaves
  * privacy: the email typed in the form (and the browser's autofill list) is blurred wherever it is on screen
  * the last screen section (the payoff: shown in AI Overviews with your site as the source) is softly blurred under
    the overlay's graphic
  * end card: the held last frame keeps pushing in and softly blurs behind the CTA

    python3 tools/render_base.py                     -> renders/base.mkv (FFV1, lossless, untagged like the source)
                                                        + cam.js (the virtual camera per frame, for the overlay)
    python3 tools/render_base.py --preview 50,61.5   -> renders/preview_<t>.png at those OUTPUT times (no video)
    python3 tools/render_base.py --check             -> where the camera window leaves the source frame / the screen
"""
import json, subprocess, sys
from pathlib import Path
import numpy as np, cv2

sys.path.insert(0, str(Path(__file__).resolve().parent))
import edl

HERE = Path(__file__).resolve().parent
SRC = HERE / "../../../raw/query_fanout_day20.mp4"
OUT = HERE / "../renders/base.mkv"
CAMJS = HERE / "../cam.js"
W, H, FPS = 1080, 1920, 30
PRE = "deblock=filter=weak:block=8,hqdn3d=1.0:0.8:2:2"
T = edl.src_to_out

# ---- ring light (talking head) ----------------------------------------------------------------------------------
_v = np.arange(256) / 255.0 + 0.012
RING_LUT = np.where(_v <= 0, 0, np.minimum(255, np.floor(256.0 * np.power(np.maximum(_v, 0), 1 / 1.16)))).astype(np.float32)
RING = cv2.imread(str(HERE / "../../onpage-reel/tools/ring.png"), cv2.IMREAD_GRAYSCALE).astype(np.float32) / 255.0
RING_C = (477.0, 622.0)          # peak of ring.png (mask 0.8)
RING_UP = 12                     # oval peak a little above the Haar box centre (eyes / nose)
RING_W = 391.0                   # Haar face width ring.png was drawn for (scale = w / RING_W)

# ---- the screen --------------------------------------------------------------------------------------------------
PAN = edl.PAN                    # source frames [1286, 1392): the shaky pan, shown as frame 1392 (picture only)
SCREEN = (PAN[0], 2929)          # source frames filmed off the monitor (his own cut back to camera is at 2937)
_trk = json.loads((HERE / "screen_track.json").read_text())
HS = np.array(_trk["H"], dtype=np.float64).reshape(-1, 3, 3)        # ref (frame 1392) -> source frame, per frame
TRK0 = _trk["first"]
# page plane: the form card's edges (ref coords, fitted on frame 1410) -> an upright 580 x 487 rectangle
CARD_REF = np.float32([[379.5, 739.2], [943.3, 729.4], [941.6, 1187.9], [394.8, 1253.9]])
CARD_PAGE = np.float32([[372, 740], [952, 740], [952, 1227], [372, 1227]])
R = cv2.getPerspectiveTransform(CARD_REF, CARD_PAGE).astype(np.float64)   # ref -> page
RINV = np.linalg.inv(R)

# virtual camera on the page, by stops on the SOURCE clock: (t0, t1, cx, cy, z0, z1). Between t0 and t1 the camera holds
# its centre and drifts in from z0 to z1; between stops it moves (eased, on the output clock, so a move can run through
# a cut and hide it). z = output pixels per page pixel (the page is ~1 page px per source px here).
STOPS = [
    (42.867, 48.767, 650, 990, 1.55, 1.62),     # the whole tool page (frozen under the tool card until 46.4)
    (49.70, 54.90, 662, 975, 1.90, 1.93),       # 1 seed keyword (the whole form in view, field boxes in the overlay)
    (55.45, 56.60, 662, 995, 1.93, 1.95),       # 2 website
    (57.00, 58.90, 662, 1015, 1.95, 1.96),      # 3 email (blurred)
    (59.30, 60.30, 662, 1035, 1.96, 1.97),      # 4 location
    (60.55, 60.95, 662, 1060, 1.98, 2.00),      # 5 generate queries (punch in on the button)
    (61.45, 65.60, 457, 990, 1.80, 1.84),       # results: 35 queries for "ai seo agency", the tiles, the table
    (66.60, 77.30, 494, 975, 1.58, 1.62),       # the query column, all the queries ("saari queries")
    (77.80, 82.75, 500, 990, 1.80, 1.88),       # type: equivalent / intent: informational, transactional, commercial
                                                # (from 78 s the phone has drifted: the table's left edge leaves the shot)
    (83.20, 85.85, 760, 990, 1.85, 1.88),       # popularity, relevance, prominence (tier: covered by the overlay's tier card)
    (87.60, 89.95, 494, 975, 1.58, 1.62),       # cover all of them
    (90.40, 97.633, 494, 975, 1.62, 1.74),      # payoff, under the blurred screen
]

# privacy blur, page rectangles (x0, y0, x1, y1) and the source frames they are on screen
EMAIL = [((396, 999, 928, 1045), (PAN[0], 1822)),       # the email field, frosted (the form is replaced at frame 1822)
         ((470, 1043, 660, 1156), (1706, 1790))]        # the browser's autofill list under it (frames 1712-1786)
EMAIL_SIGMA = 7.0                                        # page px: the letters are ~14 px tall


def ease(c, kind="io"):
    c = min(1.0, max(0.0, c))
    if kind == "out": return 1 - (1 - c) ** 3
    return c * c * (3 - 2 * c)


def cam_at(t):
    """(cx, cy, z) of the screen camera at OUTPUT time t."""
    st = [(T(a), T(b), cx, cy, z0, z1) for a, b, cx, cy, z0, z1 in STOPS]
    if t <= st[0][0]: return st[0][2], st[0][3], st[0][4]
    for k, (a, b, cx, cy, z0, z1) in enumerate(st):
        if t <= b:
            if t >= a:
                return cx, cy, z0 + (z1 - z0) * (t - a) / max(1e-6, b - a)
            pa, pb, pcx, pcy, pz0, pz1 = st[k - 1]                      # moving from the previous stop
            e = ease((t - pb) / max(1e-6, a - pb))
            z = np.exp(np.log(pz1) + (np.log(z0) - np.log(pz1)) * e)
            return pcx + (cx - pcx) * e, pcy + (cy - pcy) * e, z
    a, b, cx, cy, z0, z1 = st[-1]
    return cx, cy, z1


def cam_inv(cx, cy, z):
    """output pixel -> page"""
    return np.array([[1 / z, 0, cx - (W / 2) / z], [0, 1 / z, cy - (H / 2) / z], [0, 0, 1]])


def screen_matrix(n, t):
    """output luma pixel -> source luma pixel, for source frame n at output time t"""
    cx, cy, z = cam_at(t)
    return HS[n - TRK0] @ RINV @ cam_inv(cx, cy, z), (cx, cy, z)


# chroma (4:2:0, left-sited: chroma sample (i, j) sits at luma (2i, 2j + 0.5)) on its own grid
C_UP = np.array([[2, 0, 0], [0, 2, 0.5], [0, 0, 1]], dtype=np.float64)
C_DN = np.array([[0.5, 0, 0], [0, 0.5, -0.25], [0, 0, 1]], dtype=np.float64)


def blur_sigma(t):
    """base blur (output px) at output time t: under the tool card, and under the payoff graphic"""
    p1 = T(PAN[1] / FPS)                      # the card leaves here
    s = 0.0
    if T(PAN[0] / FPS) - 1e-6 <= t < p1 + 0.3: s = 16.0 * (1 - ease((t - (p1 - 0.25)) / 0.55))
    j0, j1 = T(90.05), T(SCREEN[1] / FPS)
    if j0 <= t < j1: s = 11.0 * ease((t - j0) / 0.4)
    return s


def blur_planes(y, u, v, s):
    return (cv2.GaussianBlur(y, (0, 0), s), cv2.GaussianBlur(u, (0, 0), s / 2), cv2.GaussianBlur(v, (0, 0), s / 2))


def blur_rect(plane, x0, y0, x1, y1, sigma, feather):
    """blur a rectangle of a plane with a feathered edge (all in that plane's pixels)"""
    h, w = plane.shape
    pad = int(3 * sigma + feather + 4)
    X0, Y0, X1, Y1 = max(0, int(x0) - pad), max(0, int(y0) - pad), min(w, int(np.ceil(x1)) + pad), min(h, int(np.ceil(y1)) + pad)
    if X1 <= X0 or Y1 <= Y0: return plane
    crop = plane[Y0:Y1, X0:X1]
    b = cv2.GaussianBlur(crop, (0, 0), sigma)
    yy, xx = np.mgrid[Y0:Y1, X0:X1].astype(np.float32)
    dx = np.maximum(np.maximum(x0 - xx, xx - x1), 0); dy = np.maximum(np.maximum(y0 - yy, yy - y1), 0)
    m = np.clip(1 - np.sqrt(dx * dx + dy * dy) / max(feather, 1e-3), 0, 1)
    plane = plane.copy()
    plane[Y0:Y1, X0:X1] = crop + (b - crop) * m
    return plane


def email_blur(y, u, v, n, cam):
    cx, cy, z = cam
    for (x0, y0, x1, y1), (a, b) in EMAIL:
        if not (a <= n < b): continue
        ox0, oy0 = (x0 - cx) * z + W / 2, (y0 - cy) * z + H / 2
        ox1, oy1 = (x1 - cx) * z + W / 2, (y1 - cy) * z + H / 2
        s = EMAIL_SIGMA * z
        y = blur_rect(y, ox0, oy0, ox1, oy1, s, 3 * z)
        u = blur_rect(u, ox0 / 2, oy0 / 2, ox1 / 2, oy1 / 2, s / 2, 1.5 * z)
        v = blur_rect(v, ox0 / 2, oy0 / 2, ox1 / 2, oy1 / 2, s / 2, 1.5 * z)
    return y, u, v


# ---- talking head ------------------------------------------------------------------------------------------------
def pieces():
    """Kept pieces of the talking head, split at his own hard cut in the source."""
    out = []
    for a, b in edl.KEEP:
        b = min(b, PAN[0]) if a < PAN[0] else b
        if a >= SCREEN[0] and b <= SCREEN[1]: continue
        if a < SCREEN[0] < b: b = SCREEN[0]
        cuts = [c for c in edl.SRC_CUTS if a < c < b]
        for x, y in zip([a] + cuts, cuts + [b]):
            if y > x: out.append((x, y))
    return out


def face_track():
    """Per source frame: cx, cy, w, per talking-head piece (one face width per piece, its median; boxes more than 15%
    off it dropped; centre through a 1.5 s rolling median, then smoothed)."""
    f = json.loads((HERE / "faces.json").read_text())
    ks = np.array(sorted(int(k) for k in f))
    v = np.array([f[str(k)] for k in ks], dtype=float)
    track = np.zeros((edl.N_SRC + 1, 3))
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


# talking-head camera (output clock): the usual two levels, stepping at every cut and every new graphic
CTA_T = T(SCREEN[1] / FPS)                                 # back on camera for the sign-off (his own cut)
END_T = T(edl.KEEP[-1][1] / FPS)                           # end card starts (held frame)
CUTS = [T(a / FPS) for a, _ in edl.KEEP[1:] if a / FPS < PAN[0] / FPS]
SECTIONS = [T(x) for x in (4.16, 17.97, 25.50, 34.29, 36.48)]
BEATS = sorted(set(round(t, 3) for t in CUTS + SECTIONS + [CTA_T]))
LEVELS = (1.0, 1.05)
DRIFT = 0.02


def zoom_at(t):
    if t < 0.5: return 1.08 + (1.0 - 1.08) * ease(t / 0.5, "out")                 # reveal
    bs = [0.5] + [b for b in BEATS if b < END_T] + [END_T]
    k = max(i for i, b in enumerate(bs) if b <= t + 1e-9) if t < END_T else len(bs) - 2
    a, b = bs[k], bs[k + 1]
    base = LEVELS[k % 2]
    if t >= END_T:
        z = base * (1 + DRIFT) * (1 + 0.035 * ease(min(1.0, (t - END_T) / 1.5), "out"))
    else:
        z = base * (1 + DRIFT * ease((t - a) / (b - a)))
    kick = 0.0
    for t0 in BEATS + [END_T]:
        if 0 <= t - t0 < 1.0: kick = 0.02 * np.exp(-(t - t0) / 0.14)
    return z * (1 + kick)


def warp_affine(plane, M, size):
    return cv2.warpAffine(plane, M, size, flags=cv2.INTER_LANCZOS4 | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REFLECT)


def warp_persp(plane, M, size):
    return cv2.warpPerspective(plane, M, size, flags=cv2.INTER_LANCZOS4 | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REFLECT)


# ---- one output frame ----------------------------------------------------------------------------------------------
def is_screen(n): return SCREEN[0] <= n < SCREEN[1]


def render(n, t, planes, track, origin):
    y, u, v = planes
    if is_screen(n):
        src = max(n, PAN[1])                                  # the pan is replaced by the first clean frame
        M, cam = screen_matrix(src, t)
        Mc = C_DN @ M @ C_UP
        y, u, v = warp_persp(y, M, (W, H)), warp_persp(u, Mc, (W // 2, H // 2)), warp_persp(v, Mc, (W // 2, H // 2))
        y, u, v = email_blur(y, u, v, src, cam)
        s = blur_sigma(t)
        if s > 0.2: y, u, v = blur_planes(y, u, v, s)
        return y, u, v
    z = zoom_at(t)
    ox, oy = origin[n]
    if abs(z - 1) > 1e-4:
        M = np.array([[1 / z, 0, ox - ox / z], [0, 1 / z, oy - oy / z]])
        Mc = np.array([[1 / z, 0, (ox - ox / z) / 2], [0, 1 / z, (0.5 / z - oy / z + oy - 0.5) / 2]])
        y, u, v = warp_affine(y, M, (W, H)), warp_affine(u, Mc, (W // 2, H // 2)), warp_affine(v, Mc, (W // 2, H // 2))
    if t >= END_T - 1e-6:                                     # end card: soft blur ramps in behind the CTA
        s = min(1.0, (t - END_T) / 0.35) * 7.0
        if s > 0.2: y, u, v = blur_planes(y, u, v, s)
    return y, u, v


def decode(frames, track):
    """yield (n, (y, u, v)) for the wanted source frames, in order, with the ring light on talking-head frames"""
    want = sorted(set(frames))
    few = len(want) <= 40                       # previews: select after the (temporal) cleanup, so it sees every frame
    vf = PRE + (",select='" + "+".join(f"eq(n\\,{k})" for k in want) + "'" if few else "")
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(SRC), "-vf", vf, "-vsync", "0", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"],
                           stdout=subprocess.PIPE)
    fsz = W * H * 3 // 2
    order = iter(want)
    wset = set(want)
    n_read = 0
    while True:
        buf = dec.stdout.read(fsz)
        if len(buf) < fsz: break
        if few:
            n = next(order, None)
            if n is None: break
        else:
            n = n_read; n_read += 1
            if n not in wset: continue
        y = np.frombuffer(buf, np.uint8, W * H).reshape(H, W).astype(np.float32)
        u = np.frombuffer(buf, np.uint8, W * H // 4, W * H).reshape(H // 2, W // 2).astype(np.float32)
        v = np.frombuffer(buf, np.uint8, W * H // 4, W * H * 5 // 4).reshape(H // 2, W // 2).astype(np.float32)
        if not is_screen(n):
            cx, cy, fw = track[n]
            m = ring_mask(cx, cy, fw)
            y = y + (RING_LUT[y.astype(np.uint8)] - y) * m       # luma only; chroma untouched
        yield n, (y, u, v)
        if n == want[-1]: break
    dec.kill()


def check(seq, src_of):
    """the camera window must stay inside the source frame (hard) and should stay on the monitor's screen (soft)"""
    bad, soft = [], []
    corners = np.float64([[0, 0, 1], [W, 0, 1], [W, H, 1], [0, H, 1]]).T
    for k, n in enumerate(seq):
        if not is_screen(n): continue
        M, (cx, cy, z) = screen_matrix(src_of[k], k / FPS)
        p = M @ corners; p = p[:2] / p[2]
        over = max(0, -p[0].min(), p[0].max() - W, -p[1].min(), p[1].max() - H)
        if over > 0.5: bad.append((k / FPS, over))
        x0, x1, y0, y1 = cx - W / 2 / z, cx + W / 2 / z, cy - H / 2 / z, cy + H / 2 / z
        o = max(0, 150 - x0, x1 - 1250, 330 - y0, y1 - 1590)
        if o > 0.5: soft.append((k / FPS, o))
    for name, lst in (("OUTSIDE the source frame", bad), ("beyond the screen (page px)", soft)):
        if not lst: print(f"{name}: none"); continue
        runs = []
        for t, o in lst:
            if runs and t - runs[-1][1] < 0.05: runs[-1][1] = t; runs[-1][2] = max(runs[-1][2], o)
            else: runs.append([t, t, o])
        print(f"{name}: " + ", ".join(f"{a:.2f}-{b:.2f}s (max {o:.0f})" for a, b, o in runs))


def origins():
    track = face_track()
    origin = {}
    for a, b in pieces():
        cx, cy = track[a:b, 0].mean(), track[a:b, 1].mean()
        for n in range(a, b): origin[n] = (cx, cy)
    return track, origin


def to_bytes(y, u, v):
    return np.concatenate([np.clip(np.rint(p), 0, 255).astype(np.uint8).ravel() for p in (y, u, v)]).tobytes()


def write_camjs(seq):
    rows = []
    first = None
    for k, n in enumerate(seq):
        if is_screen(n):
            if first is None: first = k
            cx, cy, z = cam_at(k / FPS)
            rows.append([round(cx, 2), round(cy, 2), round(z, 4)])
    CAMJS.write_text("// virtual camera on the straightened page, per output frame from frame F0 (tools/render_base.py):\n"
                     "// output x = (page x - cx) * z + 540, output y = (page y - cy) * z + 960\n"
                     f"window.CAM = {{ F0: {first}, f: {json.dumps(rows, separators=(',', ':'))} }};\n")


def main():
    seq = edl.out_frames()
    src_of = [max(n, PAN[1]) if PAN[0] <= n < PAN[1] else n for n in seq]   # the pan shows frame 1392
    track, origin = origins()
    write_camjs(seq)
    if "--check" in sys.argv:
        check(seq, src_of)
        return
    if "--preview" in sys.argv:
        ts = [float(x) for x in sys.argv[sys.argv.index("--preview") + 1].split(",")]
        ks = [min(len(seq) - 1, int(round(t * FPS))) for t in ts]
        frames = {}
        for n, planes in decode([src_of[k] for k in ks], track): frames[n] = planes
        for t, k in zip(ts, ks):
            y, u, v = render(seq[k], k / FPS, frames[src_of[k]], track, origin)
            yuv = np.concatenate([np.clip(np.rint(p), 0, 255).astype(np.uint8).ravel() for p in (y, u, v)]).reshape(H * 3 // 2, W)
            cv2.imwrite(str(HERE / f"../renders/preview_{t:.2f}.png"), cv2.cvtColor(yuv, cv2.COLOR_YUV2BGR_I420))
        print("previews:", ", ".join(f"{t:.2f}" for t in ts))
        return
    need = sorted(set(src_of))
    OUT.parent.mkdir(exist_ok=True)
    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", f"{W}x{H}", "-r", str(FPS),
                            "-i", "-", "-c:v", "ffv1", "-level", "3", "-g", "1", "-slices", "16", str(OUT)], stdin=subprocess.PIPE)
    gen = decode(need, track)
    cache = {}
    for k, n in enumerate(seq):
        s = src_of[k]
        while s not in cache:
            m, planes = next(gen)
            cache = {k2: v2 for k2, v2 in cache.items() if k2 >= m - 1}
            cache[m] = planes
        enc.stdin.write(to_bytes(*render(n, k / FPS, cache[s], track, origin)))
        if k % 300 == 0: print(f"  {k}/{len(seq)}", flush=True)
    enc.stdin.close(); enc.wait()
    print("Wrote", OUT.resolve(), len(seq), "frames")


if __name__ == "__main__":
    main()
