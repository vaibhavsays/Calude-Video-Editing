#!/usr/bin/env python3
"""Final composite for "One Week After" (three things to check a week after your website goes live: the tracking
setup, Google Search Console's extra keywords, and the technical side, with Claude finding what to fix).

  1. Picture: renders/base.mkv (tools/render_base.py: cuts per tools/edl.py, ring light, camera punch-ins, end card;
     colours as shot) + mild sharpening (cas), then the HyperFrames overlay (renders/overlay.mov: hook, the three
     checks, the GSC keyword chips, the four things to give Claude, word-timed captions, CTA). Untagged colour, like
     the source. One encode at CRF 11.
  2. Voice: his original voice, cut at the same frame boundaries as the picture (8 ms fades). Only background-noise
     removal (highpass 60 Hz + afftdn), plain gain and a peak-only limiter; the chain's 25 ms delay (1198 samples,
     measured by cross-correlation) is trimmed so the lips stay in sync. No EQ, gate or compressor.
     This clip was recorded very quietly (-29.7 LUFS as played, peaks -12.6 dBFS), so the plain gain comes first: the
     denoiser then sees the voice at the level it does on his other videos and leaves the voice itself alone (it
     changes speech by under 0.5 dB in every band). +14.5 dB gives about -15 LUFS; the limiter takes at most ~3.5 dB
     off two short peaks ("third" 59.5 s, "But" 40.7 s). More gain would mean limiting harder.
  3. SFX under the voice, timed to the overlay's events. MP4 without edit lists, AAC priming pre-trimmed.

    python3 composite.py [out.mp4]
"""
import subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "tools"))
import edl

SRC = HERE / "../../raw/one_week_after.mp4"
OUT = HERE / "../../output/One_Week_After_Website_Live.mp4"
SR = 48000
DUR = len(edl.out_frames()) / edl.FPS               # 94.033 s
VOICE_GAIN_DB = 14.5
CHAIN_DELAY = 1198                                    # samples: measured delay of highpass + afftdn (+ limiter, latency=1)
AAC_PRIMING = 1024
O = edl.src_to_out
END = edl.src_to_out(edl.KEEP[-1][1] / edl.FPS)     # end card (held frame)

# (name, time on the ORIGINAL clock, gain): the same events as index.html
SRC_SFX = [
    ("whoosh", 0.0, 0.18), ("pop", 0.53, 0.09), ("thud", 1.20, 0.15), ("tick", 2.24, 0.07),       # hook, +1 week
    ("whoosh", 3.32, 0.15),                                                                        # to the main shot, 1
    ("tick", 9.48, 0.08), ("tick", 11.11, 0.08), ("tick", 14.91, 0.08), ("tick", 20.85, 0.08),     # what to track
    ("ding", 24.50, 0.10), ("pop", 25.65, 0.09), ("pop", 27.61, 0.08),                            # after a week, late
    ("swoosh", 29.25, 0.12), ("pop", 34.23, 0.08), ("pop", 35.48, 0.08),                           # 2: Search Console
    ("pop", 39.05, 0.09), ("tick", 39.37, 0.06), ("pop", 40.60, 0.08),                             # 5 keywords, intent
    ("tick", 49.37, 0.07), ("tick", 51.61, 0.06),
    ("pop", 51.92, 0.09), ("pop", 52.39, 0.09), ("pop", 52.78, 0.09), ("ding", 54.10, 0.10),       # 6, 7, 8
    ("pop", 58.10, 0.09),                                                                          # optimize for them
    ("whoosh", 59.08, 0.15), ("pop", 63.57, 0.08), ("pop", 64.21, 0.08), ("thud", 64.35, 0.14),    # 3: speed, UI / UX
    ("pop", 66.43, 0.08), ("tick", 70.46, 0.06), ("tick", 72.78, 0.07), ("tick", 73.51, 0.07), ("tick", 74.89, 0.07),
    ("swoosh", 75.50, 0.12), ("pop", 78.02, 0.08), ("pop", 81.39, 0.08), ("pop", 82.74, 0.08),     # 4: give Claude
    ("pop", 87.38, 0.08), ("ding", 89.29, 0.11),                                                   # -> issues to fix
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
             # original voice: plain gain (quiet recording), a rumble cut far below the voice, background-noise
             # removal, peak-only limiter
             f"volume={VOICE_GAIN_DB}dB,highpass=f=60,afftdn=nr=12:nf=-50:tn=1,alimiter=limit=0.86:attack=5:release=50:level=0:latency=1,"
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
