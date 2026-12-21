#!/usr/bin/env python3
"""Final composite for the "Top tier" reel (SEO tactics rated S to F: crawlability & indexing ... doorway pages).

  1. Picture: renders/base.mkv (tools/render_base.py: the cut, ring light, camera moves, end card; colours as shot)
     + mild sharpening (cas), then the HyperFrames overlay (renders/overlay.mov: title, S-F board, item names word by
     word, verdict chips, CTA). Untagged colour, like the source. One encode at CRF 11.
  2. Voice: his original voice, cut at the same frame instants as the picture (tools/edl.py). Only background-noise
     removal (highpass 60 Hz + afftdn), plain gain (+4 dB -> about -15 LUFS) and a peak-only limiter; the chain's
     25 ms delay (1198 samples, measured) is trimmed so the lips stay in sync. No EQ, gate or compressor.
  3. SFX under the voice, timed from tools/items.json (same events as the overlay). MP4 without edit lists, AAC
     priming pre-trimmed.

    python3 composite.py [out.mp4]
"""
import json, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "tools"))
import edl, make_items

SRC = HERE / "../../raw/top_tier.mp4"
OUT = HERE / "../../output/Top_Tier_SEO_2026.mp4"
SR = 48000
DUR = len(edl.out_frames()) / edl.FPS               # 25.867 s
VOICE_GAIN_DB = 4.0
CHAIN_DELAY = 1198                                    # samples: measured delay of highpass + afftdn (+ limiter, latency=1)
AAC_PRIMING = 1024


def roulette_ticks(a, letter):
    """Same steps as the overlay's rolling letters (index.html)."""
    out, t, dt = [], a + 0.1, 0.08
    span = letter - 0.1 - t
    while t < letter - 0.12:
        out.append(t)
        t += dt
        dt = 0.08 + 0.14 * min(1, max(0, (t - a) / max(span, 0.3)))
    return out


def sfx_list():
    ev = make_items.events()
    end = edl.src_to_out(edl.KEEP[-1][1] / edl.FPS)
    s = [("whoosh", 0.0, 0.20), ("pop", 0.06, 0.12)]
    stamp = {"S": [("ding", .18), ("thud", .20)], "A": [("ding", .15), ("pop", .12)], "E": [("thud", .24)], "F": [("thud", .30), ("whip", .10)]}
    for it in ev:
        if it["o_intro"] > 0.1: s.append(("pop", it["o_intro"], 0.10))
        if it["o_think"]:
            s += [("tick", t, 0.07) for t in roulette_ticks(it["o_think"][0], it["o_letter"])]
        s += [(n, it["o_letter"], g) for n, g in stamp[it["tier"]]]
        s.append(("swoosh", it["o_fly"], 0.12))
        s.append(("pop", it["o_fly"] + 0.42, 0.10))
    s += [("whoosh", end, 0.20), ("pop", end + 0.3, 0.14), ("ding", end + 0.36, 0.16)]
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
