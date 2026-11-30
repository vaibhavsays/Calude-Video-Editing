# Calude-Video-Editing

Short-form video editing (9:16 Reels/Shorts). Source footage lives in `raw/`, finished renders in `output/`.

## Tools
- **HyperFrames** (`hyperframes/`): HTML + GSAP compositions rendered to MP4. Default for new edits. Skills are in `.claude/skills/` (start with `/hyperframes`; `/talking-head-recut` for overlays on talking-head footage, `/embedded-captions` for captions, `/motion-graphics` for short graphics). Projects are folders under `hyperframes/`, e.g. `hyperframes/ai-seo-day1/`.
- **Remotion** (`broll/`): the AI SEO Day 1 B-roll edit. Re-render with `broll/render.sh`.
- **FFmpeg** is installed system-wide.

## Thumbnails
- Every Instagram Reel gets a cover in the standard style in `thumbnails/STYLE.md` (reference: `thumbnails/style_reference.webp`). Follow it exactly; only the per-video inputs change.
- Only make a thumbnail when the user asks for one.

## Environment gotchas (cloud sessions)
- The network blocks `cdn.jsdelivr.net`, Google Fonts' file host as seen by Chrome, and Hugging Face. Load GSAP from `vendor/gsap.min.js` (copy from `hyperframes/node_modules/gsap/dist/`), and bundle fonts locally (see `broll/public/fonts/`), never from a CDN.
- Transcription (`hyperframes transcribe`, Whisper) needs model downloads from Hugging Face, which is blocked. Read burned-in subtitles from frames, or ask the user for an `.srt` file.
- Keep quality: lay graphics over the untouched original and encode once, at CRF 15 or lower. Never render the footage through JPEG frame capture.

## Look & sound (user's standing brief, every video)
- **Colour: keep the footage's own colours and skin tone exactly as shot** (user's firm instruction, Nov 2026). No white
  balance shift, no skin fix, no grade, no brightness/contrast/saturation change unless the user asks for one. Copy the
  source's colour tags (untagged source -> untagged output) so players show it the same. Reference: `hyperframes/day13b-reel/composite.py`.
- **Quality/sharpness:** light artifact removal (deblock) and noise reduction, mild sharpening; upscaling (Lanczos) only
  when the source is below 1080x1920. No motion blur. Match the source's file size/bitrate when the user asks (CRF ~11).
- **Voice: keep the original voice** (user's firm instruction, Nov 2026; the processed voice sounded odd to him). Only
  remove background/surrounding noise (`highpass=f=60,afftdn=nr=12:nf=-50:tn=1`), then plain gain and a peak-only
  limiter (`alimiter=...:level=0`). No EQ, gate, compressor or extra denoisers. Aim near -14 LUFS but stop around
  -16 rather than limit hard. Re-measure the chain's latency for lip sync. Reference: `hyperframes/ad2-reel/composite.py`.
- Professional, stable talking-head framing for Reels/YouTube.
- Lip sync: verify on the finished file (lip closures vs audio dips, frame by frame). Cut picture and sound on the same 30 fps frame grid, remove the voice chain's latency, and write MP4s without edit lists (`-movflags +faststart+negative_cts_offsets -use_editlist 0`, AAC priming pre-trimmed) because phone players ignore edit lists. Reference: `hyperframes/nov4-reel/composite.py`.
- Chat file uploads are limited to 30 MB.
