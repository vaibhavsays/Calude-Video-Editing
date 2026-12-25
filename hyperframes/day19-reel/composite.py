#!/usr/bin/env python3
"""Final composite for Day 19 (query fan-out: how AI search engines split one long question into several searches,
then answer from the websites with the best content on each).

  1. Picture: renders/base.mkv (tools/render_base.py: cuts per tools/edl.py, ring light, camera punch-ins, end card;
     colours as shot) + mild sharpening (cas), then the HyperFrames overlay (renders/overlay.mov: hook, Day 19 tile,
     keyword vs whole question, the long query typed in, the fan-out tree, the AI Overview card, the next-video teaser,
     word-timed captions, CTA). Untagged colour, like the source. One encode at CRF 11.
  2. Voice: his original voice, cut at the same frame boundaries as the picture (8 ms fades). Only background-noise
     removal (highpass 60 Hz + afftdn), plain gain and a peak-only limiter; the chain's 25 ms delay (1198 samples,
     measured by cross-correlation) is trimmed so the lips stay in sync. No EQ, gate or compressor.
     This clip was recorded at a normal level (-17.7 LUFS as played, peaks -3 dBFS), so the usual order applies
     (noise removal first, then the gain). +3.5 dB gives about -14 LUFS; the limiter takes at most ~2.9 dB off a few
     short peaks (44.7, 42.7, 79.0 s). More gain would mean limiting harder.
  3. SFX under the voice, timed to the overlay's events. MP4 without edit lists, AAC priming pre-trimmed.

    python3 composite.py [out.mp4]
"""
import subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "tools"))
import edl

SRC = HERE / "../../raw/query_fanout_day19.mp4"
OUT = HERE / "../../output/Day19_Query_Fan_Out.mp4"
SR = 48000
DUR = len(edl.out_frames()) / edl.FPS               # 92.867 s
VOICE_GAIN_DB = 3.5
CHAIN_DELAY = 1198                                    # samples: measured delay of highpass + afftdn (+ limiter, latency=1)
AAC_PRIMING = 1024
O = edl.src_to_out
END = edl.src_to_out(edl.KEEP[-1][1] / edl.FPS)     # end card (held frame)

# (name, time on the ORIGINAL clock, gain): the same events as index.html
SRC_SFX = [
    ("whoosh", 0.0, 0.18), ("pop", 1.92, 0.09), ("ding", 5.52, 0.10),                             # hook, AI logos
    ("whoosh", 6.60, 0.15), ("thud", 7.80, 0.15),                                                  # his cut, Day 19
    ("swoosh", 11.01, 0.12), ("pop", 14.58, 0.08), ("tick", 15.07, 0.06), ("tick", 15.30, 0.06),   # Google: a keyword
    ("pop", 18.45, 0.08), ("pop", 19.76, 0.08),                                                    # business / pages rank
    ("swoosh", 21.28, 0.12), ("pop", 24.10, 0.08), ("thud", 25.02, 0.12), ("pop", 25.54, 0.08),    # AI search: not 1 keyword
    ("ding", 26.12, 0.09), ("tick", 27.03, 0.07),                                                  # a whole question
    ("swoosh", 29.38, 0.11), ("tick", 31.48, 0.05), ("tick", 31.80, 0.05), ("tick", 32.20, 0.05),  # the query, typed
    ("tick", 32.60, 0.05), ("tick", 33.24, 0.05), ("tick", 33.72, 0.05), ("pop", 34.74, 0.08),
    ("ding", 36.96, 0.09),                                                                         # one long-tail query
    ("whoosh", 38.49, 0.15), ("pop", 39.11, 0.08), ("tick", 44.91, 0.07),                          # fan-out: divide
    ("pop", 46.18, 0.09), ("pop", 48.60, 0.09), ("tick", 50.42, 0.06), ("pop", 51.30, 0.09),       # 3 sub-queries
    ("pop", 53.12, 0.08), ("ding", 56.59, 0.10),                                                   # 3-4 parts -> pages
    ("swoosh", 59.12, 0.12), ("tick", 62.18, 0.06), ("pop", 63.03, 0.08),                          # AI Overviews: 4 pieces
    ("tick", 63.15, 0.05), ("tick", 63.27, 0.05), ("tick", 63.39, 0.05),
    ("pop", 68.14, 0.08), ("tick", 68.32, 0.05), ("tick", 68.50, 0.05), ("ding", 70.62, 0.10),     # websites, best content
    ("pop", 73.46, 0.09), ("tick", 76.70, 0.05), ("tick", 76.84, 0.05), ("tick", 76.98, 0.05),     # summed-up answer, sources
    ("ding", 77.49, 0.09),                                                                         # recommend
    ("thud", 78.82, 0.15),                                                                         # you must know
    ("whoosh", 81.62, 0.15), ("pop", 82.11, 0.09), ("pop", 84.46, 0.08), ("pop", 86.23, 0.08),     # next video: tools
    ("tick", 88.66, 0.06), ("swoosh", 88.98, 0.08),                                                # how much content
]


