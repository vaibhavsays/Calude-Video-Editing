#!/usr/bin/env python3
"""Final composite for Day 16 (10 things to do after your website goes live).

  1. Pauses tightened, four takes (cuts at 3.77, 28.1 and 32.5 s, edl.json / tools/edl.py), cuts on the 30 fps grid.
  2. Voice: the original voice - background noise removal only, a 60 Hz rumble cut, plain gain (+10.5 dB) and a
     peak-only limiter.
  3. Picture: colours and skin tone as shot (no WB, grade or saturation change; untagged like the source).
     "Ring light" look: a soft oval around the face gets a luma-only lift (gamma 1.16, +0.012). He sits in a
     different place in each take, so the mask follows him: tools/ring0-3.png (one per take, placed from face
     detection) are joined into renders/ring_track.mkv frame-exactly and read in step with the source.
     Light deblock/denoise + mild sharpening.
  4. Camera: flash + zoom-out reveal on the hook, slow push-ins per take framed on his face, a small kick at every cut.
  5. HyperFrames overlay: hook card (take 1), a 10-slot checklist on the left while he sits on the right (take 2),
     docked under him for the last items (takes 3-4). One CRF 9 encode (~source bitrate), MP4 without edit lists.

    python3 composite.py [out.mp4]
"""
import json, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / "../../raw/day16.mp4"
OUT = HERE / "../../output/Day16_10_Things_After_Website_Live.mp4"
edl = json.loads((HERE / "edl.json").read_text())
KEEP = [[round(a * 30) / 30, round(b * 30) / 30] for a, b in edl["keep"]]
DUR = round(sum(b - a for a, b in KEEP), 3)


def T(x):
    acc = 0.0
    for a, b in KEEP:
        if x < a: return acc
        if x <= b: return acc + x - a
        acc += b - a
    return acc


# Takes (original clock): start, white balance (rr, gg, bb) from the wall, voice gain dB, face centre y
TAKES = [
    (0.0, (1.0, 1.0, 1.0), 0.0, .26, .57),        # take 1 close-up, face ~ (617, 496)
    (113 / 30, (1.0, 1.0, 1.0), 0.0, .45, .84),   # take 2, he sits on the right, face ~ (907, 860)
    (843 / 30, (1.0, 1.0, 1.0), 0.0, .39, .40),   # take 3, face ~ (432, 741)
    (975 / 30, (1.0, 1.0, 1.0), 0.0, .33, .565),  # take 4, face ~ (610, 624)
]
RING_FRAMES = [113, 730, 132, 221]  # source frames per take for the ring-light mask track
RING = "eq=gamma=1.16:brightness=0.012"  # luma only: ring-light lift inside tools/ring.png
AUDIO_LATENCY = 0.030  # measured for the noise-removal-only chain
AAC_PRIMING = 1024 / 44100
SPLIT = []

TAIL = "cas=strength=0.35"  # original colours kept exactly as shot (user request): no grade, only mild sharpening
PRE = "deblock=filter=weak:block=8,hqdn3d=1.0:0.8:2:2"  # light cleanup only, no colour change


def take_of(t):
    k = 0
    for i, tk in enumerate(TAKES):
        if t >= tk[0] - 1e-6: k = i
    return k


# pieces = KEEP split at take boundaries, so each piece gets its own white balance
PIECES = []
for a, b in KEEP:
    cuts = [tk[0] for tk in TAKES if a < tk[0] < b]
    pts = [a] + cuts + [b]
    PIECES += [(x, y) for x, y in zip(pts, pts[1:])]

# Camera spans on the original clock: (from, to, zoom from, zoom to)
SPANS = [(0.0, 0.5, 1.18, 1.0), (0.5, 3.7667, 1.0, 1.04), (3.7667, 10.522, 1.0, 1.04), (10.63, 16.428, 1.04, 1.0), (16.559, 22.238, 1.0, 1.04), (22.344, 28.1, 1.04, 1.0), (28.1, 32.5, 1.0, 1.03), (32.5, 39.8, 1.0, 1.02)]
CAM = []
for a, b, z0, z1 in SPANS:
    cy, cx = TAKES[take_of(a)][3], TAKES[take_of(a)][4]
    CAM += [(a + 0.001, z0, cx, cy), (b - 0.001, z1, cx, cy)]
