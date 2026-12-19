#!/usr/bin/env python3
"""Final composite for "Backlinks in Claude" (no voice: a 4 s visual hook of Vaibhav, then a laptop-screen tutorial).

  1. Picture: renders/base.mkv (tools/render_base.py): the intro as shot with the usual ring light, then the
     laptop clip as a screen-only card (no hand, pen, keyboard, room or burned-in captions). Colours untouched,
     untagged like the source. Mild sharpening (CAS 0.35) on the base only, then the HyperFrames overlay
     (renders/overlay.mov: hook, step titles, highlights, chips, CTA), converted with the BT.709 matrix the
     players use for untagged HD.
  2. Sound: the clip's own music, untouched (no gain, no filtering), plus light SFX on the hook and every step;
     a peak-only limiter catches SFX peaks. 48 kHz like the source.
  3. One CRF 11 x264 encode on the 30 fps grid, MP4 without edit lists (AAC priming pre-trimmed).

    python3 composite.py [out.mp4]
"""
import subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / "../../raw/backlinks_claude.mp4"
OUT = HERE / "../../output/Backlinks_In_Claude.mp4"
DUR = 35.2                       # 1056 frames
AAC_PRIMING = 1024 / 48000
TAIL = "cas=strength=0.35"

# SFX: name, time (s), gain. The music sits around -16 LUFS; these stay under it except the hook accents.
SFX = [
    ("pop", 0.10, 0.30), ("whoosh", 0.32, 0.22), ("swoosh", 1.38, 0.30), ("thud", 1.90, 0.45), ("whoosh", 3.80, 0.24),
    ("whip", 4.02, 0.55),                                                         # cut into the screen card
    ("pop", 4.70, 0.15), ("pop", 5.62, 0.15), ("pop", 6.80, 0.13), ("pop", 7.20, 0.15),      # step 1 highlights
    ("whoosh", 8.13, 0.20), ("pop", 8.45, 0.13), ("pop", 8.75, 0.13),                       # step 2
    ("swoosh", 10.07, 0.16), ("swoosh", 11.40, 0.16), ("pop", 11.90, 0.15),
    ("whoosh", 13.80, 0.20), ("pop", 13.92, 0.15), ("pop", 15.15, 0.15), ("pop", 16.80, 0.15), ("pop", 17.86, 0.13),  # step 3
    ("whoosh", 18.37, 0.20), ("pop", 18.52, 0.13), ("swoosh", 20.27, 0.16),                  # step 4
    ("pop", 20.45, 0.13), ("pop", 20.85, 0.13), ("pop", 21.25, 0.13), ("swoosh", 22.50, 0.16), ("pop", 22.72, 0.13),
    ("whoosh", 24.53, 0.22), ("ding", 24.62, 0.16), ("pop", 24.72, 0.12),                   # result
    ("swoosh", 26.60, 0.16), ("pop", 26.80, 0.12), ("pop", 27.25, 0.12), ("pop", 27.70, 0.12), ("pop", 28.15, 0.12),
    ("swoosh", 29.50, 0.16), ("pop", 29.85, 0.13),
    ("thud", 33.10, 0.35), ("ding", 33.28, 0.20), ("pop", 33.62, 0.10), ("pop", 33.78, 0.10), ("pop", 33.94, 0.10),  # bonus + CTA
]


def main(out_path):
    inputs = ["-i", str(HERE / "renders/base.mkv"), "-i", str(HERE / "renders/overlay.mov"), "-i", str(SRC)]
    g = [f"[0:v]{TAIL}[b]",
         "[1:v]scale=out_color_matrix=bt709:out_range=tv,format=yuva420p[ov]",
         "[b][ov]overlay=0:0:format=yuv420:eof_action=pass,format=yuv420p[v]",
         f"[2:a]atrim=0:{DUR},asetpts=PTS-STARTPTS,aformat=sample_rates=48000:channel_layouts=stereo[mus]"]
    for k, (name, t, gain) in enumerate(SFX):
        inputs += ["-i", str(HERE / f"assets/sfx/{name}.wav")]
        ms = int(round(t * 1000))
        g.append(f"[{k + 3}:a]aformat=sample_rates=48000:channel_layouts=stereo,volume={gain},adelay={ms}|{ms}[sx{k}]")
    g.append("[mus]" + "".join(f"[sx{k}]" for k in range(len(SFX))) +
             f"amix=inputs={1 + len(SFX)}:normalize=0:duration=first,alimiter=limit=0.84:attack=5:release=50:level=0:latency=1,"
             f"atrim=start={AAC_PRIMING:.6f},asetpts=PTS-STARTPTS,apad=pad_dur={AAC_PRIMING:.6f}[a]")
    cmd = ["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", ";\n".join(g), "-map", "[v]", "-map", "[a]",
           "-t", f"{DUR:.3f}", "-c:v", "libx264", "-preset", "slow", "-crf", "11", "-profile:v", "high", "-pix_fmt", "yuv420p",
           "-tune", "film", "-r", "30",            # untagged colour, like the source
           "-c:a", "aac", "-b:a", "256k", "-ar", "48000",
           "-movflags", "+faststart+negative_cts_offsets", "-use_editlist", "0", str(out_path)]
    subprocess.run(cmd, check=True)
    print("Wrote", Path(out_path).resolve())


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else OUT)
