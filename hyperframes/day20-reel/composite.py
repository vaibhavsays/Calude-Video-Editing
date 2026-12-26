#!/usr/bin/env python3
"""Final composite for Day 20 (query fan-out, practical: a free tool that turns one keyword into the 35 searches people
and AI engines run, with type, intent, popularity, relevance, prominence and a tier for each).

  1. Picture: renders/base.mkv (tools/render_base.py: cuts per tools/edl.py, ring light on the talking head, the
     straightened and tracked monitor with a virtual camera on each form field and table column, the email blurred,
     end card; colours as shot) + mild sharpening (cas), then the HyperFrames overlay (renders/overlay.mov: hook,
     recap, topical cluster, the tool card, step boxes glued to the page, results, column boxes, tiers, 101% payoff,
     word-timed captions, CTA). Untagged colour, like the source. One encode at CRF 11.
  2. Voice: his original voice, cut at the same frame boundaries as the picture (8 ms fades). Only background-noise
     removal (highpass 60 Hz + afftdn), plain gain and a peak-only limiter; the chain's 25 ms delay (1198 samples,
     re-measured by cross-correlation at 5 points) is trimmed so the lips stay in sync. No EQ, gate or compressor.
     This clip is quieter than Day 19 (-23 LUFS mono as recorded, peaks -3 dBFS). +4 dB brings it to about -16 LUFS
     as played; the limiter then takes at most ~3 dB off a few short peaks. More gain would mean limiting harder.
  3. SFX under the voice, timed to the overlay's events. MP4 without edit lists, AAC priming pre-trimmed.

    python3 composite.py [out.mp4]
"""
import subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "tools"))
import edl

SRC = HERE / "../../raw/query_fanout_day20.mp4"
OUT = HERE / "../../output/Day20_Query_Fan_Out_Tool.mp4"
SR = 48000
DUR = len(edl.out_frames()) / edl.FPS               # 98.933 s
VOICE_GAIN_DB = 4.0
CHAIN_DELAY = 1198                                    # samples: measured delay of highpass + afftdn (+ limiter, latency=1)
AAC_PRIMING = 1024
O = edl.src_to_out
END = edl.src_to_out(edl.KEEP[-1][1] / edl.FPS)     # end card (held frame)

# (name, time on the ORIGINAL clock, gain): the same events as index.html
SRC_SFX = [
    ("whoosh", 0.0, 0.18), ("thud", 1.11, 0.13), ("swoosh", 2.32, 0.12), ("tick", 2.91, 0.06),    # hook, Day 20, the result
    ("pop", 3.42, 0.08),                                                                           # free tool inside
    ("whoosh", 4.16, 0.13), ("pop", 9.48, 0.07), ("pop", 10.21, 0.07), ("pop", 11.08, 0.08),       # recap: keyword/phrase/long tail
    ("swoosh", 12.50, 0.10), ("pop", 13.47, 0.08), ("tick", 15.34, 0.05), ("ding", 16.73, 0.09),   # parts, AI engines, 1 answer
    ("swoosh", 17.97, 0.12), ("pop", 22.13, 0.08), ("pop", 24.04, 0.08), ("thud", 24.78, 0.10),    # but how do you know
    ("swoosh", 25.50, 0.12), ("pop", 27.00, 0.09), ("tick", 29.10, 0.05), ("tick", 29.22, 0.05),   # topical cluster
    ("tick", 29.34, 0.05), ("tick", 29.46, 0.05), ("ding", 33.27, 0.09),
    ("thud", 34.89, 0.14),                                                                         # AI SEO is different
    ("whoosh", 36.48, 0.14), ("pop", 37.78, 0.07), ("pop", 42.09, 0.08),                           # query fan-out technique
    ("whoosh", 42.867, 0.16), ("pop", 43.10, 0.08),                                                # the screen: the tool card
    ("tick", 43.53, 0.04), ("tick", 43.68, 0.04), ("tick", 43.83, 0.04), ("tick", 43.98, 0.04),    # wellows.com typed
    ("tick", 44.13, 0.04), ("tick", 44.28, 0.04),
    ("ding", 44.42, 0.09), ("pop", 44.80, 0.07), ("pop", 45.97, 0.08), ("swoosh", 46.18, 0.10),    # the tool opens
    ("pop", 46.95, 0.08),                                                                          # many other tools
    ("swoosh", 49.75, 0.11), ("pop", 50.37, 0.08), ("tick", 51.32, 0.05), ("tick", 53.16, 0.05),   # step 1: keyword
    ("tick", 54.26, 0.05), ("pop", 55.43, 0.08), ("pop", 57.31, 0.08), ("pop", 59.36, 0.08),       # steps 2-4
    ("pop", 60.56, 0.08), ("tick", 60.70, 0.09),                                                   # step 5, the click
    ("whoosh", 61.45, 0.13), ("ding", 62.05, 0.09), ("pop", 63.47, 0.08), ("pop", 64.78, 0.08),    # 35 queries, in seconds
    ("swoosh", 66.70, 0.11), ("tick", 67.35, 0.06), ("pop", 70.88, 0.08), ("pop", 72.79, 0.08),    # all the queries, cover them
    ("pop", 74.60, 0.07), ("pop", 75.38, 0.07), ("pop", 75.90, 0.07), ("ding", 76.03, 0.09),       # seen in AI search
    ("swoosh", 77.70, 0.11), ("pop", 79.30, 0.07), ("pop", 80.42, 0.07), ("tick", 81.51, 0.05),    # the columns
    ("tick", 81.99, 0.05), ("pop", 83.11, 0.07), ("pop", 84.15, 0.07), ("pop", 85.19, 0.07),
    ("pop", 86.10, 0.07), ("whoosh", 86.30, 0.12),                                                 # tier card
    ("thud", 88.30, 0.13), ("pop", 88.91, 0.06),                                                   # cover them all
    ("whoosh", 90.05, 0.14), ("thud", 90.24, 0.16), ("swoosh", 92.28, 0.12), ("pop", 93.05, 0.07), # 101%, AI Overview, Gemini
    ("tick", 93.68, 0.05), ("tick", 93.84, 0.05), ("tick", 94.00, 0.05),                           # your content
    ("pop", 95.40, 0.08), ("ding", 96.53, 0.10),                                                   # your website as the source
    ("swoosh", 97.60, 0.10), ("pop", 99.18, 0.10), ("tick", 101.18, 0.06),                         # sign-off: follow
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