JUMPS = []
CUTS = sorted(set([a for a, _ in KEEP[1:]] + JUMPS))


def cam_expr():
    keys = [(T(t), z, cx, cy) for t, z, cx, cy in CAM]
    zs, xs, ys = "1", ".5", ".5"
    for i in reversed(range(len(keys) - 1)):
        t0, z0, x0, y0 = keys[i]
        t1, z1, x1, y1 = keys[i + 1]
        d = max(t1 - t0, 1e-3)
        c = f"clip((it-{t0:.3f})/{d:.3f},0,1)"
        s = f"({c}*{c}*(3-2*{c}))"
        cond = f"lt(it,{t1:.3f})"
        zs = f"if({cond},{z0}+({z1}-{z0})*{s},{zs})"
        xs = f"if({cond},{x0}+({x1}-{x0})*{s},{xs})"
        ys = f"if({cond},{y0}+({y1}-{y0})*{s},{ys})"
    kick = "0"
    for c in reversed(CUTS):
        t0 = T(c)
        kick = f"if(gte(it,{t0:.3f}),0.03*exp(-(it-{t0:.3f})/0.14),{kick})"
    z = f"({zs})*(1+{kick})"
    x = f"clip(iw*({xs})-iw/zoom/2,0,iw-iw/zoom)"
    y = f"clip(ih*({ys})-ih/zoom/2,0,ih-ih/zoom)"
    return z, x, y


gain = "1"
for tk in TAKES:
    gain = f"if(gte(t,{tk[0]}),{10 ** (tk[2] / 20):.4f},{gain})"

# SFX on the original clock: name, time, gain (kept low: under the voice)
SFX = [('whoosh', 0.0, 0.2), ('ding', 0.8, 0.08), ('whoosh', 3.85, 0.15), ('pop', 6.4, 0.11), ('pop', 6.96, 0.11), ('pop', 7.52, 0.11), ('pop', 9.28, 0.11), ('ding', 10.73, 0.1), ('pop', 13.32, 0.1), ('pop', 14.36, 0.1), ('pop', 15.32, 0.08), ('pop', 17.8, 0.1), ('pop', 19.23, 0.07), ('pop', 19.72, 0.07), ('pop', 20.71, 0.07), ('swoosh', 23.02, 0.12), ('ding', 26.3, 0.1), ('whoosh', 28.1, 0.16), ('pop', 28.54, 0.11), ('pop', 30.3, 0.11), ('thud', 33.1, 0.16), ('pop', 35.58, 0.11), ('ding', 38.14, 0.1)]