def sfx_list():
    s = [(n, O(t), g) for n, t, g in SRC_SFX]
    s += [("whoosh", END - 0.08, 0.16), ("pop", END + 0.12, 0.12), ("ding", END + 0.34, 0.12)]   # end card
    return s


def main(out_path):
    SFX = sfx_list()
    g = ["[0:v]cas=strength=0.35[b]",
         "[1:v]scale=out_color_matrix=bt709:out_range=tv,format=yuva420p[ov]",
         "[b][ov]overlay=0:0:format=yuv420:eof_action=pass,format=yuv420p[v]"]
    # voice: one channel of the dual-mono source, cut on the picture's frame grid (1600 samples per frame)
    keep = edl.KEEP
    g.append(f"[2:a]pan=mono|c0=c0,asplit={len(keep)}" + "".join(f"[as{i}]" for i in range(len(keep))))
    for i, (a, b) in enumerate(keep):
        s0, s1 = a * SR // edl.FPS, b * SR // edl.FPS
        d = (s1 - s0) / SR
        g.append(f"[as{i}]atrim=start_sample={s0}:end_sample={s1},asetpts=PTS-STARTPTS,"
                 f"afade=t=in:d=0.008,afade=t=out:st={d - 0.008:.4f}:d=0.008[ac{i}]")
    g.append("".join(f"[ac{i}]" for i in range(len(keep))) + f"concat=n={len(keep)}:v=0:a=1,"
             # original voice: a rumble cut far below the voice, background-noise removal, plain gain, peak-only limiter
             f"highpass=f=60,afftdn=nr=12:nf=-50:tn=1,volume={VOICE_GAIN_DB}dB,alimiter=limit=0.86:attack=5:release=50:level=0:latency=1,"
             f"atrim=start_sample={CHAIN_DELAY},asetpts=PTS-STARTPTS,apad=whole_dur={DUR:.4f}[voice]")
    inputs = ["-i", str(HERE / "renders/base.mkv"), "-i", str(HERE / "renders/overlay.mov"), "-i", str(SRC)]
    for k, (name, t, gn) in enumerate(SFX):
        inputs += ["-i", str(HERE / f"assets/sfx/{name}.wav")]
        ms = max(0, int(round(t * 1000)))
        g.append(f"[{k + 3}:a]aformat=sample_rates={SR}:channel_layouts=mono,volume={gn},adelay={ms}:all=1[sx{k}]")
    g.append("[voice]" + "".join(f"[sx{k}]" for k in range(len(SFX))) +
             f"amix=inputs={1 + len(SFX)}:normalize=0:duration=first,alimiter=limit=0.84:attack=5:release=50:level=0:latency=1,"
             f"atrim=start_sample={AAC_PRIMING},asetpts=PTS-STARTPTS,apad=pad_len={AAC_PRIMING},pan=stereo|c0=c0|c1=c0[a]")
    cmd = ["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", ";\n".join(g), "-map", "[v]", "-map", "[a]",
           "-t", f"{DUR:.3f}", "-c:v", "libx264", "-preset", "slow", "-crf", "11", "-profile:v", "high", "-pix_fmt", "yuv420p",
           "-tune", "film", "-r", "30",   # untagged colour, like the source
           "-c:a", "aac", "-b:a", "256k", "-ar", str(SR),
           "-movflags", "+faststart+negative_cts_offsets", "-use_editlist", "0", str(out_path)]
    subprocess.run(cmd, check=True)
    print("Wrote", Path(out_path).resolve(), f"({len(SFX)} sfx)")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else OUT)
