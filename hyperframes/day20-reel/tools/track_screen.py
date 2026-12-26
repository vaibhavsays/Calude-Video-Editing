#!/usr/bin/env python3
"""Track the monitor through the screen demo (source frames 1392-2936) so tools/render_base.py can hold it still.

The monitor is a plane, so each frame gets a homography H[k]: reference coordinates (source frame 1392) -> frame k.

  1. chain: KLT features at half resolution + RANSAC homography for every frame pair (smooth from frame to frame,
     but it drifts by up to ~20 px over a few seconds). Frames where he scrolls the page are the exception: the page
     content (most of the features) moves against the monitor, so those steps are large with few inliers; they are
     replaced by the motion interpolated from the steady frames around them.
  2. absolute: every frame is also matched directly (SIFT + RANSAC homography) to a keyframe showing the same page
     state, so nothing accumulates. A new keyframe starts after each scroll / page change (its own placement comes
     from the chain, which is where the page jumps anyway).
  3. the two are combined: the chain's frame-to-frame motion plus the low-passed difference to the absolute fit
     (corner trajectories, Gaussian sigma 4 frames), so the lock neither drifts nor jitters.

    python3 tools/track_screen.py      -> tools/screen_track.json  (H per frame, row-major 3x3)
"""
import json, subprocess
from pathlib import Path
import numpy as np, cv2

HERE = Path(__file__).resolve().parent
SRC = HERE / "../../../raw/query_fanout_day20.mp4"
F0, F1 = 1392, 2937                # track frames [F0, F1): first steady screen frame to his own cut
W, H, S = 1080, 1920, 2
SC = np.diag([S, S, 1.0]); SI = np.diag([1 / S, 1 / S, 1.0])
CORNERS = np.float32([[0, 0], [W, 0], [W, H], [0, H]])


def decode():
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{F0 / 30:.4f}", "-i", str(SRC), "-frames:v", str(F1 - F0),
                          "-vf", f"scale={W // S}:{H // S}:flags=area", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                         stdout=subprocess.PIPE)
    fs = W * H // S // S
    out = []
    while True:
        buf = p.stdout.read(fs)
        if len(buf) < fs: break
        out.append(np.frombuffer(buf, np.uint8).reshape(H // S, W // S))
    p.wait()
    return out


def chain(frames):
    steps, ns, sh = [], [], []
    for prev, g in zip(frames, frames[1:]):
        pts = cv2.goodFeaturesToTrack(prev, 1000, 0.01, 7)
        nxt, st, _ = cv2.calcOpticalFlowPyrLK(prev, g, pts, None, winSize=(21, 21), maxLevel=3)
        ok = st.ravel() == 1
        Hm, inl = cv2.findHomography(pts[ok].reshape(-1, 2), nxt[ok].reshape(-1, 2), cv2.RANSAC, 1.0, maxIters=4000)
        Hf = SC @ Hm @ SI; Hf /= Hf[2, 2]
        steps.append(Hf); ns.append(int(inl.sum())); sh.append(np.hypot(Hf[0, 2], Hf[1, 2]))
    steps, ns, sh = np.array(steps), np.array(ns), np.array(sh)
    bad = (sh > 4.0) | (ns < 0.7 * np.median(ns))
    bad = bad | np.r_[False, bad[:-1]] | np.r_[bad[1:], False]
    good = np.where(~bad)[0]
    flat = steps.reshape(len(steps), 9)
    for j in range(9): flat[bad, j] = np.interp(np.where(bad)[0], good, flat[good, j])
    return flat.reshape(-1, 3, 3), np.r_[False, bad]          # step k: frame k-1 -> k; bad[k] for frame k


def corners(Hm):
    return cv2.perspectiveTransform(CORNERS[None], Hm)[0]


def main():
    frames = decode()
    n = len(frames)
    steps, bad = chain(frames)
    Hc = [np.eye(3)]
    for st in steps:
        x = st @ Hc[-1]; Hc.append(x / x[2, 2])
    # absolute: direct SIFT registration to the keyframe of the current page state
    sift = cv2.SIFT_create(3000); bf = cv2.BFMatcher()
    key, Hkey = 0, np.eye(3)
    kk, dk = sift.detectAndCompute(frames[0], None)
    Ha, reg, keys, miss = [np.eye(3)], [True], [F0], 0
    for k in range(1, n):
        pred = steps[k - 1] @ Ha[-1]; pred /= pred[2, 2]
        cand, ok = None, False
        kb, db = sift.detectAndCompute(frames[k], None)
        if db is not None and len(kb) > 50:
            m = [a for a, b in bf.knnMatch(dk, db, k=2) if a.distance < 0.7 * b.distance]
            if len(m) >= 40:
                p = np.float32([kk[a.queryIdx].pt for a in m]); q = np.float32([kb[a.trainIdx].pt for a in m])
                Hr, inl = cv2.findHomography(p, q, cv2.RANSAC, 1.5, maxIters=4000)
                if Hr is not None and inl.sum() >= 40:
                    cand = SC @ Hr @ SI @ Hkey; cand /= cand[2, 2]
                    ok = np.abs(corners(cand) - corners(pred)).max() < 40
        if ok:
            Ha.append(cand); reg.append(True); miss = 0
        else:
            Ha.append(pred); reg.append(False); miss += 1
            if miss >= 3 and not bad[k]:                      # the page changed (scroll / results): new keyframe
                key, Hkey = k, pred
                kk, dk = sift.detectAndCompute(frames[k], None)
                keys.append(F0 + k); miss = 0
    # combine: chain + low-passed (absolute - chain), on corner trajectories
    cc = np.array([corners(h) for h in Hc]); ca = np.array([corners(h) for h in Ha])
    d = (ca - cc).reshape(n, 8)
    g = cv2.getGaussianKernel(25, 4.0).ravel()
    ds = np.stack([np.convolve(np.pad(d[:, j], 12, mode="edge"), g, mode="valid") for j in range(8)], 1).reshape(n, 4, 2)
    Hf = [cv2.getPerspectiveTransform(CORNERS, (cc[k] + ds[k]).astype(np.float32)) for k in range(n)]
    out = {"ref_frame": F0, "first": F0, "frames": n, "keyframes": keys,
           "H": [[round(float(v), 8) for v in h.ravel()] for h in Hf],
           "scroll_frames": [int(F0 + i) for i in np.where(bad)[0]],
           "unregistered": [int(F0 + i) for i in range(n) if not reg[i]]}
    (HERE / "screen_track.json").write_text(json.dumps(out))
    print(n, "frames; keyframes", keys)
    print("unregistered (chain used):", len(out["unregistered"]), "; max |abs - chain| corner gap %.1f px" % np.abs(d).max())


if __name__ == "__main__":
    main()