def main(out_path):
    n = len(PIECES)
    z, x, y = cam_expr()
    ri = 2 + len(SFX)   # ring-light mask (tools/ring.png), looped in step with the source
    g = [f"[0:v]split[rb][rl];[rl]{RING},format=yuva420p[rlt];[{ri}:v]format=gray[rm];[rlt][rm]alphamerge[rla];"
         f"[rb][rla]overlay=0:0:shortest=1:format=auto,format=yuv420p,split={n}" + "".join(f"[vs{i}]" for i in range(n))]
    for i, (a, b) in enumerate(PIECES):
        g.append(f"[vs{i}]trim={a:.4f}:{b:.4f},setpts=PTS-STARTPTS,{PRE}[vc{i}]")
    g.append("".join(f"[vc{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=0,fps=30,{TAIL},split={1 + len(SPLIT)}[u0]" +
             "".join(f"[u{k + 1}]" for k in range(len(SPLIT))))
    g.append(f"[u0]scale=2160:3840:flags=lanczos,zoompan=z='{z}':x='{x}':y='{y}':d=1:s=1080x1920:fps=30[f0]")
    for k, (a, b, top) in enumerate(SPLIT):
        g.append(f"[u{k + 1}]crop=1080:1160:0:{top},scale=2160:2320:flags=lanczos,"
                 f"zoompan=z='{z}':x='clip(iw*0.33-iw/zoom/2,0,iw-iw/zoom)':y='(ih-ih/zoom)*0.30':d=1:s=1080x1160:fps=30[h{k}]")
        g.append(f"[f{k}][h{k}]overlay=0:760:enable='between(t,{T(a):.3f},{T(b) - 0.001:.3f})'[f{k + 1}]")
    g.append(f"[f{len(SPLIT)}][1:v]overlay=0:0:format=auto:eof_action=pass[v]")

    g.append(f"[0:a]volume='{gain}':eval=frame,asplit={len(KEEP)}" + "".join(f"[as{i}]" for i in range(len(KEEP))))
    for i, (a, b) in enumerate(KEEP):
        d = b - a
        g.append(f"[as{i}]atrim={a}:{b},asetpts=PTS-STARTPTS,afade=t=in:d=0.01,afade=t=out:st={max(0, d - 0.012):.3f}:d=0.012[ac{i}]")
    g.append("".join(f"[ac{i}]" for i in range(len(KEEP))) + f"concat=n={len(KEEP)}:v=0:a=1,"
             # original voice (user request): no EQ, gate, compressor or de-esser; only background noise removal,
             # a rumble cut far below the voice, plain gain, and a peak-only limiter
             "highpass=f=60,afftdn=nr=12:nf=-50:tn=1,volume=10.5dB,alimiter=limit=0.86:attack=5:release=50:level=0,"
             f"atrim=start={AUDIO_LATENCY:.4f},asetpts=PTS-STARTPTS,apad=pad_dur={AUDIO_LATENCY:.4f}[voice]")
    inputs = ["-i", str(SRC), "-i", str(HERE / "renders/overlay.mov")]
    for k, (name, t, gn) in enumerate(SFX):
        inputs += ["-i", str(HERE / f"assets/sfx/{name}.wav")]
        ms = int(T(t) * 1000)
        g.append(f"[{k + 2}:a]aformat=sample_rates=44100:channel_layouts=mono,volume={gn},adelay={ms}:all=1[sx{k}]")
    g.append("[voice]aformat=sample_rates=44100:channel_layouts=mono[vo];[vo]" + "".join(f"[sx{k}]" for k in range(len(SFX))) +
             f"amix=inputs={1 + len(SFX)}:normalize=0:duration=first,alimiter=limit=0.80:level=0,"
             f"atrim=start={AAC_PRIMING:.4f},asetpts=PTS-STARTPTS,apad=pad_dur={AAC_PRIMING:.4f}[a]")
    track = HERE / "renders/ring_track.mkv"   # per-take masks joined frame-exactly, read in step with the source
    parts = []
    for k, nf in enumerate(RING_FRAMES):
        parts += ["-framerate", "30", "-loop", "1", "-i", str(HERE / f"tools/ring{k}.png")]
    fc = ";".join(f"[{k}:v]trim=end_frame={nf},setpts=PTS-STARTPTS[m{k}]" for k, nf in enumerate(RING_FRAMES))
    fc += ";" + "".join(f"[m{k}]" for k in range(len(RING_FRAMES))) + f"concat=n={len(RING_FRAMES)}:v=1:a=0,format=gray[out]"
    subprocess.run(["ffmpeg", "-y", "-v", "error", *parts, "-filter_complex", fc, "-map", "[out]", "-c:v", "ffv1", str(track)], check=True)
    inputs += ["-i", str(track)]
    cmd = ["ffmpeg", "-y", "-v", "error", *inputs,
           "-filter_complex", ";\n".join(g), "-map", "[v]", "-map", "[a]",
           "-t", f"{DUR:.3f}", "-c:v", "libx264", "-preset", "slow", "-crf", "9", "-profile:v", "high", "-pix_fmt", "yuv420p",
           "-tune", "film", "-r", "30",
           "-c:a", "aac", "-b:a", "256k", "-ar", "44100",
           "-movflags", "+faststart+negative_cts_offsets", "-use_editlist", "0", str(out_path)]
    subprocess.run(cmd, check=True)
    print("Wrote", Path(out_path).resolve())


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else OUT)
