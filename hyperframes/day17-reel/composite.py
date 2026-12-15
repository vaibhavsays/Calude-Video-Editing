#!/usr/bin/env python3
"""Final composite for Day 17 (why schema matters for AI search: local business + review schema, crawlers read code).

  1. One continuous delivery in four takes (cuts at 9.17, 13.9 and 77.4 s, edl.json / tools/edl.py); no pause long
     enough to tighten. Cuts on the 30 fps grid.
  2. Voice: the original voice - background noise removal only, a 60 Hz rumble cut, plain gain and a peak-only limiter.
  3. Picture: colours and skin tone as shot (no WB, grade or saturation change; untagged like the source).
     "Ring light" look: a luma-only lift (gamma 1.16, +0.012) in a soft oval that follows his face through the
     takes (tools/ring0-3.png joined frame-exactly into renders/ring_track.mkv). Light deblock/denoise + sharpening.
  4. Camera: top-anchored push-ins (zoom 1.0-1.04) so his head never rides up into the captions, which sit just
     above his head (the face is low in the main take); a small kick at each new section; zoom-out reveal on the hook.
  5. HyperFrames overlay (graphics in the wall space above his head), one encode at about the source bitrate,
     MP4 without edit lists.

    python3 composite.py [out.mp4]
"""
import json, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / "../../raw/day17.mp4"
OUT = HERE / "../../output/Day17_Schema_For_AI_Search.mp4"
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
    (0.0, (1.0, 1.0, 1.0), 0.0, .30, .37),         # take 1, face ~ (398, 1257)
    (275 / 30, (1.0, 1.0, 1.0), 0.0, .30, .59),    # take 2, face ~ (638, 1022)
    (417 / 30, (1.0, 1.0, 1.0), 0.0, .30, .42),    # take 3 (main), face low ~ (456, 1385)
    (2322 / 30, (1.0, 1.0, 1.0), 0.0, .30, .58),   # take 4, face ~ (630, 971)
]
RING_FRAMES = [275, 142, 1905, 78]  # source frames per take for the ring-light mask track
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
SPANS = [(0.0, 0.5, 1.15, 1.0), (0.5, 9.1667, 1.0, 1.04), (9.1667, 13.9, 1.0, 1.03), (13.9, 21.3, 1.0, 1.03), (21.3, 33.2, 1.03, 1.0), (33.2, 43.5, 1.0, 1.03), (43.5, 51.5, 1.03, 1.0), (51.5, 60.6, 1.0, 1.03), (60.6, 69.1, 1.03, 1.0), (69.1, 77.4, 1.0, 1.03), (77.4, 79.98, 1.0, 1.02)]
CAM = []
for a, b, z0, z1 in SPANS:
    cy, cx = TAKES[take_of(a)][3], TAKES[take_of(a)][4]
    CAM += [(a + 0.001, z0, cx, cy), (b - 0.001, z1, cx, cy)]
JUMPS = [21.3, 33.2, 43.5, 51.5, 60.6, 69.1]  # a small kick at each new section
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
SFX = [('whoosh', 0.0, 0.2), ('pop', 3.28, 0.1), ('pop', 8.55, 0.12), ('whoosh', 9.17, 0.16), ('ding', 9.75, 0.1), ('whoosh', 13.9, 0.15), ('pop', 16.07, 0.1), ('pop', 16.71, 0.1), ('pop', 17.43, 0.1), ('pop', 18.55, 0.1), ('whoosh', 21.33, 0.14), ('pop', 31.13, 0.09), ('pop', 36.1, 0.1), ('pop', 37.21, 0.1), ('thud', 38.76, 0.18), ('whoosh', 43.57, 0.14), ('pop', 45.58, 0.09), ('pop', 47.31, 0.09), ('pop', 48.74, 0.09), ('pop', 50.91, 0.09), ('ding', 54.68, 0.11), ('pop', 59.8, 0.1), ('whoosh', 60.69, 0.14), ('swoosh', 64.67, 0.12), ('ding', 67.27, 0.1), ('whoosh', 69.17, 0.14), ('pop', 70.87, 0.1), ('pop', 71.74, 0.1), ('ding', 76.47, 0.11), ('whoosh', 77.4, 0.15), ('pop', 78.63, 0.12)]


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
             "highpass=f=60,afftdn=nr=12:nf=-50:tn=1,volume=6.8dB,alimiter=limit=0.86:attack=5:release=50:level=0,"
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
           "-t", f"{DUR:.3f}", "-c:v", "libx264", "-preset", "slow", "-crf", "13", "-profile:v", "high", "-pix_fmt", "yuv420p",
           "-tune", "film", "-r", "30",
           "-c:a", "aac", "-b:a", "256k", "-ar", "44100",
           "-movflags", "+faststart+negative_cts_offsets", "-use_editlist", "0", str(out_path)]
    subprocess.run(cmd, check=True)
    print("Wrote", Path(out_path).resolve())


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else OUT)
