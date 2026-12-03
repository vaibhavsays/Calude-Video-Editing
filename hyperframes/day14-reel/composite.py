#!/usr/bin/env python3
"""Final composite for Day 14 (why AI skips your e-commerce store: do CRO on your product pages).

  1. Pauses tightened, two takes (cut at 7.27 s, edl.json / tools/edl.py), cuts on the 30 fps grid.
  2. Voice: the original voice - background noise removal only, a 60 Hz rumble cut, plain gain and a peak-only limiter.
  3. Picture: colours and skin tone as shot (no WB, grade or saturation change; untagged like the source).
     "Ring light" (user request, same as the ChatGPT Ads video): a soft oval around the face (tools/ring.png, centred
     on face detection at ~(555, 950)) gets a luma-only lift (gamma 1.16, +0.012): brighter, even, shadow-lifted
     skin with no hue change. Light deblock/denoise + mild sharpening.
  4. Camera: flash + zoom-out reveal on the hook, flash + kick at the take change, alternating push-ins / holds.
     He says "Day 15th" but this is Day 14: the Day badge strikes 15 -> 14 and the subtitle shows 15th struck, 14th.
  5. HyperFrames overlay on top (graphics in the top band, clear of the face), one CRF 11 encode, no edit lists.

    python3 composite.py [out.mp4]
"""
import json, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / "../../raw/ecommerce.mp4"
OUT = HERE / "../../output/Day14_Ecommerce_CRO.mp4"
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
    (0.0, (1.0, 1.0, 1.0), 0.0, .45, .52),        # take 1, face ~ (570, 930)
    (218 / 30, (1.0, 1.0, 1.0), 0.0, .45, .51),   # take 2, face ~ (547, 950)
]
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
SPANS = [(0.0, 0.6, 1.25, 1.04), (0.6, 3.4, 1.04, 1.09), (3.4, 7.27, 1.1, 1.05), (7.27, 11.65, 1.0, 1.05), (11.65, 15.76, 1.1, 1.05), (15.76, 19.62, 1.0, 1.05), (19.62, 25.17, 1.1, 1.05), (25.17, 30.6, 1.0, 1.05), (30.6, 34.6, 1.1, 1.05), (34.6, 38.74, 1.0, 1.05), (38.74, 43.42, 1.1, 1.05), (43.42, 47.56, 1.0, 1.05), (47.56, 50.18, 1.1, 1.05), (50.18, 54.45, 1.0, 1.05)]
CAM = []
for a, b, z0, z1 in SPANS:
    cy, cx = TAKES[take_of(a)][3], TAKES[take_of(a)][4]
    CAM += [(a + 0.001, z0, cx, cy), (b - 0.001, z1, cx, cy)]
JUMPS = [3.4, 11.65, 15.76, 19.62, 25.17, 30.6, 34.6, 38.74, 43.42, 47.56, 50.18]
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
        kick = f"if(gte(it,{t0:.3f}),0.06*exp(-(it-{t0:.3f})/0.14),{kick})"
    z = f"({zs})*(1+{kick})"
    x = f"clip(iw*({xs})-iw/zoom/2,0,iw-iw/zoom)"
    y = f"clip(ih*({ys})-ih/zoom/2,0,ih-ih/zoom)"
    return z, x, y


gain = "1"
for tk in TAKES:
    gain = f"if(gte(t,{tk[0]}),{10 ** (tk[2] / 20):.4f},{gain})"

# SFX on the original clock: name, time, gain (kept low: under the voice)
SFX = [('whoosh', 0.0, 0.22), ('pop', 0.3, 0.1), ('pop', 0.42, 0.1), ('pop', 0.54, 0.1), ('swoosh', 1.28, 0.13), ('pop', 1.45, 0.12), ('pop', 1.85, 0.12), ('pop', 2.25, 0.12), ('whoosh', 3.52, 0.16), ('thud', 4.44, 0.2), ('ding', 4.81, 0.12), ('flyby', 7.44, 0.18), ('pop', 9.78, 0.11), ('pop', 10.94, 0.11), ('pop', 12.64, 0.1), ('whoosh', 15.76, 0.15), ('pop', 16.25, 0.1), ('pop', 18.33, 0.1), ('whoosh', 19.66, 0.15), ('pop', 22.3, 0.1), ('pop', 23.82, 0.1), ('pop', 24.38, 0.1), ('pop', 26.14, 0.1), ('pop', 27.44, 0.1), ('pop', 29.02, 0.1), ('whoosh', 30.64, 0.15), ('thud', 34.24, 0.22), ('pop', 34.64, 0.08), ('pop', 35.12, 0.08), ('pop', 35.36, 0.08), ('pop', 37.28, 0.1), ('whoosh', 38.78, 0.15), ('thud', 41.98, 0.16), ('thud', 42.55, 0.16), ('whip', 43.46, 0.18), ('whoosh', 44.62, 0.15), ('swoosh', 45.9, 0.12), ('ding', 47.84, 0.13), ('whoosh', 49.02, 0.16), ('ding', 53.15, 0.12)]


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
             "highpass=f=60,afftdn=nr=12:nf=-50:tn=1,volume=8.5dB,alimiter=limit=0.84:attack=5:release=50:level=0,"
             f"atrim=start={AUDIO_LATENCY:.4f},asetpts=PTS-STARTPTS,apad=pad_dur={AUDIO_LATENCY:.4f}[voice]")
    inputs = ["-i", str(SRC), "-i", str(HERE / "renders/overlay.mov")]
    for k, (name, t, gn) in enumerate(SFX):
        inputs += ["-i", str(HERE / f"assets/sfx/{name}.wav")]
        ms = int(T(t) * 1000)
        g.append(f"[{k + 2}:a]aformat=sample_rates=44100:channel_layouts=mono,volume={gn},adelay={ms}:all=1[sx{k}]")
    g.append("[voice]aformat=sample_rates=44100:channel_layouts=mono[vo];[vo]" + "".join(f"[sx{k}]" for k in range(len(SFX))) +
             f"amix=inputs={1 + len(SFX)}:normalize=0:duration=first,alimiter=limit=0.74:level=0,"
             f"atrim=start={AAC_PRIMING:.4f},asetpts=PTS-STARTPTS,apad=pad_dur={AAC_PRIMING:.4f}[a]")
    inputs += ["-framerate", "30", "-loop", "1", "-t", "56", "-i", str(HERE / "tools/ring.png")]
    cmd = ["ffmpeg", "-y", "-v", "error", *inputs,
           "-filter_complex", ";\n".join(g), "-map", "[v]", "-map", "[a]",
           "-t", f"{DUR:.3f}", "-c:v", "libx264", "-preset", "slow", "-crf", "11", "-profile:v", "high", "-pix_fmt", "yuv420p",
           "-tune", "film", "-r", "30",
           "-c:a", "aac", "-b:a", "256k", "-ar", "44100",
           "-movflags", "+faststart+negative_cts_offsets", "-use_editlist", "0", str(out_path)]
    subprocess.run(cmd, check=True)
    print("Wrote", Path(out_path).resolve())


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else OUT)
