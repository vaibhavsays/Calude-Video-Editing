#!/usr/bin/env python3
"""Final composite for Day 18 (is it okay to copy-paste AI content on your blog? Not as it is: use it as a first draft,
then E-E-A-T, an author bio linked to credible profiles, and relevance to your niche).

  1. Picture: renders/base.mkv (tools/render_base.py: cuts per tools/edl.py, ring light, camera punch-ins, end card;
     colours as shot) + mild sharpening (cas), then the HyperFrames overlay (renders/overlay.mov: hook, Day 18 tile,
     not okay / okay, the three fixes, checklist, word-timed captions, CTA). Untagged colour, like the source. One
     encode at CRF 11.
  2. Voice: his original voice, cut at the same frame boundaries as the picture (8 ms fades). Only background-noise
     removal (highpass 60 Hz + afftdn), plain gain and a peak-only limiter; the chain's 25 ms delay (1198 samples) is
     trimmed so the lips stay in sync. No EQ, gate or compressor. He recorded at -15.6 LUFS as played (peaks -2.9 dBFS):
     +1.5 dB gives about -14.4 LUFS with the limiter taking at most ~3 dB off two peaks ("usmein" 37.3 s, "ko" 40.45 s).
  3. SFX under the voice, timed to the overlay's events. MP4 without edit lists, AAC priming pre-trimmed.

    python3 composite.py [out.mp4]
"""
import subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "tools"))
import edl

SRC = HERE / "../../raw/ai_content_day18.mp4"
OUT = HERE / "../../output/Day18_Copy_Paste_AI_Content.mp4"
SR = 48000
DUR = len(edl.out_frames()) / edl.FPS               # 80.733 s
VOICE_GAIN_DB = 1.5
CHAIN_DELAY = 1198                                    # samples: measured delay of highpass + afftdn (+ limiter, latency=1)
AAC_PRIMING = 1024
O = edl.src_to_out
END = edl.src_to_out(edl.KEEP[-1][1] / edl.FPS)     # end card (held frame)

# (name, time on the ORIGINAL clock, gain): the same events as index.html
SRC_SFX = [
    ("whoosh", 0.0, 0.18), ("tick", 0.72, 0.10), ("tick", 1.20, 0.10), ("pop", 2.44, 0.09),        # hook, Ctrl+C / Ctrl+V
    ("thud", 5.92, 0.16), ("thud", 6.40, 0.16), ("pop", 8.30, 0.10),                                # OKAY / NOT OKAY
    ("ding", 10.38, 0.10),                                                                          # Day 18 tile
    ("swoosh", 13.59, 0.12), ("pop", 15.65, 0.09), ("pop", 16.21, 0.09),                            # not okay vs okay
    ("tick", 19.89, 0.07), ("tick", 20.79, 0.07), ("thud", 24.20, 0.16),
    ("tick", 27.07, 0.07), ("tick", 28.98, 0.07), ("tick", 29.77, 0.07),
    ("swoosh", 33.45, 0.12), ("pop", 34.17, 0.08), ("pop", 34.66, 0.08), ("pop", 34.98, 0.08), ("pop", 35.45, 0.08),
    ("swoosh", 37.05, 0.12), ("pop", 38.84, 0.09), ("tick", 41.48, 0.06),                           # author bio
    ("tick", 42.20, 0.07), ("tick", 43.73, 0.07), ("tick", 45.65, 0.07), ("ding", 49.66, 0.10),
    ("swoosh", 51.14, 0.12), ("pop", 54.62, 0.08), ("pop", 57.26, 0.08), ("flyby", 60.65, 0.08),   # relevance
    ("pop", 63.72, 0.08), ("pop", 64.31, 0.08),
    ("swoosh", 65.55, 0.12), ("tick", 66.44, 0.08), ("tick", 69.21, 0.08), ("tick", 72.33, 0.08),  # checklist
    ("tick", 77.97, 0.08), ("tick", 80.69, 0.08), ("thud", 83.29, 0.16), ("ding", 83.35, 0.12),
]


def sfx_list():
    s = [(n, O(t), g) for n, t, g in SRC_SFX]
    s.insert(7, ("whoosh", O(9.06) - 0.02, 0.15))                                     # cut from the hook to the intro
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
             # original voice: background-noise removal, a rumble cut far below the voice, plain gain, peak-only limiter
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
