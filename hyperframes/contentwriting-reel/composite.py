#!/usr/bin/env python3
"""Final composite for the "For content writing" reel (7 cheat-sheet cards: blog formats ... reader triggers).

  1. Picture: renders/base.mkv (tools/render_base.py: whole take, ring light, camera moves, end card; colours as shot)
     + mild sharpening (cas), then the HyperFrames overlay (renders/overlay.mov: title, cheat-sheet cards with his words
     word by word, CTA). Untagged colour, like the source. One encode at CRF 11.
  2. Voice: his original voice (nothing cut). Only background-noise removal (highpass 60 Hz + afftdn), plain gain and a
     peak-only limiter; the chain's 25 ms delay (1198 samples, measured) is trimmed so the lips stay in sync. No EQ, gate
     or compressor. He recorded quietly (-22.5 LUFS as played, peaks -3.8 dBFS): +7 dB gives about -16 LUFS, with the
     limiter taking at most ~5 dB off the peak of his most emphatic word ("top" at 15.3 s), close to the Top tier reel
     (4 dB). +9 dB would reach -14.5 LUFS but limit those words by ~7 dB, so this stops at -16 as the brief asks.
  3. SFX under the voice, timed from tools/items.json (same events as the overlay). MP4 without edit lists, AAC
     priming pre-trimmed.

    python3 composite.py [out.mp4]
"""
import subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "tools"))
import edl, make_items

SRC = HERE / "../../raw/content_writing.mp4"
OUT = HERE / "../../output/Content_Writing_Cheat_Sheet.mp4"
SR = 48000
DUR = len(edl.out_frames()) / edl.FPS               # 23.467 s
VOICE_GAIN_DB = 7.0
CHAIN_DELAY = 1198                                    # samples: measured delay of highpass + afftdn (+ limiter, latency=1)
AAC_PRIMING = 1024


def sfx_list():
    ev = make_items.events()
    end = make_items.end_card()
    s = [("whoosh", 0.0, 0.18), ("pop", 0.06, 0.10), ("pop", 0.50, 0.10)]      # title, card 1, "save this" sticker
    for c in ev:
        if c["n"] > 1:
            s.append(("swoosh", c["o_switch"], 0.13))                            # card swipes in
        s += [("tick", t, 0.05) for t in c["o_pills"]]                           # each list item pops
    s += [("whoosh", end - 0.08, 0.18), ("pop", end + 0.34, 0.13), ("ding", end + 0.40, 0.15)]   # last card drops, CTA pops
    return s


def main(out_path):
    SFX = sfx_list()
    g = ["[0:v]cas=strength=0.35[b]",
         "[1:v]scale=out_color_matrix=bt709:out_range=tv,format=yuva420p[ov]",
         "[b][ov]overlay=0:0:format=yuv420:eof_action=pass,format=yuv420p[v]"]
    # voice: one channel of the dual-mono source, on the picture's frame grid (1600 samples per frame)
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
